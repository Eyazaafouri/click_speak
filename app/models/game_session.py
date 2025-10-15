from datetime import datetime
from bson.objectid import ObjectId

class GameSession:
    def __init__(self, db):
        self.collection = db.game_sessions

    def create_session(self, user_id, difficulty):
        """Crée une nouvelle session de jeu"""
        session_data = {
            'user_id': ObjectId(user_id),
            'difficulty': difficulty,
            'attempts_left': 3,
            'current_score': 0,
            'current_question': 0,
            'questions_answered': [],
            'start_time': datetime.utcnow(),
            'completed': False,
            'final_score': None,
            'end_time': None
        }
        return self.collection.insert_one(session_data).inserted_id

    def get_active_session(self, user_id, difficulty):
        """Récupère la session active non complétée"""
        return self.collection.find_one({
            'user_id': ObjectId(user_id),
            'difficulty': difficulty,
            'completed': False
        })

    def update_session(self, session_id, update_data):
        """Met à jour une session de jeu"""
        self.collection.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': update_data}
        )

    def complete_session(self, session_id, final_score):
        """Marque une session comme complétée avec le score final"""
        self.collection.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': {
                'completed': True,
                'final_score': final_score,
                'end_time': datetime.utcnow()
            }}
        )

    def get_user_sessions(self, user_id, limit=10):
        """Récupère les sessions d'un utilisateur"""
        return list(self.collection.find(
            {'user_id': ObjectId(user_id)},
            sort=[('start_time', -1)],
            limit=limit
        ))

    def get_session_by_id(self, session_id):
        """Récupère une session par son ID"""
        return self.collection.find_one({'_id': ObjectId(session_id)})

    def reset_session_attempts(self, session_id):
        """Réinitialise les tentatives d'une session"""
        self.collection.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': {'attempts_left': 3}}
        )