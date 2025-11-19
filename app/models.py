from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
import enum
import pickle
from phe import paillier

# Generate Paillier keypair for homomorphic encryption.
# In a real production app, these keys should be generated once and stored securely.
public_key, private_key = paillier.generate_paillier_keypair()

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False) # Added for payments
    name = db.Column(db.String(100))
    did = db.Column(db.String(255), unique=True, nullable=True)
    vc = db.Column(db.Text, nullable=True) # To store the Verifiable Credential JSON

    # Encrypted balance field
    balance_enc = db.Column(db.LargeBinary)

    transactions = db.relationship('Transaction', backref='user', lazy=True)
    digital_identity = db.relationship('DigitalIdentity', backref='user', uselist=False)

    def __init__(self, *args, **kwargs):
        super(User, self).__init__(*args, **kwargs)
        self.balance = 0.0 # Initialize balance to zero

    @property
    def balance(self):
        if not self.balance_enc:
            return 0.0
        encrypted_balance = pickle.loads(self.balance_enc)
        return private_key.decrypt(encrypted_balance)

    @balance.setter
    def balance(self, value):
        self.balance_enc = pickle.dumps(public_key.encrypt(value))

    def __repr__(self):
        return f'<User {self.username}>'

class TransactionType(enum.Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"

class TransactionStatus(enum.Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class Transaction(db.Model):
    id = db.Column(db.String(100), primary_key=True) # Use the payment gateway's ID
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # Encrypted amount field
    amount_enc = db.Column(db.LargeBinary)

    type = db.Column(db.Enum(TransactionType), nullable=False)
    status = db.Column(db.Enum(TransactionStatus), nullable=False, default=TransactionStatus.PENDING)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    is_fraudulent = db.Column(db.Boolean, default=False)

    @property
    def amount(self):
        if not self.amount_enc:
            return 0.0
        encrypted_amount = pickle.loads(self.amount_enc)
        return private_key.decrypt(encrypted_amount)
    
    @amount.setter
    def amount(self, value):
        self.amount_enc = pickle.dumps(public_key.encrypt(value))

    def __repr__(self):
        return f'<Transaction {self.id}>'

class DigitalIdentity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    did = db.Column(db.String(255), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    credentials = db.relationship('VerifiableCredential', backref='owner', lazy=True)

class VerifiableCredential(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vc_id = db.Column(db.String(255), unique=True, nullable=False)
    issuer_did = db.Column(db.String(255), nullable=False)
    credential_data = db.Column(db.Text, nullable=False)
    digital_identity_id = db.Column(db.Integer, db.ForeignKey('digital_identity.id'), nullable=False)
