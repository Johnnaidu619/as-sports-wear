from datetime import datetime
from app import db


class Category(db.Document):
    name = db.StringField(required=True, max_length=100)
    slug = db.StringField(required=True, unique=True, max_length=100)
    description = db.StringField(max_length=500)
    image = db.StringField()
    parent = db.ReferenceField('self', reverse_delete_rule=db.NULLIFY)
    is_active = db.BooleanField(default=True)
    order = db.IntField(default=0)
    created_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'categories',
        'indexes': ['slug', 'is_active'],
        'ordering': ['order', 'name']
    }

    def __str__(self):
        return self.name

    @property
    def product_count(self):
        from app.models.product import Product
        return Product.objects(category=self, is_active=True).count()
