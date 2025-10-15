# app/games/easy/game_logic.py
from flask import current_app
from app.models.game_question import GameQuestion

class EasyGame:
    def __init__(self, session_id, language_code, questions=None):
        self.session_id = session_id
        self.language_code = language_code
        # Si les questions sont fournies (depuis la session), les utiliser
        if questions is not None:
            self.questions = questions
        else:
            # Sinon, charger depuis la base de données
            self.questions = GameQuestion(current_app.db).get_by_language_and_difficulty(language_code, 'easy')
            if len(self.questions) < 5:
                raise ValueError("Pas assez de questions disponibles pour ce niveau (minimum 5 requis).")
        self.current_question_index = 0
        self.incorrect_attempts = 0

    def get_current_question(self):
        if self.current_question_index < len(self.questions):
            return self.questions[self.current_question_index]
        return None

    def check_answer(self, answer):
        question = self.get_current_question()
        if not question:
            return {'correct': False, 'error': 'No more questions'}

        is_correct = answer.strip().lower() == question['answer'].strip().lower()
        if not is_correct:
            self.incorrect_attempts += 1

        result = {
            'correct': is_correct,
            'correct_answer': question['answer'],
            'explanation': question['explanation'],
            'question': question['question'],
            'incorrect_attempts': self.incorrect_attempts,
            'current_question_index': self.current_question_index,
            'total_questions': len(self.questions)
        }

        if is_correct or self.incorrect_attempts >= 3:
            self.current_question_index += 1
            self.incorrect_attempts = 0

        return result