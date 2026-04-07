from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.user import User
from app.models.product import Product, ProductImage, CustomField
from app.models.category import Category
from app.models.order import Order
from app.models.blog import BlogPost
from app.models.coupon import Coupon
from app.models.settings import SiteSettings, SocialLinks
from app.models.review import Review
from app.models.contact import ContactSubmission
from app.models.gallery import GalleryImage
from app.models.banner import Banner
from app.utils.helpers import save_image, delete_image, generate_slug

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.before_request
@login_required
@admin_required
def before_request():
    pass


@admin_bp.route('/')
def dashboard():
    # Stats
    total_orders = Order.objects.count()
    pending_orders = Order.objects(status='pending').count()
    total_products = Product.objects.count()
    total_users = User.objects.count()

    # Recent orders
    recent_orders = Order.objects.order_by('-created_at').limit(10)
    for order in recent_orders:
        try:
            order._user_email = order.user.email if order.user else 'Deleted User'
        except Exception:
            order._user_email = 'Deleted User'

    # Revenue
    paid_orders = Order.objects(payment_status='paid')
    total_revenue = sum(float(order.total) for order in paid_orders)

    return render_template('admin/dashboard.html',
                           total_orders=total_orders,
                           pending_orders=pending_orders,
                           total_products=total_products,
                           total_users=total_users,
                           recent_orders=recent_orders,
                           total_revenue=total_revenue)


# ===== PRODUCTS =====
@admin_bp.route('/products')
def products():
    page = int(request.args.get('page', 1))
    per_page = 20
    search = request.args.get('search', '')
    category_id = request.args.get('category')

    query = Product.objects()

    if search:
        query = query.filter(name__icontains=search)
    if category_id:
        query = query.filter(category=category_id)

    total = query.count()
    products = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)
    categories = Category.objects()

    return render_template('admin/products/list.html',
                           products=products,
                           categories=categories,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/products/add', methods=['GET', 'POST'])
def product_add():
    categories = Category.objects(is_active=True)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        slug = request.form.get('slug', '').strip() or generate_slug(name)

        # Check slug uniqueness
        if Product.objects(slug=slug).first():
            slug = f"{slug}-{Product.objects.count() + 1}"

        product = Product(
            name=name,
            slug=slug,
            description=request.form.get('description', ''),
            short_description=request.form.get('short_description', ''),
            price=float(request.form.get('price', 0)),
            compare_price=float(request.form.get('compare_price', 0)) or None,
            sku=request.form.get('sku', ''),
            stock=int(request.form.get('stock', 0)),
            is_active=request.form.get('is_active') == 'on',
            is_featured=request.form.get('is_featured') == 'on'
        )

        category_id = request.form.get('category')
        if category_id:
            product.category = Category.objects(id=category_id).first()

        # Handle sizes and colors
        sizes = request.form.get('sizes', '').strip()
        if sizes:
            product.sizes = [s.strip() for s in sizes.split(',')]

        colors = request.form.get('colors', '').strip()
        if colors:
            product.colors = [c.strip() for c in colors.split(',')]

        tags = request.form.get('tags', '').strip()
        if tags:
            product.tags = [t.strip() for t in tags.split(',')]

        # Handle images
        images = request.files.getlist('images')
        for i, image in enumerate(images):
            if image and image.filename:
                image_url = save_image(image, 'products')
                if image_url:
                    product.images.append(ProductImage(
                        url=image_url,
                        is_primary=(i == 0)
                    ))

        # Handle custom fields
        field_names = request.form.getlist('custom_field_name[]')
        field_types = request.form.getlist('custom_field_type[]')
        field_placeholders = request.form.getlist('custom_field_placeholder[]')

        custom_fields = []
        for i, name in enumerate(field_names):
            if name.strip():
                custom_fields.append(CustomField(
                    name=name.strip(),
                    field_type=field_types[i] if i < len(field_types) else 'text',
                    placeholder=field_placeholders[i] if i < len(field_placeholders) else '',
                    is_required=request.form.get(f'custom_field_required_{i}') == 'on'
                ))
        product.custom_fields = custom_fields

        product.save()
        flash('Product created successfully.', 'success')
        return redirect(url_for('admin.products'))

    return render_template('admin/products/form.html',
                           product=None,
                           categories=categories)


@admin_bp.route('/products/edit/<product_id>', methods=['GET', 'POST'])
def product_edit(product_id):
    product = Product.objects(id=product_id).first_or_404()
    categories = Category.objects(is_active=True)

    if request.method == 'POST':
        product.name = request.form.get('name', '').strip()
        product.slug = request.form.get('slug', '').strip() or generate_slug(product.name)
        product.description = request.form.get('description', '')
        product.short_description = request.form.get('short_description', '')
        product.price = float(request.form.get('price', 0))
        product.compare_price = float(request.form.get('compare_price', 0)) or None
        product.sku = request.form.get('sku', '')
        product.stock = int(request.form.get('stock', 0))
        product.is_active = request.form.get('is_active') == 'on'
        product.is_featured = request.form.get('is_featured') == 'on'

        category_id = request.form.get('category')
        if category_id:
            product.category = Category.objects(id=category_id).first()
        else:
            product.category = None

        sizes = request.form.get('sizes', '').strip()
        product.sizes = [s.strip() for s in sizes.split(',')] if sizes else []

        colors = request.form.get('colors', '').strip()
        product.colors = [c.strip() for c in colors.split(',')] if colors else []

        tags = request.form.get('tags', '').strip()
        product.tags = [t.strip() for t in tags.split(',')] if tags else []

        # Handle new images
        images = request.files.getlist('images')
        for image in images:
            if image and image.filename:
                image_url = save_image(image, 'products')
                if image_url:
                    product.images.append(ProductImage(url=image_url, is_primary=False))

        # Set primary image
        primary_idx = request.form.get('primary_image')
        if primary_idx and primary_idx.isdigit():
            for i, img in enumerate(product.images):
                img.is_primary = (i == int(primary_idx))

        # Handle custom fields
        field_names = request.form.getlist('custom_field_name[]')
        field_types = request.form.getlist('custom_field_type[]')
        field_placeholders = request.form.getlist('custom_field_placeholder[]')

        custom_fields = []
        for i, name in enumerate(field_names):
            if name.strip():
                custom_fields.append(CustomField(
                    name=name.strip(),
                    field_type=field_types[i] if i < len(field_types) else 'text',
                    placeholder=field_placeholders[i] if i < len(field_placeholders) else '',
                    is_required=request.form.get(f'custom_field_required_{i}') == 'on'
                ))
        product.custom_fields = custom_fields

        product.save()
        flash('Product updated successfully.', 'success')
        return redirect(url_for('admin.products'))

    return render_template('admin/products/form.html',
                           product=product,
                           categories=categories)


@admin_bp.route('/products/delete/<product_id>', methods=['POST'])
def product_delete(product_id):
    product = Product.objects(id=product_id).first_or_404()
    # Delete associated images
    for img in product.images:
        delete_image(img.url)
    product.delete()
    flash('Product deleted.', 'success')
    return redirect(url_for('admin.products'))


@admin_bp.route('/products/delete-image/<product_id>/<int:image_index>', methods=['POST'])
def product_delete_image(product_id, image_index):
    product = Product.objects(id=product_id).first_or_404()
    if 0 <= image_index < len(product.images):
        delete_image(product.images[image_index].url)
        product.images.pop(image_index)
        product.save()
    return jsonify({'success': True})


# ===== CATEGORIES =====
@admin_bp.route('/categories')
def categories():
    page = int(request.args.get('page', 1))
    per_page = 20

    query = Category.objects()
    total = query.count()
    categories = query.order_by('order', 'name').skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/categories/list.html',
                           categories=categories,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/categories/add', methods=['GET', 'POST'])
def category_add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        slug = request.form.get('slug', '').strip() or generate_slug(name)

        if Category.objects(slug=slug).first():
            slug = f"{slug}-{Category.objects.count() + 1}"

        category = Category(
            name=name,
            slug=slug,
            description=request.form.get('description', ''),
            is_active=request.form.get('is_active') == 'on',
            order=int(request.form.get('order', 0))
        )

        parent_id = request.form.get('parent')
        if parent_id:
            category.parent = Category.objects(id=parent_id).first()

        image = request.files.get('image')
        if image and image.filename:
            category.image = save_image(image, 'categories')

        category.save()
        flash('Category created successfully.', 'success')
        return redirect(url_for('admin.categories'))

    categories = Category.objects()
    return render_template('admin/categories/form.html',
                           category=None,
                           categories=categories)


@admin_bp.route('/categories/edit/<category_id>', methods=['GET', 'POST'])
def category_edit(category_id):
    category = Category.objects(id=category_id).first_or_404()

    if request.method == 'POST':
        category.name = request.form.get('name', '').strip()
        category.slug = request.form.get('slug', '').strip() or generate_slug(category.name)
        category.description = request.form.get('description', '')
        category.is_active = request.form.get('is_active') == 'on'
        category.order = int(request.form.get('order', 0))

        parent_id = request.form.get('parent')
        if parent_id and parent_id != str(category.id):
            category.parent = Category.objects(id=parent_id).first()
        else:
            category.parent = None

        image = request.files.get('image')
        if image and image.filename:
            if category.image:
                delete_image(category.image)
            category.image = save_image(image, 'categories')

        category.save()
        flash('Category updated successfully.', 'success')
        return redirect(url_for('admin.categories'))

    categories = Category.objects(id__ne=category.id)
    return render_template('admin/categories/form.html',
                           category=category,
                           categories=categories)


@admin_bp.route('/categories/delete/<category_id>', methods=['POST'])
def category_delete(category_id):
    category = Category.objects(id=category_id).first_or_404()
    if category.image:
        delete_image(category.image)
    category.delete()
    flash('Category deleted.', 'success')
    return redirect(url_for('admin.categories'))


# ===== ORDERS =====
@admin_bp.route('/orders')
def orders():
    page = int(request.args.get('page', 1))
    per_page = 20
    status = request.args.get('status')
    payment_status = request.args.get('payment_status')

    query = Order.objects()

    if status:
        query = query.filter(status=status)
    if payment_status:
        query = query.filter(payment_status=payment_status)

    total = query.count()
    orders = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)
    for order in orders:
        try:
            order._user_email = order.user.email if order.user else 'Deleted User'
        except Exception:
            order._user_email = 'Deleted User'

    return render_template('admin/orders/list.html',
                           orders=orders,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/orders/<order_id>')
def order_detail(order_id):
    order = Order.objects(id=order_id).first_or_404()
    try:
        order._user_ref = order.user if order.user else None
    except Exception:
        order._user_ref = None
    return render_template('admin/orders/detail.html', order=order)


@admin_bp.route('/orders/<order_id>/update', methods=['POST'])
def order_update(order_id):
    order = Order.objects(id=order_id).first_or_404()

    old_status = order.status
    status = request.form.get('status')
    if status:
        order.status = status

    tracking_number = request.form.get('tracking_number')
    if tracking_number:
        order.tracking_number = tracking_number

    notes = request.form.get('notes')
    if notes:
        order.notes = notes

    order.save()

    # Send status update email if status changed
    if status and status != old_status:
        try:
            from app.utils.email import send_order_status_update_email
            send_order_status_update_email(order)
        except Exception:
            pass  # Don't fail if email fails

    flash('Order updated successfully.', 'success')
    return redirect(url_for('admin.order_detail', order_id=order_id))


# ===== BLOG =====
@admin_bp.route('/blog')
def blog_posts():
    page = int(request.args.get('page', 1))
    per_page = 20

    query = BlogPost.objects()
    total = query.count()
    posts = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/blog/list.html',
                           posts=posts,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/blog/add', methods=['GET', 'POST'])
def blog_add():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        slug = request.form.get('slug', '').strip() or generate_slug(title)

        if BlogPost.objects(slug=slug).first():
            slug = f"{slug}-{BlogPost.objects.count() + 1}"

        post = BlogPost(
            title=title,
            slug=slug,
            content=request.form.get('content', ''),
            excerpt=request.form.get('excerpt', ''),
            author=current_user.id,
            is_published=request.form.get('is_published') == 'on'
        )

        tags = request.form.get('tags', '').strip()
        if tags:
            post.tags = [t.strip() for t in tags.split(',')]

        image = request.files.get('featured_image')
        if image and image.filename:
            post.featured_image = save_image(image, 'blog')

        post.save()
        flash('Blog post created successfully.', 'success')
        return redirect(url_for('admin.blog_posts'))

    return render_template('admin/blog/form.html', post=None)


@admin_bp.route('/blog/edit/<post_id>', methods=['GET', 'POST'])
def blog_edit(post_id):
    post = BlogPost.objects(id=post_id).first_or_404()

    if request.method == 'POST':
        post.title = request.form.get('title', '').strip()
        post.slug = request.form.get('slug', '').strip() or generate_slug(post.title)
        post.content = request.form.get('content', '')
        post.excerpt = request.form.get('excerpt', '')
        post.is_published = request.form.get('is_published') == 'on'

        tags = request.form.get('tags', '').strip()
        post.tags = [t.strip() for t in tags.split(',')] if tags else []

        image = request.files.get('featured_image')
        if image and image.filename:
            if post.featured_image:
                delete_image(post.featured_image)
            post.featured_image = save_image(image, 'blog')

        post.save()
        flash('Blog post updated successfully.', 'success')
        return redirect(url_for('admin.blog_posts'))

    return render_template('admin/blog/form.html', post=post)


@admin_bp.route('/blog/delete/<post_id>', methods=['POST'])
def blog_delete(post_id):
    post = BlogPost.objects(id=post_id).first_or_404()
    if post.featured_image:
        delete_image(post.featured_image)
    post.delete()
    flash('Blog post deleted.', 'success')
    return redirect(url_for('admin.blog_posts'))


# ===== COUPONS =====
@admin_bp.route('/coupons')
def coupons():
    page = int(request.args.get('page', 1))
    per_page = 20

    query = Coupon.objects()
    total = query.count()
    coupons = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/coupons/list.html',
                           coupons=coupons,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/coupons/add', methods=['GET', 'POST'])
def coupon_add():
    if request.method == 'POST':
        from datetime import datetime

        coupon = Coupon(
            code=request.form.get('code', '').upper().strip(),
            description=request.form.get('description', ''),
            discount_type=request.form.get('discount_type', 'percentage'),
            discount_value=float(request.form.get('discount_value', 0)),
            min_order_amount=float(request.form.get('min_order_amount', 0)) or None,
            max_discount=float(request.form.get('max_discount', 0)) or None,
            usage_limit=int(request.form.get('usage_limit', 0)) or None,
            per_user_limit=int(request.form.get('per_user_limit', 1)),
            is_active=request.form.get('is_active') == 'on'
        )

        valid_until = request.form.get('valid_until')
        if valid_until:
            coupon.valid_until = datetime.strptime(valid_until, '%Y-%m-%d')

        coupon.save()
        flash('Coupon created successfully.', 'success')
        return redirect(url_for('admin.coupons'))

    return render_template('admin/coupons/form.html', coupon=None)


@admin_bp.route('/coupons/edit/<coupon_id>', methods=['GET', 'POST'])
def coupon_edit(coupon_id):
    coupon = Coupon.objects(id=coupon_id).first_or_404()

    if request.method == 'POST':
        from datetime import datetime

        coupon.code = request.form.get('code', '').upper().strip()
        coupon.description = request.form.get('description', '')
        coupon.discount_type = request.form.get('discount_type', 'percentage')
        coupon.discount_value = float(request.form.get('discount_value', 0))
        coupon.min_order_amount = float(request.form.get('min_order_amount', 0)) or None
        coupon.max_discount = float(request.form.get('max_discount', 0)) or None
        coupon.usage_limit = int(request.form.get('usage_limit', 0)) or None
        coupon.per_user_limit = int(request.form.get('per_user_limit', 1))
        coupon.is_active = request.form.get('is_active') == 'on'

        valid_until = request.form.get('valid_until')
        if valid_until:
            coupon.valid_until = datetime.strptime(valid_until, '%Y-%m-%d')
        else:
            coupon.valid_until = None

        coupon.save()
        flash('Coupon updated successfully.', 'success')
        return redirect(url_for('admin.coupons'))

    return render_template('admin/coupons/form.html', coupon=coupon)


@admin_bp.route('/coupons/delete/<coupon_id>', methods=['POST'])
def coupon_delete(coupon_id):
    coupon = Coupon.objects(id=coupon_id).first_or_404()
    coupon.delete()
    flash('Coupon deleted.', 'success')
    return redirect(url_for('admin.coupons'))


# ===== USERS =====
@admin_bp.route('/users')
def users():
    page = int(request.args.get('page', 1))
    per_page = 20
    search = request.args.get('search', '')

    query = User.objects()

    if search:
        query = query.filter(email__icontains=search)

    total = query.count()
    users = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/users/list.html',
                           users=users,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/users/<user_id>/toggle-admin', methods=['POST'])
def toggle_admin(user_id):
    user = User.objects(id=user_id).first_or_404()
    if str(user.id) != str(current_user.id):  # Can't demote yourself
        user.is_admin = not user.is_admin
        user.save()
        flash(f'Admin status updated for {user.email}', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<user_id>/toggle-active', methods=['POST'])
def toggle_active(user_id):
    user = User.objects(id=user_id).first_or_404()
    if str(user.id) != str(current_user.id):  # Can't deactivate yourself
        user.is_active = not user.is_active
        user.save()
        flash(f'User {user.email} {"activated" if user.is_active else "deactivated"}', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<user_id>/delete', methods=['POST'])
def delete_user(user_id):
    user = User.objects(id=user_id).first_or_404()
    if str(user.id) != str(current_user.id):  # Can't delete yourself
        email = user.email
        Order.objects(user=user).update(unset__user=True)
        BlogPost.objects(author=user).update(unset__author=True)
        user.delete()
        flash(f'User {email} has been deleted', 'success')
    else:
        flash('You cannot delete your own account', 'error')
    return redirect(url_for('admin.users'))


# ===== SETTINGS =====
@admin_bp.route('/settings', methods=['GET', 'POST'])
def settings():
    settings = SiteSettings.get_settings()

    if request.method == 'POST':
        settings.site_name = request.form.get('site_name', 'AS Sportswear')
        settings.tagline = request.form.get('tagline', '')
        settings.email = request.form.get('email', '')
        settings.phone = request.form.get('phone', '')
        settings.address = request.form.get('address', '')
        settings.currency_symbol = request.form.get('currency_symbol', '₹')
        settings.shipping_cost = float(request.form.get('shipping_cost', 50))
        settings.free_shipping_threshold = float(request.form.get('free_shipping_threshold', 999))
        settings.tax_rate = float(request.form.get('tax_rate', 18))
        settings.meta_title = request.form.get('meta_title', '')
        settings.meta_description = request.form.get('meta_description', '')
        settings.footer_text = request.form.get('footer_text', '')
        settings.announcement_bar = request.form.get('announcement_bar', '')
        settings.is_announcement_active = request.form.get('is_announcement_active') == 'on'
        settings.orders_paused = request.form.get('orders_paused') == 'on'
        settings.orders_paused_message = request.form.get('orders_paused_message', 'We are currently not accepting orders. Please check back later.')

        # Social links
        if not settings.social_links:
            settings.social_links = SocialLinks()
        settings.social_links.facebook = request.form.get('facebook', '')
        settings.social_links.instagram = request.form.get('instagram', '')
        settings.social_links.twitter = request.form.get('twitter', '')
        settings.social_links.youtube = request.form.get('youtube', '')
        settings.social_links.whatsapp = request.form.get('whatsapp', '')

        # Logo
        logo = request.files.get('logo')
        if logo and logo.filename:
            if settings.logo:
                delete_image(settings.logo)
            settings.logo = save_image(logo, 'site')

        # Favicon
        favicon = request.files.get('favicon')
        if favicon and favicon.filename:
            if settings.favicon:
                delete_image(settings.favicon)
            settings.favicon = save_image(favicon, 'site')

        settings.save()
        flash('Settings updated successfully.', 'success')
        return redirect(url_for('admin.settings'))

    return render_template('admin/settings.html', settings=settings)


# ===== REVIEWS =====
@admin_bp.route('/reviews')
def reviews():
    page = int(request.args.get('page', 1))
    per_page = 20
    product_id = request.args.get('product')

    query = Review.objects()

    if product_id:
        query = query.filter(product=product_id)

    total = query.count()
    reviews = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/reviews/list.html',
                           reviews=reviews,
                           page=page,
                           total=total,
                           per_page=per_page)


@admin_bp.route('/reviews/delete/<review_id>', methods=['POST'])
def review_delete(review_id):
    review = Review.objects(id=review_id).first_or_404()
    review.delete()
    flash('Review deleted successfully.', 'success')

    # Check if there's a redirect URL
    next_url = request.form.get('next') or request.referrer
    if next_url:
        return redirect(next_url)
    return redirect(url_for('admin.reviews'))


# Contact Submissions Routes
@admin_bp.route('/contacts')
def contacts():
    page = int(request.args.get('page', 1))
    per_page = 20
    status_filter = request.args.get('status', '')

    query = ContactSubmission.objects()

    if status_filter == 'unread':
        query = query.filter(is_read=False)
    elif status_filter == 'read':
        query = query.filter(is_read=True)
    elif status_filter == 'resolved':
        query = query.filter(is_resolved=True)

    total = query.count()
    unread_count = ContactSubmission.get_unread_count()
    submissions = query.order_by('-created_at').skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/contacts/list.html',
                           submissions=submissions,
                           page=page,
                           total=total,
                           per_page=per_page,
                           unread_count=unread_count)


@admin_bp.route('/contacts/<submission_id>')
def contact_detail(submission_id):
    submission = ContactSubmission.objects(id=submission_id).first_or_404()

    # Mark as read when viewed
    if not submission.is_read:
        submission.is_read = True
        submission.save()

    return render_template('admin/contacts/detail.html', submission=submission)


@admin_bp.route('/contacts/<submission_id>/toggle-resolved', methods=['POST'])
def contact_toggle_resolved(submission_id):
    submission = ContactSubmission.objects(id=submission_id).first_or_404()
    submission.is_resolved = not submission.is_resolved
    submission.save()

    status = 'resolved' if submission.is_resolved else 'reopened'
    flash(f'Contact submission marked as {status}.', 'success')

    next_url = request.form.get('next') or request.referrer
    if next_url:
        return redirect(next_url)
    return redirect(url_for('admin.contacts'))


@admin_bp.route('/contacts/<submission_id>/delete', methods=['POST'])
def contact_delete(submission_id):
    submission = ContactSubmission.objects(id=submission_id).first_or_404()
    submission.delete()
    flash('Contact submission deleted successfully.', 'success')

    next_url = request.form.get('next') or request.referrer
    if next_url:
        return redirect(next_url)
    return redirect(url_for('admin.contacts'))


# ===== GALLERY =====
@admin_bp.route('/gallery')
def gallery():
    page = int(request.args.get('page', 1))
    per_page = 20

    query = GalleryImage.objects().order_by('-created_at')
    total = query.count()
    images = query.skip((page - 1) * per_page).limit(per_page)

    return render_template('admin/gallery/index.html',
                           images=images,
                           page=page,
                           per_page=per_page,
                           total=total)


@admin_bp.route('/gallery/add', methods=['GET', 'POST'])
def gallery_add():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        tags_str = request.form.get('tags', '').strip()
        is_active = request.form.get('is_active') == 'on'

        # Handle multiple image uploads
        images = request.files.getlist('images')
        uploaded_count = 0

        for image_file in images:
            if image_file and image_file.filename:
                image_url = save_image(image_file, 'gallery')
                if image_url:
                    gallery_image = GalleryImage(
                        title=title if len(images) == 1 else f"{title} - {uploaded_count + 1}" if title else '',
                        description=description,
                        image=image_url,
                        tags=[t.strip() for t in tags_str.split(',') if t.strip()] if tags_str else [],
                        is_active=is_active
                    )
                    gallery_image.save()
                    uploaded_count += 1

        if uploaded_count > 0:
            flash(f'{uploaded_count} image(s) uploaded successfully.', 'success')
            return redirect(url_for('admin.gallery'))
        else:
            flash('No images were uploaded.', 'error')

    return render_template('admin/gallery/add.html')


@admin_bp.route('/gallery/<image_id>/edit', methods=['GET', 'POST'])
def gallery_edit(image_id):
    image = GalleryImage.objects(id=image_id).first_or_404()

    if request.method == 'POST':
        image.title = request.form.get('title', '').strip()
        image.description = request.form.get('description', '').strip()
        tags_str = request.form.get('tags', '').strip()
        image.tags = [t.strip() for t in tags_str.split(',') if t.strip()] if tags_str else []
        image.is_active = request.form.get('is_active') == 'on'

        # Handle new image upload
        new_image = request.files.get('image')
        if new_image and new_image.filename:
            if image.image:
                delete_image(image.image)
            image.image = save_image(new_image, 'gallery')

        image.save()
        flash('Image updated successfully.', 'success')
        return redirect(url_for('admin.gallery'))

    return render_template('admin/gallery/edit.html', image=image)


@admin_bp.route('/gallery/<image_id>/delete', methods=['POST'])
def gallery_delete(image_id):
    image = GalleryImage.objects(id=image_id).first_or_404()

    if image.image:
        delete_image(image.image)

    image.delete()
    flash('Image deleted successfully.', 'success')
    return redirect(url_for('admin.gallery'))


@admin_bp.route('/gallery/<image_id>/toggle', methods=['POST'])
def gallery_toggle(image_id):
    image = GalleryImage.objects(id=image_id).first_or_404()
    image.is_active = not image.is_active
    image.save()

    status = 'activated' if image.is_active else 'deactivated'
    flash(f'Image {status} successfully.', 'success')
    return redirect(url_for('admin.gallery'))


# ===== BANNERS =====
@admin_bp.route('/banners')
def banners():
    all_banners = Banner.objects().order_by('order', '-created_at')
    return render_template('admin/banners/index.html',
                           banners=all_banners,
                           total=all_banners.count())


@admin_bp.route('/banners/add', methods=['GET', 'POST'])
def banner_add():
    categories = Category.objects(is_active=True).order_by('name')
    products = Product.objects(is_active=True).order_by('name')

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip()
        cta_text = request.form.get('cta_text', 'Shop Now').strip()
        cta_type = request.form.get('cta_type', 'category')
        cta_category_id = request.form.get('cta_category')
        cta_product_id = request.form.get('cta_product')
        cta_url = request.form.get('cta_url', '').strip()
        order = int(request.form.get('order', 0))
        is_active = request.form.get('is_active') == 'on'

        # Handle image upload
        image_file = request.files.get('image')
        if not image_file or not image_file.filename:
            flash('Banner image is required.', 'error')
            return render_template('admin/banners/add.html',
                                   categories=categories,
                                   products=products)

        image_url = save_image(image_file, 'banners')
        if not image_url:
            flash('Failed to upload image.', 'error')
            return render_template('admin/banners/add.html',
                                   categories=categories,
                                   products=products)

        banner = Banner(
            title=title,
            subtitle=subtitle,
            image=image_url,
            cta_text=cta_text,
            cta_type=cta_type,
            cta_url=cta_url,
            order=order,
            is_active=is_active
        )

        # Set category or product reference based on CTA type
        if cta_type == 'category' and cta_category_id:
            banner.cta_category = Category.objects(id=cta_category_id).first()
            banner.cta_product = None
        elif cta_type == 'product' and cta_product_id:
            banner.cta_product = Product.objects(id=cta_product_id).first()
            banner.cta_category = None
        else:
            banner.cta_category = None
            banner.cta_product = None

        banner.save()
        flash('Banner created successfully.', 'success')
        return redirect(url_for('admin.banners'))

    return render_template('admin/banners/add.html',
                           categories=categories,
                           products=products)


@admin_bp.route('/banners/<banner_id>/edit', methods=['GET', 'POST'])
def banner_edit(banner_id):
    banner = Banner.objects(id=banner_id).first_or_404()
    categories = Category.objects(is_active=True).order_by('name')
    products = Product.objects(is_active=True).order_by('name')

    if request.method == 'POST':
        banner.title = request.form.get('title', '').strip()
        banner.subtitle = request.form.get('subtitle', '').strip()
        banner.cta_text = request.form.get('cta_text', 'Shop Now').strip()
        banner.cta_type = request.form.get('cta_type', 'category')
        banner.cta_url = request.form.get('cta_url', '').strip()
        banner.order = int(request.form.get('order', 0))
        banner.is_active = request.form.get('is_active') == 'on'

        cta_category_id = request.form.get('cta_category')
        cta_product_id = request.form.get('cta_product')

        # Update category or product reference based on CTA type
        if banner.cta_type == 'category' and cta_category_id:
            banner.cta_category = Category.objects(id=cta_category_id).first()
            banner.cta_product = None
        elif banner.cta_type == 'product' and cta_product_id:
            banner.cta_product = Product.objects(id=cta_product_id).first()
            banner.cta_category = None
        else:
            banner.cta_category = None
            banner.cta_product = None

        # Handle new image upload
        new_image = request.files.get('image')
        if new_image and new_image.filename:
            if banner.image:
                delete_image(banner.image)
            banner.image = save_image(new_image, 'banners')

        banner.save()
        flash('Banner updated successfully.', 'success')
        return redirect(url_for('admin.banners'))

    return render_template('admin/banners/edit.html',
                           banner=banner,
                           categories=categories,
                           products=products)


@admin_bp.route('/banners/<banner_id>/delete', methods=['POST'])
def banner_delete(banner_id):
    banner = Banner.objects(id=banner_id).first_or_404()

    if banner.image:
        delete_image(banner.image)

    banner.delete()
    flash('Banner deleted successfully.', 'success')
    return redirect(url_for('admin.banners'))


@admin_bp.route('/banners/<banner_id>/toggle', methods=['POST'])
def banner_toggle(banner_id):
    banner = Banner.objects(id=banner_id).first_or_404()
    banner.is_active = not banner.is_active
    banner.save()

    status = 'activated' if banner.is_active else 'deactivated'
    flash(f'Banner {status} successfully.', 'success')
    return redirect(url_for('admin.banners'))

