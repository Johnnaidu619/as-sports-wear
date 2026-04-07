from flask import Flask
from flask_mongoengine import MongoEngine
from flask_login import LoginManager
from flask_mail import Mail
from config import Config
import os

db = MongoEngine()
login_manager = LoginManager()
mail = Mail()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'
    mail.init_app(app)

    # Ensure upload directory exists
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'app/static/images/uploads'), exist_ok=True)

    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.shop import shop_bp
    from app.routes.cart import cart_bp
    from app.routes.admin import admin_bp
    from app.routes.blog import blog_bp
    from app.routes.payment import payment_bp
    from app.routes.gallery import gallery_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(shop_bp, url_prefix='/shop')
    app.register_blueprint(cart_bp, url_prefix='/cart')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(blog_bp, url_prefix='/blog')
    app.register_blueprint(payment_bp, url_prefix='/payment')
    app.register_blueprint(gallery_bp, url_prefix='/gallery')

    # Context processors
    @app.context_processor
    def inject_settings():
        from app.models.settings import SiteSettings
        from app.models.category import Category
        settings = SiteSettings.get_settings()
        categories = Category.objects(is_active=True)
        return dict(site_settings=settings, nav_categories=categories)

    @app.context_processor
    def inject_cart():
        from flask_login import current_user
        from app.models.cart import Cart
        cart_count = 0
        if current_user.is_authenticated:
            cart = Cart.objects(user=current_user.id).first()
            if cart:
                cart_count = sum(item.quantity for item in cart.items)
        return dict(cart_count=cart_count)

    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template
        return render_template('errors/404.html'), 404

    # Create default admin and settings
    with app.app_context():
        from app.utils.init_db import init_database
        init_database()

    return app
