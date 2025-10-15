from bson import ObjectId


class Flashcard:
    @staticmethod
    def create(db, level_id, cards):
        """Crée un nouveau document flashcards pour un niveau"""
        return db.flashcards.insert_one({
            "level_id": ObjectId(level_id),
            "cards": cards
        })

    @staticmethod
    def get_by_level(db, level_id):
        """Récupère les flashcards d'un niveau"""
        return db.flashcards.find_one({"level_id": ObjectId(level_id)})

    @staticmethod
    def add_card(db, level_id, new_card):
        """Ajoute une carte à un niveau existant"""
        db.flashcards.update_one(
            {"level_id": ObjectId(level_id)},
            {"$push": {"cards": new_card}},
            upsert=True
        )

    @staticmethod
    def delete_card(db, level_id, card_index):
        """Supprime une carte spécifique"""
        db.flashcards.update_one(
            {"level_id": ObjectId(level_id)},
            {"$unset": {f"cards.{card_index}": ""}}
        )
        db.flashcards.update_one(
            {"level_id": ObjectId(level_id)},
            {"$pull": {"cards": None}}
        )
    
    @staticmethod
    def edit_card(db, level_id, card_index, updated_card):
        """Modifie une carte spécifique"""
        db.flashcards.update_one(
            {"level_id": ObjectId(level_id)},
            {"$set": {f"cards.{card_index}": updated_card}}
        )