# app/games/utils.py
from datetime import datetime
from bson.objectid import ObjectId

def init_game_session(db, user_id, difficulty):
    """Initialise une nouvelle session de jeu"""
    session_data = {
        'user_id': ObjectId(user_id),
        'difficulty': difficulty,
        'attempts_left': 3,
        'current_score': 0,
        'current_question': 0,
        'incorrect_answers': 0,
        'start_time': datetime.utcnow(),
        'completed': False,
        'questions_answered': 0,
        'total_questions': 5
    }
    return db.game_sessions.insert_one(session_data).inserted_id

def save_game_result(db, session_id, score):
    """Enregistre le résultat final du jeu"""
    db.game_sessions.update_one(
        {'_id': ObjectId(session_id)},
        {'$set': {
            'completed': True,
            'final_score': score,
            'end_time': datetime.utcnow()
        }}
    )
    return True