# app/games/__init__.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from app.models.game_session import GameSession
from app.models.user import User
from app.models.language import Language
from app.games.utils import init_game_session, save_game_result
from app.games.easy.game_logic import EasyGame
from app.games.medium.game_logic import MediumGame
from app.games.hard.game_logic import HardGame
from bson import ObjectId
from flask_login import current_user, login_required

games_bp = Blueprint('games', __name__)

# Routes inchangées : select_language, set_language, levels
@games_bp.route('/start/<difficulty>')
@login_required
def start(difficulty):
    if difficulty not in ['easy', 'medium', 'hard']:
        flash('Niveau invalide.', 'danger')
        return redirect(url_for('main.index'))
    
    if 'game_language' not in session:
        return redirect(url_for('games.select_language'))
    
    # Debug: Log avant de charger les questions
    current_app.logger.info(f"Starting {difficulty} game for language {session['game_language']}")
    
    try:
        if difficulty == 'easy':
            game = EasyGame(None, session['game_language'])
        elif difficulty == 'medium':
            game = MediumGame(None, session['game_language'])
        else:
            game = HardGame(None, session['game_language'])
            
        # Debug: Vérifier le nombre de questions
        if not game.questions or len(game.questions) < 5:
            raise ValueError(f"Pas assez de questions disponibles pour le niveau {difficulty}")
            
    except ValueError as e:
        current_app.logger.error(f"Game start error: {str(e)}")
        flash(f"Impossible de démarrer le jeu: {str(e)}", 'danger')
        return redirect(url_for('games.levels'))
    
    # Debug: Log après chargement des questions
    current_app.logger.info(f"Successfully loaded {len(game.questions)} questions for {difficulty}")
    
    # Supprimer les sessions précédentes
    current_app.db.game_sessions.update_many(
        {'user_id': ObjectId(current_user.id), 'difficulty': difficulty, 'completed': False},
        {'$set': {'completed': True}}
    )
    
    # Initialiser une nouvelle session
    try:
        session_id = init_game_session(current_app.db, current_user.id, difficulty)
        current_app.db.game_sessions.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': {
                'questions': game.questions,
                'total_questions': len(game.questions)
            }}
        )
        current_app.logger.info(f"Game session created: {session_id}")
        return redirect(url_for('games.play', difficulty=difficulty))
    except Exception as e:
        current_app.logger.error(f"Session creation failed: {str(e)}")
        flash("Erreur lors de la création de la session de jeu", 'danger')
        return redirect(url_for('games.levels'))
    
@games_bp.route('/play/<difficulty>')
@login_required
def play(difficulty):
    if 'game_language' not in session:
        return redirect(url_for('games.select_language'))
    
    # Debug
    current_app.logger.info(f"Entering play route for {difficulty}")
    
    language = Language(current_app.db).get_by_code(session['game_language'])
    if not language:
        flash('Langue non trouvée.', 'danger')
        session.pop('game_language', None)
        return redirect(url_for('games.select_language'))
    
    # Trouver la session active
    game_session = current_app.db.game_sessions.find_one({
        'user_id': ObjectId(current_user.id),
        'difficulty': difficulty,
        'completed': False
    })
    
    if not game_session:
        current_app.logger.warning(f"No active session found for {difficulty}, redirecting to start")
        return redirect(url_for('games.start', difficulty=difficulty))
    
    # Debug
    current_app.logger.info(f"Game session found: {game_session['_id']}")
    
    try:
        if difficulty == 'easy':
            game = EasyGame(str(game_session['_id']), session['game_language'], game_session.get('questions', []))
        elif difficulty == 'medium':
            game = MediumGame(str(game_session['_id']), session['game_language'], game_session.get('questions', []))
        else:
            game = HardGame(str(game_session['_id']), session['game_language'], game_session.get('questions', []))
    except ValueError as e:
        current_app.logger.error(f"Game init error: {str(e)}")
        flash(str(e), 'danger')
        return redirect(url_for('games.levels'))
    
    # Définir l'index de la question actuelle
    game.current_question_index = game_session.get('current_question', 0)
    current_app.logger.info(f"Current question index: {game.current_question_index}")
    
    # Obtenir la question actuelle
    question = game.get_current_question()
    if not question:
        current_app.logger.error("No current question available")
        flash('Aucune question disponible.', 'warning')
        return redirect(url_for('games.levels'))
    
    # Debug
    current_app.logger.info(f"Rendering {difficulty} template with question {game.current_question_index + 1}")
    
    return render_template(f'games/levels/{difficulty}.html', 
                         question=question,
                         session=game_session,
                         language=language,
                         question_index=game.current_question_index + 1,
                         total_questions=len(game.questions))
 

@games_bp.route('/submit/<difficulty>', methods=['POST'])
@login_required
def submit_answer(difficulty):
    if 'game_language' not in session:
        return redirect(url_for('games.select_language'))
    
    language = Language(current_app.db).get_by_code(session['game_language'])
    if not language:
        flash('Langue non trouvée.', 'danger')
        session.pop('game_language', None)
        return redirect(url_for('games.select_language'))
    
    session_id = request.form.get('session_id')
    answer = request.form.get('answer')
    
    game_session = current_app.db.game_sessions.find_one({
        '_id': ObjectId(session_id),
        'user_id': ObjectId(current_user.id),
        'difficulty': difficulty,
        'completed': False
    })
    
    if not game_session:
        flash('Session invalide.', 'danger')
        return redirect(url_for('games.start', difficulty=difficulty))
    
    try:
        if difficulty == 'easy':
            game = EasyGame(session_id, session['game_language'], questions=game_session.get('questions', []))
        elif difficulty == 'medium':
            game = MediumGame(session_id, session['game_language'], questions=game_session.get('questions', []))
        else:
            game = HardGame(session_id, session['game_language'], questions=game_session.get('questions', []))
    except ValueError as e:
        flash(str(e), 'danger')
        return redirect(url_for('games.levels'))
    
    game.current_question_index = game_session.get('current_question', 0)
    
    question = game.get_current_question()
    result = game.check_answer(answer)
    
    if 'error' in result:
        flash(result['error'], 'warning')
        return redirect(url_for('games.levels'))
    
    # Ajouter la réponse à la liste des réponses
    answer_data = {
        'question': question['question'],
        'user_answer': answer,
        'correct_answer': question['answer'],
        'correct': result['correct'],
        'explanation': question['explanation']
    }
    
    current_answers = game_session.get('answers', [])
    current_answers.append(answer_data)
    
    update_data = {
        'current_score': game_session['current_score'] + (10 if result['correct'] else 0),
        'incorrect_answers': game_session.get('incorrect_answers', 0) + (1 if not result['correct'] else 0),
        'current_question': game.current_question_index,
        'attempts_left': 3 - (game_session.get('incorrect_answers', 0) + (1 if not result['correct'] else 0)),
        'answers': current_answers
    }
    
    current_app.db.game_sessions.update_one(
        {'_id': ObjectId(session_id)},
        {'$set': update_data}
    )
    
    game_over = False
    if update_data['incorrect_answers'] >= 3:
        game_over = True
        update_data['attempts_left'] = 0
        flash('Vous avez utilisé vos 3 chances !', 'danger')
    elif game.current_question_index >= 5:
        game_over = True
        update_data['current_question'] = 4
        flash('Félicitations ! Vous avez complété toutes les questions !', 'success')
    
    if game_over:
        save_game_result(current_app.db, session_id, update_data['current_score'])
        User(current_user.id).add_game_score(current_app.db, difficulty, update_data['current_score'])
        current_app.db.game_sessions.update_one(
            {'_id': ObjectId(session_id)},
            {'$set': {'completed': True}}
        )
        update_data['attempts_left'] = 0
    
    current_app.db.game_sessions.update_one(
        {'_id': ObjectId(session_id)},
        {'$set': update_data}
    )
    
    return render_template('games/components/result.html',
                         correct=result.get('correct', False),
                         correct_answer=result.get('correct_answer'),
                         explanation=result.get('explanation'),
                         question=result.get('question'),
                         score=update_data['current_score'],
                         incorrect_answers=update_data['incorrect_answers'],
                         question_index=result['current_question_index'] + 1,
                         total_questions=result['total_questions'],
                         difficulty=difficulty,
                         language=language,
                         session_id=session_id)  # Passer session_id au template


@games_bp.route('/select-language')
@login_required
def select_language():
    """Affiche la page de sélection de langue pour les jeux."""
    languages = Language(current_app.db).get_all()
    if not languages:
        flash('Aucune langue disponible. Contactez l\'administrateur.', 'warning')
        return redirect(url_for('user.list_languages'))
    return render_template('games/select_language.html', languages=languages)

@games_bp.route('/set-language', methods=['POST'])
@login_required
def set_language():
    """Enregistre la langue choisie dans la session et redirige vers les niveaux."""
    language_code = request.form.get('language_code')
    language = Language(current_app.db).get_by_code(language_code)
    if language:
        session['game_language'] = language['code']
        return redirect(url_for('games.levels'))
    flash('Langue invalide.', 'danger')
    return redirect(url_for('games.select_language'))

@games_bp.route('/levels')
@login_required
def levels():
    """Affiche les niveaux de jeu, après sélection de la langue."""
    if 'game_language' not in session:
        return redirect(url_for('games.select_language'))
    language = Language(current_app.db).get_by_code(session['game_language'])
    if not language:
        flash('Langue non trouvée.', 'danger')
        session.pop('game_language', None)
        return redirect(url_for('games.select_language'))
    return render_template('games/levels.html', language=language)

@games_bp.route('/history/<session_id>')
@login_required
def game_history(session_id):
    """Affiche l'historique des réponses et le score pour une session de jeu terminée."""
    # Récupérer la session de jeu terminée
    game_session = current_app.db.game_sessions.find_one({
        '_id': ObjectId(session_id),
        'user_id': ObjectId(current_user.id),
        'completed': True
    })

    if not game_session:
        flash('Session de jeu non trouvée ou non terminée.', 'danger')
        return redirect(url_for('games.levels'))

    # Récupérer la langue
    language = Language(current_app.db).get_by_code(session.get('game_language'))
    if not language:
        flash('Langue non trouvée.', 'danger')
        return redirect(url_for('games.select_language'))

    # Récupérer les réponses (peut être vide pour les anciennes sessions)
    answers = game_session.get('answers', [])
    
    return render_template('games/history.html',
                         session=game_session,
                         answers=answers,
                         language=language)