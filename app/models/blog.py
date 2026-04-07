from datetime import datetime
from app import db
from app.models.user import User


class BlogPost(db.Document):
    title = db.StringField(required=True, max_length=200)
    slug = db.StringField(required=True, unique=True, max_length=200)
    content = db.StringField(required=True)
    excerpt = db.StringField(max_length=500)
    featured_image = db.StringField()
    author = db.ReferenceField(User)
    tags = db.ListField(db.StringField(max_length=50))
    is_published = db.BooleanField(default=False)
    views = db.IntField(default=0)
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)
    published_at = db.DateTimeField()

    meta = {
        'collection': 'blog_posts',
        'indexes': ['slug', 'is_published', 'tags', 'created_at'],
        'ordering': ['-created_at']
    }

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        if self.is_published and not self.published_at:
            self.published_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    @property
    def reading_time(self):
        words = len(self.content.split())
        return max(1, words // 200)
