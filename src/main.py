"""
Main application file for the PayCaminoza Chain.

This module initializes the Flask application, sets up the blockchain,
and defines the API endpoints.
"""

import hashlib
import json
import logging
import os
import random
import threading
import time
from datetime import datetime

import boto3
import click
import requests
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, request, url_for
from flask.cli import with_appcontext
from flask_dance.contrib.google import make_google_blueprint, google
from werkzeug.middleware.proxy_fix import ProxyFix

from app.identity import identity_bp
from app.security import security
from src.did_utils import encrypt_data

load_dotenv()

# --- Configurable Data Path ---
DATA_PATH = os.environ.get("DATA_PATH", ".")
if not os.path.exists(DATA_PATH):
    os.makedirs(DATA_PATH)

# --- Logging Setup ---
logging.basicConfig(
    filename=os.path.join(DATA_PATH, "blockchain.log"), level=logging.INFO
)
# --- End Logging Setup ---

# Blockchain Core
class Blockchain:
    """
    Represents the blockchain, handling block creation, staking, and chain management.
    """

    def __init__(self):
        """Initializes the blockchain and loads the existing chain from disk."""
        self.chain = []
        self.stakes = {}
        self.blockchain_path = os.path.join(DATA_PATH, "blockchain.json")
        self.load_chain()
        if not self.chain:
            self.create_block(proof=1, previous_hash="0")

    def load_chain(self):
        """Loads the blockchain from a JSON file."""
        if os.path.exists(self.blockchain_path):
            with open(self.blockchain_path, "r", encoding="utf-8") as f:
                self.chain = json.load(f)

    def save_chain(self):
        """Saves the blockchain to a JSON file."""
        with open(self.blockchain_path, "w", encoding="utf-8") as f:
            json.dump(self.chain, f, indent=4)

    def create_block(self, proof, previous_hash, data=None, spend_log=None):
        """
        Creates a new block and adds it to the chain.

        Args:
            proof: The proof of work for the new block.
            previous_hash: The hash of the previous block.
            data: The data to include in the block.
            spend_log: A log of spending activity.

        Returns:
            The newly created block.
        """
        block = {
            "index": len(self.chain) + 1,
            "timestamp": time.time(),
            "proof": proof,
            "previous_hash": previous_hash,
            "data": data or [],
            "spend_log": spend_log or [],
        }
        self.chain.append(block)
        self.save_chain()
        logging.info("Block created: %d", block["index"])
        return block

    def get_previous_block(self):
        """
        Returns the last block in the chain.

        Returns:
            The last block.
        """
        return self.chain[-1]

    def hash_block(self, block):
        """
        Hashes a block.

        Args:
            block: The block to hash.

        Returns:
            The SHA-256 hash of the block.
        """
        block_string = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def add_data_to_block(self, data, validator, spend_log=None):
        """
        Adds data to a new block.

        Args:
            data: The data to add.
            validator: The validator for the block.
            spend_log: A log of spending activity.

        Returns:
            The newly created block.
        """
        previous_block = self.get_previous_block()
        previous_hash = self.hash_block(previous_block)
        block = self.create_block(validator, previous_hash, data, spend_log)
        return block

    def select_validator(self):
        """
        Selects a validator based on their stake.

        Returns:
            The selected validator, or None if no validators are available.
        """
        total_stake = sum(self.stakes.values())
        if total_stake == 0:
            return None

        pick = random.uniform(0, total_stake)
        current = 0
        for validator, stake_amount in self.stakes.items():
            current += stake_amount
            if current > pick:
                return validator
        return None


# Decentralized Architecture
class Node:
    """Represents a node in the decentralized network."""

    def __init__(self, host, port, peers=None):
        """
        Initializes a new node.

        Args:
            host: The host of the node.
            port: The port of the node.
            peers: A list of peers to connect to.
        """
        self.host = host
        self.port = port
        self.peers = peers or []
        self.nodes_path = os.path.join(DATA_PATH, "nodes.json")
        self.load_nodes()

    def load_nodes(self):
        """Loads the list of peers from a JSON file."""
        if os.path.exists(self.nodes_path):
            with open(self.nodes_path, "r", encoding="utf-8") as f:
                self.peers = json.load(f)

    def save_nodes(self):
        """Saves the list of peers to a JSON file."""
        with open(self.nodes_path, "w", encoding="utf-8") as f:
            json.dump(self.peers, f)

    def add_peer(self, peer):
        """
        Adds a new peer to the network.

        Args:
            peer: The address of the peer to add.
        """
        if peer not in self.peers:
            self.peers.append(peer)
            self.save_nodes()

    def broadcast_block(self, block):
        """
        Broadcasts a new block to all peers.

        Args:
            block: The block to broadcast.
        """
        for peer in self.peers:
            url = f"http://{peer}/receive-block"
            try:
                requests.post(url, json=block, timeout=5)
            except requests.exceptions.RequestException as e:
                print(f"Could not connect to peer: {peer}. Error: {e}")

    def sync_chain(self):
        """
        Synchronizes the blockchain with the longest chain in the network.

        Returns:
            True if the chain was updated, False otherwise.
        """
        longest_chain = None
        max_length = len(blockchain.chain)

        for peer in self.peers:
            url = f"http://{peer}/get-chain"
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    length = response.json()["length"]
                    chain = response.json()["chain"]
                    if length > max_length:
                        max_length = length
                        longest_chain = chain
            except requests.exceptions.RequestException as e:
                print(f"Could not connect to peer: {peer}. Error: {e}")

        if longest_chain:
            blockchain.chain = longest_chain
            blockchain.save_chain()
            return True
        return False


# Threat Intelligence
API_KEY = os.getenv("API_KEY")
URL = "https://api.recordedfuture.com/v2/intel"
HEADERS = {"X-RF-API-Key": API_KEY, "Accept": "application/json"}


def fetch_threat_intel():
    """
    Fetches threat intelligence data from the Recorded Future API.

    Returns:
        A list of threat intelligence items.
    """
    try:
        response = requests.get(URL, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return [
            item
            for item in response.json().get("items", [])
            if item.get("risk_score") > 70
        ]
    except requests.exceptions.RequestException as e:
        print(f"Error fetching threat intelligence: {e}")
        return []


def update_threats():
    """Updates the local threat database with the latest intelligence."""
    threats = fetch_threat_intel()
    threat_db_path = os.path.join(DATA_PATH, "threat_db.json")
    with open(threat_db_path, "w", encoding="utf-8") as f:
        json.dump(threats, f)
    print(f"Updated threats at {datetime.now()}")


# Security Features
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")  # Default region
waf = boto3.client("waf-regional", region_name=AWS_REGION)
iam = boto3.client("iam", region_name=AWS_REGION)
ec2 = boto3.client("ec2", region_name=AWS_REGION)
apigateway = boto3.client("apigateway", region_name=AWS_REGION)

IP_SET_ID = os.getenv("IP_SET_ID")
SECURITY_GROUP_ID = os.getenv("SECURITY_GROUP_ID")
API_ID = os.getenv("API_ID")


def block_malicious_traffic(event):
    """
    Blocks a malicious IP address using AWS WAF.

    Args:
        event: The event that triggered the block.

    Returns:
        A dictionary with the status of the operation.
    """
    ip = event.get("source_ip", "unknown")
    try:
        waf.update_ip_set(
            IPSetId=IP_SET_ID,
            ChangeToken=waf.get_change_token()["ChangeToken"],
            Updates=[
                {
                    "Action": "INSERT",
                    "IPSetDescriptor": {"Type": "IPV4", "Value": f"{ip}/32"},
                }
            ],
        )
        print(f"Blocked IP {ip}")
    except ClientError as e:
        print(f"Error blocking IP: {e}")
    return {"status": "blocked"}


def enforce_zero_trust(user_id):
    """
    Enforces zero-trust principles for a user.

    Args:
        user_id: The ID of the user.
    """
    try:
        if not iam.list_mfa_devices(UserName=user_id)["MFADevices"]:
            raise ValueError("MFA not enabled")
        iam.attach_role_policy(
            RoleName=f"PayCaminoza_{user_id}",
            PolicyArn="arn:aws:iam::aws:policy/SegmentAccess",
        )
        print(f"Zero trust enforced for {user_id}")
    except (ClientError, ValueError) as e:
        print(f"Zero trust failure: {e}")


def respond_to_incident(event):
    """
    Responds to a security incident by blocking an IP address.

    Args:
        event: The security event.

    Returns:
        A dictionary with the status of the operation.
    """
    if event["detail"]["state"]["value"] == "ALARM":
        ip = event["detail"]["trigger"]["dimensions"]["IP"]
        try:
            ec2.revoke_security_group_ingress(
                GroupId=SECURITY_GROUP_ID,
                IpPermissions=[
                    {
                        "IpProtocol": "tcp",
                        "FromPort": 0,
                        "ToPort": 65535,
                        "IpRanges": [{"CidrIp": f"{ip}/32"}],
                    }
                ],
            )
            print(f"Blocked command from {ip}")
        except ClientError as e:
            print(f"Error blocking command: {e}")
    return {"status": "response_executed"}


def validate_api_call(request_context):
    """
    Validates an API call based on the source IP.

    Args:
        request_context: The context of the API request.
    """
    try:
        response = apigateway.get_stage(restApiId=API_ID, stageName="prod")
        trusted_ips = response.get("variables", {}).get("trusted_ips", [])
        if request_context.get("source_ip") not in trusted_ips:
            raise ValueError("Untrusted IP")
        print("Validated API call")
    except (ClientError, ValueError) as e:
        print(f"API validation failed: {e}")


# API Server
app = Flask(__name__)
blockchain = Blockchain()
node = Node("127.0.0.1", 5001)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "supersecrethaha")
app.wsgi_app = ProxyFix(app.wsgi_app)

google_bp = make_google_blueprint(
    client_id=os.environ.get("GOOGLE_CLIENT_ID"),
    client_secret=os.environ.get("GOOGLE_CLIENT_SECRET"),
    redirect_url="/login/google/authorized",
)
app.register_blueprint(google_bp, url_prefix="/login")
app.register_blueprint(identity_bp, url_prefix="/identity")
app.register_blueprint(security)


@app.route("/")
def index():
    """Redirects to Google login if the user is not authorized."""
    if not google.authorized:
        return redirect(url_for("google.login"))
    try:
        resp = google.get("/oauth2/v2/userinfo", timeout=5)
        resp.raise_for_status()
        return f"You are {resp.json()['email']} on Google"
    except requests.exceptions.RequestException as e:
        return f"Error fetching user info: {e}", 500


@app.route("/add-data", methods=["POST"])
def add_data():
    """Adds data to the blockchain."""
    if not google.authorized:
        return jsonify({"error": "Unauthorized"}), 401
    json_data = request.get_json()
    if not json_data or not all(k in json_data for k in ["id", "amount"]):
        return jsonify({"error": "Missing required fields"}), 400

    validator = blockchain.select_validator()
    if not validator:
        return jsonify({"error": "No validators available"}), 500

    data_to_encrypt = json_data["amount"]
    encrypted_data = encrypt_data(data_to_encrypt)

    spend_log = [f"User {json_data['id']} spent {json_data['amount']}"]
    encrypted_spend_log = [encrypt_data(s) for s in spend_log]

    block = blockchain.add_data_to_block(
        [encrypted_data], validator, encrypted_spend_log
    )
    node.broadcast_block(block)

    return (
        jsonify({"message": f"Data added to blockchain by validator {validator}"}),
        201,
    )


@app.route("/receive-block", methods=["POST"])
def receive_block():
    """Receives a new block from a peer."""
    block = request.get_json()
    blockchain.chain.append(block)
    blockchain.save_chain()
    return jsonify({"message": "Block received"}), 201


@app.route("/register-node", methods=["POST"])
def register_node():
    """Registers a new peer with the network."""
    json_data = request.get_json()
    peer = json_data.get("peer")
    if not peer:
        return jsonify({"error": "Missing peer"}), 400

    node.add_peer(peer)
    return jsonify({"message": "Peer added"}), 201


@app.route("/get-chain", methods=["GET"])
def get_chain():
    """Returns the entire blockchain."""
    response = {
        "chain": blockchain.chain,
        "length": len(blockchain.chain),
    }
    return jsonify(response), 200


@app.route("/stake", methods=["POST"])
def stake():
    """Stakes an amount for a validator."""
    json_data = request.get_json()
    validator = json_data.get("validator")
    amount = json_data.get("amount")
    if not validator or not amount:
        return jsonify({"error": "Missing validator or amount"}), 400

    blockchain.stakes[validator] = blockchain.stakes.get(validator, 0) + amount
    return (
        jsonify({"message": f"Successfully staked {amount} for {validator}"}),
        200,
    )


@click.command(name="run-https")
@with_appcontext
def run_https():
    """Runs the Flask application with HTTPS."""
    app.run(ssl_context="adhoc")


app.cli.add_command(run_https)


def sync_chain_periodically():
    """Periodically synchronizes the blockchain with the network."""
    while True:
        node.sync_chain()
        time.sleep(60)


if __name__ == "__main__":
    sync_thread = threading.Thread(target=sync_chain_periodically)
    sync_thread.daemon = True
    sync_thread.start()
    app.run(host="0.0.0.0", port=5001)
