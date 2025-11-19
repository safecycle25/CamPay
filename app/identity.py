from flask import Blueprint, request, jsonify
import didkit
from datetime import datetime, timezone
from src.did_utils import issue_vc, ISSUER_DID, ISSUER_KEY
import json

identity_bp = Blueprint('identity_bp', __name__)

@identity_bp.route('/verify-identity', methods=['POST'])
async def verify_identity():
    data = request.json
    did = data.get('did')
    vc = await issue_vc(did, {'kyc_status': 'verified'})
    return jsonify({'status': 'verified', 'vc': vc})

@identity_bp.route('/verify-national-id', methods=['POST'])
def verify_national_id():
    # In a real implementation, this would call out to a national identity system
    # to verify the user's identity. Here, we'll just simulate a successful verification.
    return jsonify({"status": "verified"}), 200
