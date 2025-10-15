from datetime import datetime
from bson import ObjectId

class Rating:
    """Class to handle ratings stored in MongoDB"""
    def __init__(self, user_id, rating, comment=None, created_at=None, updated_at=None, _id=None):
        self._id = _id or ObjectId()  # MongoDB ObjectId for the document
        self.user_id = user_id
        self.rating = rating
        self.comment = comment
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    @staticmethod
    def create(db, user_id, rating, comment=None):
        """Create and save a new rating to the database"""
        if not (1 <= rating <= 5):
            raise ValueError("Rating must be between 1 and 5")
        rating_doc = Rating(user_id, rating, comment)
        result = db.ratings.insert_one(rating_doc.__dict__)
        return Rating.get_by_id(db, result.inserted_id)

    @staticmethod
    def get_by_id(db, rating_id):
        """Retrieve a rating by its ID"""
        doc = db.ratings.find_one({"_id": ObjectId(rating_id)})
        if doc:
            return Rating(
                _id=doc["_id"],
                user_id=doc["user_id"],
                rating=doc["rating"],
                comment=doc["comment"],
                created_at=doc["created_at"],
                updated_at=doc["updated_at"]
            )
        return None

    @staticmethod
    def get_by_user(db, user_id):
        """Retrieve all ratings for a user"""
        ratings = db.ratings.find({"user_id": user_id})
        return [
            Rating(
                _id=doc["_id"],
                user_id=doc["user_id"],
                rating=doc["rating"],
                comment=doc["comment"],
                created_at=doc["created_at"],
                updated_at=doc["updated_at"]
            )
            for doc in ratings
        ]

    def update(self, db, rating=None, comment=None):
        """Update the rating document"""
        updates = {}
        if rating is not None:
            if not (1 <= rating <= 5):
                raise ValueError("Rating must be between 1 and 5")
            updates["rating"] = rating
        if comment is not None:
            updates["comment"] = comment
        if updates:
            updates["updated_at"] = datetime.utcnow()
            db.ratings.update_one({"_id": self._id}, {"$set": updates})
            self.rating = updates.get("rating", self.rating)
            self.comment = updates.get("comment", self.comment)
            self.updated_at = updates["updated_at"]

    def __repr__(self):
        return f'<Rating {self._id} - User {self.user_id} - {self.rating} stars>'