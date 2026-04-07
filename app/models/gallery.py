from datetime import datetime
from app import db


class GalleryImage(db.Document):
    title = db.StringField(max_length=200)
    description = db.StringField(max_length=500)
    image = db.StringField(required=True)
    thumbnail = db.StringField()
    tags = db.ListField(db.StringField(max_length=50))
    is_active = db.BooleanField(default=True)
    order = db.IntField(default=0)
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'gallery_images',
        'ordering': ['-created_at'],
        'indexes': [
            'is_active',
            'tags',
            {'fields': ['$title', '$description', '$tags'],
             'default_language': 'english',
             'weights': {'title': 10, 'description': 5, 'tags': 8}}
        ]
    }

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
