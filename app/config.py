import os

class Config:
    # Get the database URL from the environment variable
    DATABASE_URL = os.environ.get('DATABASE_URL')

    # Default to SQLite if DATABASE_URL is not set (for local development)
    if DATABASE_URL:
        # Heroku and other providers use postgres://, but SQLAlchemy needs postgresql://
        if DATABASE_URL.startswith("postgres://"):
            SQLALCHEMY_DATABASE_URI = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        else:
            SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        # Use a local SQLite database for development, stored in the instance folder
        SQLALCHEMY_DATABASE_URI = 'sqlite:///../instance/site.db'

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'a-very-secret-key'

    # PayFast Configuration
    PAYFAST_MERCHANT_ID = os.environ.get("PAYFAST_MERCHANT_ID", "10029747") # Using PayFast's sandbox ID
    PAYFAST_MERCHANT_KEY = os.environ.get("PAYFAST_MERCHANT_KEY", "orb8p2m3b8p1e") # Using PayFast's sandbox key
    PAYFAST_PASSPHRASE = os.environ.get("PAYFAST_PASSPHRASE", "payfast_sandbox_passphrase")
    PAYFAST_SANDBOX = os.environ.get("PAYFAST_SANDBOX", "True").lower() == "true"
