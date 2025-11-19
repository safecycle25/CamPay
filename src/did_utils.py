# Digital Identity and Privacy
import os
import json
from datetime import datetime, timezone
import didkit
from phe import paillier


DATA_PATH = os.environ.get("DATA_PATH", ".")

# --- Issuer Identity Setup ---
ISSUER_KEY_PATH = os.path.join(DATA_PATH, "issuer_key.jwk")
if not os.path.exists(ISSUER_KEY_PATH):
    with open(ISSUER_KEY_PATH, "w", encoding="utf-8") as f:
        f.write(didkit.generate_ed25519_key())

with open(ISSUER_KEY_PATH, "r", encoding="utf-8") as f:
    ISSUER_KEY = f.read().strip()

ISSUER_DID = didkit.key_to_did("key", ISSUER_KEY)
print(f"Server acting as issuer: {ISSUER_DID}")
# --- End Issuer Identity Setup ---


public_key, private_key = paillier.generate_paillier_keypair()

def generate_new_did_and_key():
    """
    Generates a new DID and key pair.

    Returns:
        A tuple containing the new DID and key.
    """
    key = didkit.generate_ed25519_key()
    did = didkit.key_to_did("key", key)
    return did, key


async def issue_vc(subject_did, data):
    """
    Issues a verifiable credential.

    Args:
        subject_did: The DID of the subject.
        data: The data to include in the credential.

    Returns:
        The signed verifiable credential.
    """
    issuance_date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    vc = {
        "@context": ["https://www.w3.org/2018/credentials/v1"],
        "type": ["VerifiableCredential"],
        "issuer": ISSUER_DID,
        "issuanceDate": issuance_date,
        "credentialSubject": {"id": subject_did, **data},
    }

    options = {"proofPurpose": "assertionMethod", "proofFormat": "jwt"}

    signed_vc_str = await didkit.issue_credential(
        json.dumps(vc), json.dumps(options), ISSUER_KEY
    )
    return signed_vc_str

def encrypt_data(data):
    """
    Encrypts data using Paillier encryption.

    Args:
        data: The data to encrypt.

    Returns:
        A dictionary containing the encrypted data.
    """
    # We need to handle the serialization of the encrypted number
    encrypted_number = public_key.encrypt(data)
    return {
        'ciphertext': str(encrypted_number.ciphertext()), 
        'exponent': encrypted_number.public_key.n
    }
