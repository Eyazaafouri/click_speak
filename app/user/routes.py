# app/user/routes.py
from flask import Blueprint, current_app, render_template, session, redirect, url_for, request, flash
from werkzeug.security import generate_password_hash
from bson.objectid import ObjectId

from app.models.flashcard import Flashcard
from app.models.language import Language
from app.models.level import Level
from ..models.user import User
from flask import current_app
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from ..forms.rating_form import RatingForm  # Ajoutez cette ligne
from datetime import datetime  # Ajoutez cette ligne


bp = Blueprint('user', __name__)

@bp.route('/dashboard')
def dashboard():
    if 'user_role' not in session:
        return redirect(url_for('auth.login'))
    return render_template('user/dashboard.html')

@bp.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user = User.get_by_id(current_app.db, session['user_id'])
    return render_template('user/profile.html', user=user)



@bp.route('/profile/update', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    # Récupération des données
    name = request.form.get('name')
    email = request.form.get('email')
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    
    # Accès à la collection
    users_collection = current_app.db.users
    
    # Récupération de l'utilisateur
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    if not user:
        flash('Utilisateur non trouvé', 'danger')
        return redirect(url_for('user.profile'))

    password_updated = False
    profile_updated = False

    # Traitement du mot de passe
    if new_password:
        if not check_password_hash(user['password'], current_password):
            flash('Mot de passe actuel incorrect', 'danger')
            return redirect(url_for('user.profile'))
        
        if check_password_hash(user['password'], new_password):
            flash('Le nouveau mot de passe doit être différent', 'warning')
            return redirect(url_for('user.profile'))
        
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'password': generate_password_hash(new_password)}}
        )
        password_updated = True

    # Traitement des autres champs
    updates = {}
    if name and name != user.get('name'):
        updates['name'] = name
    if email and email != user.get('email'):
        updates['email'] = email

    if updates:
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': updates}
        )
        profile_updated = True

    # Messages flash explicites
    if password_updated and profile_updated:
        flash('Profil et mot de passe mis à jour avec succès', 'success')
    elif password_updated:
        flash('Mot de passe modifié avec succès', 'success')
    elif profile_updated:
        flash('Profil mis à jour avec succès', 'success')
    else:
        flash('Aucune modification effectuée', 'info')

    return redirect(url_for('user.profile'))
@bp.route('/languages')
def list_languages():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    lang_manager = Language(current_app.db)
    languages = lang_manager.get_all()
    return render_template('user/languages/list.html', languages=languages)

@bp.route('/language/<language_id>/levels')
def list_levels(language_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    lang = Language(current_app.db).get_by_id(language_id)
    levels = Level(current_app.db).get_by_language(language_id)
    return render_template('user/levels/list.html', 
                         language=lang, 
                         levels=levels)
@bp.route('/level/<level_id>/flashcards')
def view_flashcards(level_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    flashcards = Flashcard.get_by_level(current_app.db, level_id)
    level = Level(current_app.db).get_by_id(level_id)
    return render_template('user/flashcards/view.html', 
                         level=level,
                         flashcards=flashcards)
@bp.route('/level/<level_id>/demo')
def view_demo(level_id):
    level = Level(current_app.db).get_by_id(level_id)
    
    
    return render_template('user/demo.html', level=level)

@bp.route('/rate', methods=['GET', 'POST'])
def rate_app():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    form = RatingForm()
    user_id = ObjectId(session['user_id'])
    
    # Vérifier si l'utilisateur a déjà noté
    existing_rating = current_app.db.ratings.find_one({'user_id': user_id})
    
    if form.validate_on_submit():
        rating_data = {
            'user_id': user_id,
            'rating': form.rating.data,
            'comment': form.comment.data,
            'created_at': datetime.utcnow()
        }
        
        if existing_rating:
            # Mise à jour de l'avis existant
            rating_data['updated_at'] = datetime.utcnow()
            current_app.db.ratings.update_one(
                {'_id': existing_rating['_id']},
                {'$set': rating_data}
            )
            flash('Votre avis a été mis à jour!', 'success')
        else:
            # Création d'un nouvel avis
            current_app.db.ratings.insert_one(rating_data)
            flash('Merci pour votre avis!', 'success')
        
        return redirect(url_for('user.profile'))
    
    elif existing_rating:
        # Pré-remplir le formulaire avec l'avis existant
        form.rating.data = existing_rating['rating']
        form.comment.data = existing_rating.get('comment', '')
    
    return render_template('user/rate.html', form=form)

@bp.route('/my_rating')
def view_my_rating():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = ObjectId(session['user_id'])
    rating = current_app.db.ratings.find_one({'user_id': user_id})
    
    return render_template('user/view_rating.html', rating=rating)