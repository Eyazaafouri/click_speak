from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from datetime import datetime

class User(UserMixin):
    def __init__(self, user_id=None, name=None, email=None, role=None):
        self.id = user_id  # Nécessaire pour flask_login
        self.name = name
        self.email = email
        self.role = role
        self.collection = None

    @staticmethod
    def create_user(db, name, email, password, role='user'):
        users = db.users
        if users.find_one({'email': email}):
            return False
        
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
        user_data = {
            'name': name,
            'email': email,
            'password': hashed_pw,
            'role': role,
            'game_scores': []  # Initialiser pour les scores
        }
        users.insert_one(user_data)
        return True

    @staticmethod
    def verify_user(db, email, password):
        user = db.users.find_one({'email': email})
        if user:
            if user['password'].startswith('scrypt:'):
                try:
                    if check_password_hash(user['password'], password):
                        new_hash = generate_password_hash(password, method='pbkdf2:sha256')
                        db.users.update_one(
                            {'_id': user['_id']},
                            {'$set': {'password': new_hash}}
                        )
                        user_obj = User(
                            user_id=str(user['_id']),
                            name=user['name'],
                            email=user['email'],
                            role=user.get('role', 'user')
                        )
                        return user_obj
                    return None
                except ValueError:
                    if user['password'] == generate_password_hash(password, method='scrypt'):
                        new_hash = generate_password_hash(password, method='pbkdf2:sha256')
                        db.users.update_one(
                            {'_id': user['_id']},
                            {'$set': {'password': new_hash}}
                        )
                        user_obj = User(
                            user_id=str(user['_id']),
                            name=user['name'],
                            email=user['email'],
                            role=user.get('role', 'user')
                        )
                        return user_obj
                    return None
            else:
                if check_password_hash(user['password'], password):
                    user_obj = User(
                        user_id=str(user['_id']),
                        name=user['name'],
                        email=user['email'],
                        role=user.get('role', 'user')
                    )
                    return user_obj
                return None
        return None

    @staticmethod
    def get_all_users(db):
        return list(db.users.find({}, {'password': 0}))

    @staticmethod
    def get_by_id(db, user_id):
        try:
            user = db.users.find_one({'_id': ObjectId(user_id)}, {'password': 0})
            if user:
                return User(
                    user_id=str(user['_id']),
                    name=user['name'],
                    email=user['email'],
                    role=user.get('role', 'user')
                )
            return None
        except Exception as e:
            print(f"Erreur dans get_by_id: {e}")
            return None

    @staticmethod
    def update_user(db, user_id, name=None, email=None, role=None):
        update_data = {}
        if name: update_data['name'] = name
        if email: update_data['email'] = email
        if role: update_data['role'] = role
        
        if update_data:
            db.users.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': update_data}
            )
            return True
        return False

    @staticmethod
    def delete_user(db, user_id):
        result = db.users.delete_one({'_id': ObjectId(user_id)})
        return result.deleted_count > 0

    @staticmethod
    def update_profile(db, user_id, name=None, email=None, password=None):
        update_data = {}
        if name: update_data['name'] = name
        if email: update_data['email'] = email
        if password: 
            update_data['password'] = generate_password_hash(password, method='pbkdf2:sha256')
        
        if update_data:
            db.users.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': update_data}
            )
            return True
        return False

    def add_game_score(self, db, difficulty, score):
        """Ajoute un score à l'historique du joueur"""
        score_data = {
            'difficulty': difficulty,
            'score': score,
            'date': datetime.utcnow()
        }
        db.users.update_one(
            {'_id': ObjectId(self.id)},
            {'$push': {'game_scores': score_data}}
        )

    def get_game_scores(self, db, limit=10):
        """Récupère les scores du joueur"""
        user = db.users.find_one(
            {'_id': ObjectId(self.id)},
            {'game_scores': {'$slice': -limit}}
        )
        return user.get('game_scores', []) if user else []