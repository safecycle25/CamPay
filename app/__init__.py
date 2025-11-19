import os
from flask import Flask, jsonify, redirect, url_for
from dotenv import load_dotenv
from .config import Config
from .models import db, User
from flask_migrate import Migrate
from flask_cors import CORS
from flask_login import LoginManager
from .celery_app import celery # Import the standalone celery instance

# Load environment variables from .env file
load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    Migrate(app, db)
    CORS(app)  # Enable CORS for all routes

    # --- Flask-Login Setup ---
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login' # Redirect to login page if not authenticated

    @login_manager.user_loader
    def load_user(user_id):
        # since the user_id is just the primary key of our user table, use it in the query for the user
        return User.query.get(int(user_id))

    # --- Celery Config ---
    celery.conf.update(app.config)

    # --- Import and Register Blueprints ---
    from .main import main as main_blueprint
    from .security import security as security_blueprint
    from .identity import identity_bp as identity_blueprint
    from .recommendations import recommendations as recommendations_blueprint
    from .payments.routes import payments_bp
    from .auth_routes import auth_bp
    from .user.routes import user_bp

    app.register_blueprint(main_blueprint)
    app.register_blueprint(security_blueprint, url_prefix='/security')
    app.register_blueprint(identity_blueprint, url_prefix='/identity')
    app.register_blueprint(recommendations_blueprint, url_prefix='/recommendations')
    app.register_blueprint(payments_bp, url_prefix='/payments')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(user_bp, url_prefix='/user')

    # --- App-level Routes ---
    @app.route('/')
    def index():
        return redirect(url_for('main.index'))

    @app.route('/health')
    def health_check():
        return jsonify({"status": "ok"}), 200

    # --- Create DB tables for our models ---
    with app.app_context():
        db.create_all()
        # For production, it's better to use Flask-Migrate
        # flask db migrate -m "Initial migration"
        # flask db upgrade

    return app
