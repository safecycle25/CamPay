from flask import Blueprint, render_template, redirect, url_for, flash, request
from ..models import db, User
from flask_login import login_user, logout_user, login_required
import didkit
import json

auth_bp = Blueprint('auth', __name__)

# This is a simplified, insecure key management. In production, use a secure KMS.
DID_KEY = didkit.generate_ed25519_key()
ISSUER_DID = didkit.key_to_did("key", DID_KEY)

def issue_kyc_vc(user_did, user_name):
    vc = {
        "@context": ["https://www.w3.org/2018/credentials/v1"],
        "type": ["VerifiableCredential", "KYCVerification"],
        "issuer": ISSUER_DID,
        "issuanceDate": "2024-01-01T00:00:00Z", # Use a real timestamp
        "credentialSubject": {
            "id": user_did,
            "name": user_name,
            "verifiedHuman": True
        }
    }
    options = {
        "proofPurpose": "assertionMethod",
        "verificationMethod": didkit.key_to_verification_method("key", DID_KEY)
    }
    signed_vc = didkit.issue_credential(json.dumps(vc), json.dumps(options), DID_KEY)
    return signed_vc

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        name = request.form.get('name', '')

        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash('Username or email already exists.')
            return redirect(url_for('auth.signup'))

        # Create user DID
        user_key = didkit.generate_ed25519_key()
        user_did = didkit.key_to_did("key", user_key)

        new_user = User(username=username, email=email, name=name, did=user_did)
        
        # Issue and store Verifiable Credential
        vc_json = issue_kyc_vc(new_user.did, new_user.name)
        new_user.vc = vc_json

        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        flash('Account created successfully and logged in!')
        return redirect(url_for('main.index'))

    return '''
    <form method=post>
      <h2>Sign Up</h2>
      <input name=username placeholder=Username required><br>
      <input name=email placeholder=Email required><br>
      <input name=name placeholder="Full Name"><br>
      <button type=submit>Sign Up</button>
    </form>
    '''

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        user = User.query.filter_by(username=username).first()
        if user: # In a real app, you'd also check a password
            login_user(user)
            return redirect(url_for('main.index'))
        else:
            flash('Invalid username')
    return '''
    <form method=post>
      <h2>Login</h2>
      <input name=username placeholder=Username required><br>
      <button type=submit>Login</button>
    </form>
    '''

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))
