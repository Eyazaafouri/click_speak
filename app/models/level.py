from bson.objectid import ObjectId

class Level:
    def __init__(self, db):
        self.collection = db.levels

    def create(self, language_id, name, order, description=None):
        level_data = {
            'language_id': ObjectId(language_id),
            'name': name,
            'order': order,
            'description': description or "",
            'has_lessons': False,  # Nouveau champ
            'has_games': False ,     # Nouveau champ
            'demo': {
            'video_filename': None,  # Stockera le nom du fichier
            'description': ''
            
                }
                }
        result = self.collection.insert_one(level_data)
        return str(result.inserted_id)
    
    def get_by_id(self, level_id):
        """Récupère un niveau par son ID"""
        return self.collection.find_one({'_id': ObjectId(level_id)})

    def get_by_language(self, language_id):
        return list(self.collection.find(
            {'language_id': ObjectId(language_id)}
        ).sort('order', 1))

    def update(self, level_id, **kwargs):
        updates = {k: v for k, v in kwargs.items() if v is not None}
        if updates:
            result = self.collection.update_one(
                {'_id': ObjectId(level_id)},
                {'$set': updates}
            )
            return result.modified_count > 0
        return False

    def delete(self, level_id):
        result = self.collection.delete_one({'_id': ObjectId(level_id)})
        return result.deleted_count > 0

    
    def update_demo(self, level_id, video_filename=None, description=None):
        updates = {}
        if video_filename is not None:
            updates['demo.video_filename'] = video_filename
        if description is not None:
            updates['demo.description'] = description
        
        result = self.collection.update_one(
            {'_id': ObjectId(level_id)},
            {'$set': updates})
        return result.modified_count > 0
     
  