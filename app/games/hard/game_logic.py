from flask import current_app
from app.models.game_question import GameQuestion

class HardGame:
    def __init__(self, session_id, language_code, questions=None):
        self.session_id = session_id
        self.language_code = language_code
        if questions is not None:
            self.questions = questions
        else:
            self.questions = GameQuestion(current_app.db).get_by_language_and_difficulty(language_code, 'hard')
            if len(self.questions) < 5:  # Encore plus de questions pour le niveau difficile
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

        # Pour le niveau difficile, on accepte plusieurs réponses possibles
        correct_answers = [a.strip().lower() for a in question['answer'].split('|')]
        is_correct = answer.strip().lower() in correct_answers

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

        if is_correct or self.incorrect_attempts >= 3:  # 3 tentative pour le niveau difficile
            self.current_question_index += 1
            self.incorrect_attempts = 0

        return result