from datetime import datetime
from app import db


class ContactSubmission(db.Document):
    """Contact form submission model"""
    name = db.StringField(required=True, max_length=100)
    email = db.StringField(required=True, max_length=200)
    phone = db.StringField(max_length=20)
    subject = db.StringField(max_length=50, choices=[
        ('general', 'General Inquiry'),
        ('order', 'Order Related'),
        ('product', 'Product Inquiry'),
        ('return', 'Returns & Refunds'),
        ('feedback', 'Feedback'),
        ('other', 'Other')
    ])
    message = db.StringField(required=True, max_length=5000)
    is_read = db.BooleanField(default=False)
    is_resolved = db.BooleanField(default=False)
    admin_notes = db.StringField(max_length=2000)
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'contact_submissions',
        'indexes': [
            '-created_at',
            'is_read',
            'is_resolved',
            'email'
        ],
        'ordering': ['-created_at']
    }

    def __str__(self):
        return f"Contact from {self.name} ({self.email})"

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    @property
    def subject_display(self):
        """Get human-readable subject"""
        subject_map = {
            'general': 'General Inquiry',
            'order': 'Order Related',
            'product': 'Product Inquiry',
            'return': 'Returns & Refunds',
            'feedback': 'Feedback',
            'other': 'Other'
        }
        return subject_map.get(self.subject, 'General Inquiry')

    @classmethod
    def get_unread_count(cls):
        """Get count of unread submissions"""
        return cls.objects(is_read=False).count()
