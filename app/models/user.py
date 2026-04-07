from datetime import datetime, timedelta
import secrets
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login_manager


class Address(db.EmbeddedDocument):
    full_name = db.StringField(max_length=100)
    phone = db.StringField(max_length=20)
    address_line1 = db.StringField(max_length=200)
    address_line2 = db.StringField(max_length=200)
    city = db.StringField(max_length=100)
    state = db.StringField(max_length=100)
    pincode = db.StringField(max_length=10)
    is_default = db.BooleanField(default=False)


class User(UserMixin, db.Document):
    email = db.EmailField(required=True, unique=True)
    password_hash = db.StringField(required=True)
    first_name = db.StringField(max_length=50)
    last_name = db.StringField(max_length=50)
    phone = db.StringField(max_length=20)
    is_admin = db.BooleanField(default=False)
    is_active = db.BooleanField(default=True)
    addresses = db.EmbeddedDocumentListField(Address)
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    # Password reset fields
    reset_token = db.StringField(max_length=100)
    reset_token_expiry = db.DateTimeField()

    meta = {
        'collection': 'users',
        'indexes': ['email', 'reset_token']
    }

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        return f"{self.first_name or ''} {self.last_name or ''}".strip() or self.email

    def get_default_address(self):
        for addr in self.addresses:
            if addr.is_default:
                return addr
        return self.addresses[0] if self.addresses else None

    def generate_reset_token(self):
        """Generate a password reset token valid for 1 hour."""
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
        self.save()
        return self.reset_token

    def verify_reset_token(self, token):
        """Verify if the reset token is valid and not expired."""
        if self.reset_token != token:
            return False
        if not self.reset_token_expiry:
            return False
        if datetime.utcnow() > self.reset_token_expiry:
            return False
        return True

    def clear_reset_token(self):
        """Clear the reset token after use."""
        self.reset_token = None
        self.reset_token_expiry = None
        self.save()


@login_manager.user_loader
def load_user(user_id):
    return User.objects(id=user_id).first()
