from flask import Flask, session
from flask_login import LoginManager
from pymongo import MongoClient
from dotenv import load_dotenv
import os
from flask_login import UserMixin
from app.games import games_bp

# Chargement des variables d'environnement
load_dotenv()

def create_app():
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')
    
    # Configuration de base
    app.config['SECRET_KEY'] = os.getenv("SECRET_KEY")
    
    # Configuration MongoDB
    app.config['MONGO_URI'] = os.getenv("MONGO_URI")
    mongo_client = MongoClient(app.config['MONGO_URI'])
    app.db = mongo_client.get_database(os.getenv("MONGO_DB_NAME", "flask_app"))
    
    # Configuration des uploads
    app.config.update(
        UPLOAD_FOLDER=os.path.join(app.root_path, 'static/uploads'),
        LANGUAGE_ICONS_FOLDER=os.path.join(app.root_path, 'static/uploads/language_icons'),
        DEMOS_FOLDER=os.path.join(app.root_path, 'static/uploads/demos'),
        ALLOWED_EXTENSIONS={'png', 'jpg', 'jpeg', 'svg', 'gif', 'mp3', 'wav', 'mp4', 'webm', 'ogg'},
        LEVELS_PER_LANGUAGE=10
    )
    
    # Création des dossiers d'upload
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['LANGUAGE_ICONS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['DEMOS_FOLDER'], exist_ok=True)
    
    # Initialisation de Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        try:
            user = User.get_by_id(app.db, user_id)
            if user:
                print(f"User loaded: {user.id}, {user.email}")  # Débogage
                return user
            print(f"No user found for ID: {user_id}")  # Débogage
            return None
        except Exception as e:
            print(f"Erreur dans user_loader: {e}")  # Débogage
            return None
    
    # Enregistrement des blueprints
    from app.auth.routes import bp as auth_bp
    from app.admin.routes import bp as admin_bp
    from app.user.routes import bp as user_bp
    from app.main.routes import bp as main_bp
    from app.translation import routes as translation_routes


    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(main_bp)
    app.register_blueprint(games_bp, url_prefix='/games')
    app.register_blueprint(translation_routes.translation_bp)

    # Injection de l'utilisateur dans les templates
    @app.context_processor
    def inject_user():
        from app.models import User
        user = None
        if 'user_id' in session:
            user = User.get_by_id(app.db, session['user_id'])
            print(f"Injected user: {user.email if user else None}")  # Débogage
        return dict(current_user=user)
    
    return app