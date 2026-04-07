from datetime import datetime
from app import db


class SocialLinks(db.EmbeddedDocument):
    facebook = db.StringField(max_length=200)
    instagram = db.StringField(max_length=200)
    twitter = db.StringField(max_length=200)
    youtube = db.StringField(max_length=200)
    whatsapp = db.StringField(max_length=20)


class SiteSettings(db.Document):
    site_name = db.StringField(default="AS Sportswear")
    tagline = db.StringField(max_length=200, default="Premium Sports Clothing & Gear")
    logo = db.StringField()
    favicon = db.StringField()
    email = db.StringField(max_length=100)
    phone = db.StringField(max_length=20)
    address = db.StringField(max_length=500)
    social_links = db.EmbeddedDocumentField(SocialLinks, default=SocialLinks)
    currency = db.StringField(default="INR", max_length=10)
    currency_symbol = db.StringField(default="₹", max_length=5)
    shipping_cost = db.DecimalField(precision=2, default=50)
    free_shipping_threshold = db.DecimalField(precision=2, default=999)
    tax_rate = db.DecimalField(precision=2, default=18)  # GST percentage
    meta_title = db.StringField(max_length=100)
    meta_description = db.StringField(max_length=300)
    footer_text = db.StringField(max_length=500)
    announcement_bar = db.StringField(max_length=200)
    is_announcement_active = db.BooleanField(default=False)
    orders_paused = db.BooleanField(default=False)
    orders_paused_message = db.StringField(max_length=300, default="We are currently not accepting orders. Please check back later.")
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'site_settings',
        'max_documents': 1
    }

    @classmethod
    def get_settings(cls):
        settings = cls.objects.first()
        if not settings:
            settings = cls(site_name="AS Sportswear")
            settings.save()
        return settings

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
