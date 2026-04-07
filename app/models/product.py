from datetime import datetime
from app import db
from app.models.category import Category


class ProductImage(db.EmbeddedDocument):
    url = db.StringField(required=True)
    alt_text = db.StringField(max_length=200)
    is_primary = db.BooleanField(default=False)


class ProductVariant(db.EmbeddedDocument):
    size = db.StringField(max_length=20)
    color = db.StringField(max_length=50)
    sku = db.StringField(max_length=50)
    price = db.DecimalField(precision=2)
    stock = db.IntField(default=0)


class CustomField(db.EmbeddedDocument):
    """Custom field definition for product customization"""
    name = db.StringField(required=True, max_length=100)
    field_type = db.StringField(required=True, choices=['text', 'textarea', 'image'])
    placeholder = db.StringField(max_length=200)
    is_required = db.BooleanField(default=False)
    max_length = db.IntField(default=100)  # For text fields


class Product(db.Document):
    name = db.StringField(required=True, max_length=200)
    slug = db.StringField(required=True, unique=True, max_length=200)
    description = db.StringField()
    short_description = db.StringField(max_length=500)
    category = db.ReferenceField(Category, reverse_delete_rule=db.NULLIFY)
    price = db.DecimalField(required=True, precision=2)
    compare_price = db.DecimalField(precision=2)  # Original price for showing discount
    sku = db.StringField(max_length=50)
    stock = db.IntField(default=0)
    images = db.EmbeddedDocumentListField(ProductImage)
    variants = db.EmbeddedDocumentListField(ProductVariant)
    sizes = db.ListField(db.StringField(max_length=20))
    colors = db.ListField(db.StringField(max_length=50))
    tags = db.ListField(db.StringField(max_length=50))
    custom_fields = db.EmbeddedDocumentListField(CustomField)
    is_active = db.BooleanField(default=True)
    is_featured = db.BooleanField(default=False)
    weight = db.DecimalField(precision=2)  # in kg
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'products',
        'strict': False,
        'indexes': [
            'slug',
            'category',
            'is_active',
            'is_featured',
            {'fields': ['$name', '$description', '$tags'],
             'default_language': 'english'}
        ],
        'ordering': ['-created_at']
    }

    def __str__(self):
        return self.name

    @property
    def primary_image(self):
        for img in self.images:
            if img.is_primary:
                return img.url
        return self.images[0].url if self.images else '/static/images/placeholder.png'

    @property
    def discount_percent(self):
        if self.compare_price and self.compare_price > self.price:
            return int(((self.compare_price - self.price) / self.compare_price) * 100)
        return 0

    @property
    def in_stock(self):
        return self.stock > 0

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
