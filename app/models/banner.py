from datetime import datetime
from app import db


class Banner(db.Document):
    title = db.StringField(max_length=200)
    subtitle = db.StringField(max_length=500)
    image = db.StringField(required=True)

    # Call to action
    cta_text = db.StringField(max_length=50, default="Shop Now")
    cta_type = db.StringField(choices=['category', 'product', 'url'], default='category')
    cta_category = db.ReferenceField('Category')
    cta_product = db.ReferenceField('Product')
    cta_url = db.StringField(max_length=500)

    # Display settings
    is_active = db.BooleanField(default=True)
    order = db.IntField(default=0)

    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'banners',
        'ordering': ['order', '-created_at'],
        'indexes': ['is_active', 'order']
    }

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    @property
    def cta_link(self):
        """Get the URL for the call to action based on type"""
        from flask import url_for

        try:
            if self.cta_type == 'category' and self.cta_category:
                return url_for('shop.category', slug=self.cta_category.slug)
            elif self.cta_type == 'product' and self.cta_product:
                return url_for('shop.product_detail', slug=self.cta_product.slug)
            elif self.cta_type == 'url' and self.cta_url:
                return self.cta_url
        except Exception:
            pass
        return url_for('shop.index')

    @classmethod
    def get_active_banners(cls):
        """Get all active banners ordered by order field"""
        return cls.objects(is_active=True).order_by('order', '-created_at')
