import os
from app.models.user import User
from app.models.settings import SiteSettings


def init_database():
    """Initialize database with default admin user and settings"""
    # Create default admin user
    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@assportswear.com')
    admin_password = os.environ.get('ADMIN_PASSWORD', 'admin123')

    if not User.objects(email=admin_email).first():
        admin = User(
            email=admin_email,
            first_name='Admin',
            last_name='User',
            is_admin=True
        )
        admin.set_password(admin_password)
        admin.save()
        print(f"Created admin user: {admin_email}")

    # Create default site settings
    if not SiteSettings.objects.first():
        settings = SiteSettings(
            site_name="AS Sportswear",
            tagline="Premium Sports Clothing & Gear",
            email="info@assportswear.com",
            phone="+91 9876543210",
            address="123 Sports Street, Mumbai, India",
            footer_text="Your trusted destination for premium sports clothing and gear.",
            meta_title="AS Sportswear - Premium Sports Clothing & Gear",
            meta_description="Shop the latest sports clothing, footwear, and accessories at AS Sportswear. Quality products at competitive prices."
        )
        settings.save()
        print("Created default site settings")
