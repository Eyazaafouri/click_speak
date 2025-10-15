from flask import Blueprint, app, current_app, render_template, session, redirect, url_for, request, flash
from app.models import User
from bson.objectid import ObjectId
from app.models import Language
from app.models.level import Level
from app.models.flashcard import Flashcard
from werkzeug.utils import secure_filename
import os
from ..models import Rating  
bp = Blueprint('admin', __name__)

@bp.route('/dashboard')
def dashboard():
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))

    # Compter le nombre d'utilisateurs
    user_count = current_app.db.users.count_documents({})
    # Compter le nombre de langues
    language_count = current_app.db.languages.count_documents({})
    # Compter le nombre d'avis
    ratings_count = current_app.db.ratings.count_documents({})

    return render_template(
        'admin/dashboard.html',
        user_count=user_count,
        language_count=language_count,
        ratings_count=ratings_count
    )

@bp.route('/users')
def list_users():
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    users = User.get_all_users(current_app.db)
    return render_template('admin/users.html', users=users)

@bp.route('/user/edit/<user_id>', methods=['GET', 'POST'])
def edit_user(user_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        role = request.form.get('role')
        
        if User.update_user(current_app.db, user_id, name=name, email=email, role=role):
            flash('User updated successfully', 'success')
        else:
            flash('No changes made or update failed', 'warning')
        
        return redirect(url_for('admin.list_users'))
    
    user = User.get_by_id(current_app.db, user_id)
    if not user:
        flash('User not found', 'danger')
        return redirect(url_for('admin.list_users'))
    
    return render_template('admin/edit_user.html', user=user)

@bp.route('/user/delete/<user_id>')
def delete_user(user_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    if User.delete_user(current_app.db, user_id):
        flash('User deleted successfully', 'success')
    else:
        flash('User deletion failed', 'danger')
    
    return redirect(url_for('admin.list_users'))


@bp.route('/languages')
def list_languages():
    lang_manager = Language(current_app.db)
    languages = lang_manager.get_all()
    return render_template('admin/languages/list.html', languages=languages)

@bp.route('/language/add', methods=['GET', 'POST'])
def add_language():
    lang_manager = Language(current_app.db)
    
    if request.method == 'POST':
        code = request.form.get('code', '').strip()
        name = request.form.get('name', '').strip()
        icon = request.files.get('icon')

        if not code or not name:
            flash('Le code et le nom sont obligatoires', 'danger')
            return redirect(url_for('admin.add_language'))

        # Gestion de l'icône
        icon_filename = lang_manager.save_icon(icon, code) if icon else None

        if lang_manager.create(code, name, icon_filename):
            flash('Langue créée avec succès!', 'success')
            return redirect(url_for('admin.list_languages'))
        
        flash('Ce code de langue existe déjà', 'danger')

    return render_template('admin/languages/add.html')

@bp.route('/language/edit/<language_id>', methods=['GET', 'POST'])
def edit_language(language_id):
    lang_manager = Language(current_app.db)
    language = lang_manager.get_by_id(language_id)
    
    if not language:
        flash('Langue introuvable', 'danger')
        return redirect(url_for('admin.list_languages'))

    if request.method == 'POST':
        updates = {}
        new_code = request.form.get('code', '').strip()
        new_name = request.form.get('name', '').strip()
        icon = request.files.get('icon')

        if new_code: updates['code'] = new_code.lower()
        if new_name: updates['name'] = new_name
        if icon:
            icon_filename = lang_manager.save_icon(icon, updates.get('code', language['code']))
            if icon_filename: updates['icon_filename'] = icon_filename

        if lang_manager.update(language_id, **updates):
            flash('Langue mise à jour!', 'success')
        else:
            flash('Aucune modification effectuée', 'info')
        
        return redirect(url_for('admin.list_languages'))

    return render_template('admin/languages/edit.html', language=language)

@bp.route('/language/delete/<language_id>')
def delete_language(language_id):
    lang_manager = Language(current_app.db)
    if lang_manager.delete(language_id):
        flash('Langue supprimée', 'success')
    else:
        flash('Erreur lors de la suppression', 'danger')
    return redirect(url_for('admin.list_languages'))

@bp.route('/language/<language_id>/levels')
def list_levels(language_id):
    lang = Language(current_app.db).get_by_id(language_id)
    levels = Level(current_app.db).get_by_language(language_id)
    return render_template('admin/levels/list.html', 
                         language=lang, 
                         levels=levels)

@bp.route('/language/<language_id>/level/add', methods=['GET', 'POST'])
def add_level(language_id):
    lang = Language(current_app.db).get_by_id(language_id)
    level_manager = Level(current_app.db)
    
    if request.method == 'POST':
        name = request.form.get('name')
        order = int(request.form.get('order'))
        description = request.form.get('description')
        
        if level_manager.create(language_id, name, order, description):
            flash('Niveau créé avec succès!', 'success')
            return redirect(url_for('admin.list_levels', language_id=language_id))
        
        flash('Erreur lors de la création', 'danger')
    
    # Trouve le prochain ordre disponible
    last_level = level_manager.get_by_language(language_id)[-1] if level_manager.get_by_language(language_id) else None
    next_order = last_level['order'] + 1 if last_level else 1
    
    return render_template('admin/levels/add.html', 
                         language=lang,
                         next_order=next_order)

@bp.route('/level/<level_id>/edit', methods=['GET', 'POST'])
def edit_level(level_id):
    level_manager = Level(current_app.db)
    level = level_manager.get_by_id(level_id)
    
    if not level:
        flash('Niveau introuvable', 'danger')
        return redirect(url_for('admin.list_languages'))

    if request.method == 'POST':
        updates = {
            'name': request.form.get('name'),
            'order': int(request.form.get('order')),
            'description': request.form.get('description')
        }
        
        if level_manager.update(level_id, **updates):
            flash('Niveau mis à jour!', 'success')
        else:
            flash('Aucune modification effectuée', 'info')
        
        return redirect(url_for('admin.list_levels', language_id=str(level['language_id'])))

    return render_template('admin/levels/edit.html', level=level)

@bp.route('/level/<level_id>/delete')
def delete_level(level_id):
    level_manager = Level(current_app.db)
    level = level_manager.get_by_id(level_id)
    
    if level and level_manager.delete(level_id):
        flash('Niveau supprimé', 'success')
    else:
        flash('Erreur lors de la suppression', 'danger')
    
    return redirect(url_for('admin.list_levels', language_id=str(level['language_id'])))


@bp.route('/level/<level_id>/flashcards')
def list_flashcards(level_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    flashcards = Flashcard.get_by_level(current_app.db, level_id)
    level = Level(current_app.db).get_by_id(level_id)
    return render_template('admin/flashcards/list.html', 
                         level=level,
                         flashcards=flashcards)

@bp.route('/level/<level_id>/flashcard/add', methods=['GET', 'POST'])
def add_flashcard(level_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        # Gestion de l'upload image
        image_file = request.files.get('image')
        image_filename = None
        if image_file and allowed_file(image_file.filename, {'png', 'jpg', 'jpeg', 'gif'}):
            image_filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], image_filename))

        # Gestion de l'upload audio
        audio_file = request.files.get('audio')
        audio_filename = None
        if audio_file and allowed_file(audio_file.filename, {'mp3', 'wav'}):
            audio_filename = secure_filename(audio_file.filename)
            audio_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], audio_filename))

        new_card = {
            "image": image_filename,
            "audio": audio_filename
        }

        Flashcard.add_card(current_app.db, level_id, new_card)
        flash('Flashcard ajoutée!', 'success')
        return redirect(url_for('admin.list_flashcards', level_id=level_id))
    
    level = Level(current_app.db).get_by_id(level_id)
    return render_template('admin/flashcards/add.html', level=level)

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

@bp.route('/level/<level_id>/flashcard/<int:card_index>/edit', methods=['GET', 'POST'])
def edit_flashcard(level_id, card_index):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    flashcards = Flashcard.get_by_level(current_app.db, level_id)
    level = Level(current_app.db).get_by_id(level_id)
    
    if not flashcards or card_index >= len(flashcards['cards']):
        flash('Flashcard non trouvée', 'error')
        return redirect(url_for('admin.list_flashcards', level_id=level_id))
    
    if request.method == 'POST':
        card = flashcards['cards'][card_index]
        
        # Gestion de l'image
        image_file = request.files.get('image')
        image_filename = card.get('image')
        
        if image_file and allowed_file(image_file.filename, {'png', 'jpg', 'jpeg', 'gif'}):
            # Supprimer l'ancienne image si elle existe
            if image_filename:
                try:
                    os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], image_filename))
                except OSError:
                    pass
            # Sauvegarder la nouvelle image
            image_filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], image_filename))
        
        # Gestion de l'audio
        audio_file = request.files.get('audio')
        audio_filename = card.get('audio')
        
        if audio_file and allowed_file(audio_file.filename, {'mp3', 'wav'}):
            # Supprimer l'ancien audio s'il existe
            if audio_filename:
                try:
                    os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], audio_filename))
                except OSError:
                    pass
            # Sauvegarder le nouvel audio
            audio_filename = secure_filename(audio_file.filename)
            audio_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], audio_filename))
        
        updated_card = {
            "image": image_filename,
            "audio": audio_filename
        }

        Flashcard.edit_card(current_app.db, level_id, card_index, updated_card)
        flash('Flashcard modifiée!', 'success')
        return redirect(url_for('admin.list_flashcards', level_id=level_id))
    
    card = flashcards['cards'][card_index]
    return render_template('admin/flashcards/edit.html', 
                         level=level,
                         card=card,
                         card_index=card_index)

@bp.route('/level/<level_id>/flashcard/<int:card_index>/delete', methods=['POST'])
def delete_flashcard(level_id, card_index):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    flashcards = Flashcard.get_by_level(current_app.db, level_id)
    
    if flashcards and card_index < len(flashcards['cards']):
        # Supprimer les fichiers associés s'ils existent
        card = flashcards['cards'][card_index]
        if card.get('image'):
            try:
                os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], card['image']))
            except OSError:
                pass
        if card.get('audio'):
            try:
                os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], card['audio']))
            except OSError:
                pass
        
        Flashcard.delete_card(current_app.db, level_id, card_index)
        flash('Flashcard supprimée!', 'success')
    
    return redirect(url_for('admin.list_flashcards', level_id=level_id))

from werkzeug.utils import secure_filename
import os

# Ajoutez cette fonction pour vérifier les extensions

@bp.route('/level/<level_id>/demo', methods=['GET', 'POST'])
def manage_demo(level_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))
    
    level_manager = Level(current_app.db)
    level = level_manager.get_by_id(level_id)
    
    if not level:
        flash('Niveau introuvable', 'danger')
        return redirect(url_for('admin.list_languages'))

    if request.method == 'POST':
        # Gestion de l'upload vidéo
        video_file = request.files.get('video_file')
        remove_video = request.form.get('remove_video') == 'on'
        description = request.form.get('description', '').strip()
        
        video_filename = None
        
        # Si on demande la suppression de la vidéo existante
        if remove_video and level.get('demo', {}).get('video_filename'):
            try:
                os.remove(os.path.join(current_app.config['DEMOS_FOLDER'], level['demo']['video_filename']))
            except OSError:
                flash("Erreur lors de la suppression de la vidéo", 'warning')
            video_filename = None
        
        # Si un nouveau fichier vidéo est uploadé
        if video_file and video_file.filename != '':
            if not allowed_file(video_file.filename, {'mp4', 'webm', 'ogg'}):
                flash('Format vidéo non supporté. Utilisez MP4, WebM ou OGG.', 'danger')
                return redirect(request.url)
            
            # Supprimer l'ancienne vidéo si elle existe
            if level.get('demo', {}).get('video_filename'):
                try:
                    os.remove(os.path.join(current_app.config['DEMOS_FOLDER'], level['demo']['video_filename']))
                except OSError:
                    pass
            
            # Sauvegarder la nouvelle vidéo
            filename = secure_filename(f"demo_{level_id}_{video_file.filename}")
            video_path = os.path.join(current_app.config['DEMOS_FOLDER'], filename)
            video_file.save(video_path)
            video_filename = filename
        
        # Appel de update_demo avec les bons paramètres
        if video_filename is not None or remove_video or description:
            if level_manager.update_demo(level_id, video_filename=video_filename, description=description):
                flash('Démonstration mise à jour avec succès!', 'success')
            else:
                flash('Aucune modification effectuée', 'info')
        else:
            flash('Aucune modification à enregistrer', 'info')
        
        return redirect(url_for('admin.manage_demo', level_id=level_id))

    return render_template('admin/levels/demo.html', level=level)

@bp.route('/ratings')
def view_ratings():
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))

    pipeline = [
        {
            '$lookup': {
                'from': 'users',
                'localField': 'user_id',
                'foreignField': '_id',
                'as': 'user'
            }
        },
        {
            '$unwind': {
                'path': '$user',
                'preserveNullAndEmptyArrays': True
            }
        },
        {
            '$project': {
                'rating': 1,
                'comment': 1,
                'created_at': 1,
                'updated_at': 1,
                'username': {
                    '$cond': {
                        'if': { '$eq': ['$user', None] },
                        'then': 'Utilisateur inconnu',
                        'else': '$user.name'  # Changez 'username' en 'name'
                    }
                },
                'user_exists': { '$ifNull': ['$user', False] }
            }
        },
        { '$sort': { 'created_at': -1 } }
    ]

    ratings = list(current_app.db.ratings.aggregate(pipeline))
    
    # Debug
    print(f"Nombre de ratings: {len(ratings)}")
    for rating in ratings:
        print(f"Rating: {rating['rating']}, Username: {rating.get('username')}, User Exists: {rating.get('user_exists')}")

    return render_template('admin/ratings.html', ratings=ratings)
@bp.route('/rating_stats')
def rating_stats():
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('auth.login'))

    # Agrégation pour compter les avis par note
    pipeline = [
        {
            '$group': {
                '_id': '$rating',
                'count': {'$sum': 1}
            }
        },
        {
            '$sort': {'_id': 1}
        }
    ]
    ratings_stats = list(current_app.db.ratings.aggregate(pipeline))

    # Calculer le total des avis pour les pourcentages
    total_ratings = sum(stat['count'] for stat in ratings_stats)
    
    # Préparer les données pour le graphique
    labels = ['1 étoile', '2 étoiles', '3 étoiles', '4 étoiles', '5 étoiles']
    counts = [0] * 5  # Nombre d'avis pour chaque note
    percentages = [0] * 5  # Pourcentage pour chaque note
    for stat in ratings_stats:
        rating = stat['_id']
        if 1 <= rating <= 5:
            counts[rating - 1] = stat['count']
            percentages[rating - 1] = (stat['count'] / total_ratings * 100) if total_ratings > 0 else 0

    print(f"Debug - Labels: {labels}, Counts: {counts}, Percentages: {percentages}, Total: {total_ratings}")

    return render_template(
        'admin/rating_stats.html',
        labels=labels,
        counts=counts,
        percentages=percentages,
        total_ratings=total_ratings
    )