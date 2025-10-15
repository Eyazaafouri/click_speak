from bson.objectid import ObjectId
from flask import current_app
from werkzeug.utils import secure_filename
import os

class Language:
    def __init__(self, db):
        self.collection = db.languages

    def create(self, code, name, icon_filename=None):
        """Crée une nouvelle langue"""
        if self.collection.find_one({'code': code.lower()}):
            return None
        
        language_data = {
            'code': code.lower(),
            'name': name,
            'icon_filename': icon_filename
        }
        result = self.collection.insert_one(language_data)
        return str(result.inserted_id)

    def get_all(self):
        """Récupère toutes les langues"""
        return list(self.collection.find({}))

    def get_by_id(self, language_id):
        """Trouve une langue par son ID"""
        return self.collection.find_one({'_id': ObjectId(language_id)})

    def get_by_code(self, code):
        """Trouve une langue par son code"""
        return self.collection.find_one({'code': code.lower()})

    def update(self, language_id, **kwargs):
        """Met à jour une langue"""
        updates = {k: v for k, v in kwargs.items() if v is not None}
        if updates:
            result = self.collection.update_one(
                {'_id': ObjectId(language_id)},
                {'$set': updates}
            )
            return result.modified_count > 0
        return False

    def delete(self, language_id):
        """Supprime une langue"""
        result = self.collection.delete_one({'_id': ObjectId(language_id)})
        return result.deleted_count > 0

    def save_icon(self, file, code):
        """Sauvegarde l'icône de la langue"""
        if file and self.allowed_file(file.filename):
            filename = secure_filename(f"{code}_{file.filename}")
            filepath = os.path.join(current_app.root_path, current_app.config['LANGUAGE_ICONS_FOLDER'], filename)
            file.save(filepath)
            return filename
        return None

    @staticmethod
    def allowed_file(filename):
        """Vérifie l'extension du fichier"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'svg', 'gif'}