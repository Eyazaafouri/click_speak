from functools import wraps
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import login_user, logout_user, login_required
from ..models import User

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        
        if not all([name, email, password]):
            flash('Veuillez remplir tous les champs', 'danger')
            return redirect(url_for('auth.register'))
        
        try:
            if User.create_user(current_app.db, name, email, password, role):
                flash('Inscription réussie!', 'success')
                return redirect(url_for('auth.login'))
            flash('Cet email est déjà utilisé', 'danger')
        except Exception as e:
            flash(f"Erreur: {str(e)}", 'danger')
    
    return render_template('auth/register.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.verify_user(current_app.db, email, password)
        if user:
            login_user(user)
            session['user_id'] = user.id
            session['user_email'] = user.email
            session['user_role'] = user.role
            print(f"Utilisateur connecté: {user.id}, {user.email}")  # Débogage
            
            if user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('user.list_languages'))
            
        flash('Email ou mot de passe incorrect', 'danger')
    
    return render_template('auth/login.html')

@bp.route('/logout')
@login_required
def logout():
    session.pop('user_id', None)
    session.pop('user_email', None)
    session.pop('user_role', None)
    logout_user()
    
    resp = redirect(url_for('auth.login'))
    resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate'
    resp.headers['Pragma'] = 'no-cache'
    
    flash('Déconnexion réussie', 'success')
    return resp

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session or session['user_role'] != role:
                flash('Accès non autorisé', 'danger')
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator