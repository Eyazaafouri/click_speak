from bson import ObjectId
import random

class GameQuestion:
    def __init__(self, db):
        self.collection = db.game_questions

    def create(self, language_code, difficulty, question, options, answer, explanation):
        """Crée une nouvelle question pour un jeu."""
        question_data = {
            'language_code': language_code.lower(),
            'difficulty': difficulty.lower(),
            'question': question,
            'options': options,
            'answer': answer,
            'explanation': explanation
        }
        result = self.collection.insert_one(question_data)
        return str(result.inserted_id)

    def get_by_language_and_difficulty(self, language_code, difficulty):
        return list(self.collection.find(
            {'language_code': language_code, 'difficulty': difficulty}
        ).sort('_id', 1))  # Tri par _id pour un ordre cohérent