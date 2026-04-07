from flask import Blueprint, render_template, request, abort, redirect, url_for, flash
from flask_login import current_user, login_required
from app.models.product import Product
from app.models.category import Category
from app.models.review import Review

shop_bp = Blueprint('shop', __name__)


@shop_bp.route('/')
def index():
    page = int(request.args.get('page', 1))
    per_page = 12
    sort = request.args.get('sort', 'newest')
    category_slug = request.args.get('category')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    search_query = request.args.get('q', '').strip()

    # Base query
    query = Product.objects(is_active=True)

    # Search filter
    if search_query:
        query = query.search_text(search_query)

    # Category filter
    category = None
    if category_slug:
        category = Category.objects(slug=category_slug, is_active=True).first()
        if category:
            query = query.filter(category=category)

    # Price filter
    if min_price is not None:
        query = query.filter(price__gte=min_price)
    if max_price is not None:
        query = query.filter(price__lte=max_price)

    # Sorting (skip sorting by text score if searching)
    if search_query:
        # When searching, default to text score relevance
        if sort == 'price_low':
            query = query.order_by('price')
        elif sort == 'price_high':
            query = query.order_by('-price')
        elif sort == 'name':
            query = query.order_by('name')
        else:
            query = query.order_by('$text_score')
    else:
        if sort == 'price_low':
            query = query.order_by('price')
        elif sort == 'price_high':
            query = query.order_by('-price')
        elif sort == 'name':
            query = query.order_by('name')
        else:  # newest
            query = query.order_by('-created_at')

    # Pagination
    total = query.count()
    products = query.skip((page - 1) * per_page).limit(per_page)

    categories = Category.objects(is_active=True)

    return render_template('shop/index.html',
                           products=products,
                           categories=categories,
                           current_category=category,
                           page=page,
                           total=total,
                           per_page=per_page,
                           sort=sort,
                           search_query=search_query)


@shop_bp.route('/category/<slug>')
def category(slug):
    category = Category.objects(slug=slug, is_active=True).first_or_404()

    page = int(request.args.get('page', 1))
    per_page = 12
    sort = request.args.get('sort', 'newest')

    query = Product.objects(category=category, is_active=True)

    # Sorting
    if sort == 'price_low':
        query = query.order_by('price')
    elif sort == 'price_high':
        query = query.order_by('-price')
    elif sort == 'name':
        query = query.order_by('name')
    else:
        query = query.order_by('-created_at')

    total = query.count()
    products = query.skip((page - 1) * per_page).limit(per_page)

    categories = Category.objects(is_active=True)

    return render_template('shop/category.html',
                           products=products,
                           category=category,
                           categories=categories,
                           page=page,
                           total=total,
                           per_page=per_page,
                           sort=sort)


@shop_bp.route('/product/<slug>')
def product_detail(slug):
    product = Product.objects(slug=slug, is_active=True).first_or_404()

    # Related products
    related_products = Product.objects(
        category=product.category,
        is_active=True,
        id__ne=product.id
    ).limit(4)

    # Get reviews and rating stats
    reviews = Review.get_product_reviews(product.id)
    rating_stats = Review.get_product_rating_stats(product.id)

    # Check if current user can review
    can_review = False
    review_message = ""
    user_review = None
    if current_user.is_authenticated:
        can_review, review_message = Review.user_can_review(product.id, current_user.id)
        user_review = Review.objects(product=product.id, user=current_user.id).first()

    return render_template('shop/product_detail.html',
                           product=product,
                           related_products=related_products,
                           reviews=reviews,
                           rating_stats=rating_stats,
                           can_review=can_review,
                           review_message=review_message,
                           user_review=user_review)


@shop_bp.route('/product/<slug>/review', methods=['POST'])
@login_required
def submit_review(slug):
    product = Product.objects(slug=slug, is_active=True).first_or_404()

    # Check if user can review
    can_review, message = Review.user_can_review(product.id, current_user.id)
    if not can_review:
        flash(message, 'error')
        return redirect(url_for('shop.product_detail', slug=slug))

    # Get form data
    rating = request.form.get('rating', type=int)
    title = request.form.get('title', '').strip()
    comment = request.form.get('comment', '').strip()

    # Validate
    if not rating or rating < 1 or rating > 5:
        flash('Please select a valid rating (1-5 stars)', 'error')
        return redirect(url_for('shop.product_detail', slug=slug))

    if not comment:
        flash('Please write a review comment', 'error')
        return redirect(url_for('shop.product_detail', slug=slug))

    # Create review
    review = Review(
        product=product,
        user=current_user._get_current_object(),
        rating=rating,
        title=title,
        comment=comment,
        is_verified_purchase=True
    )
    review.save()

    flash('Thank you for your review!', 'success')
    return redirect(url_for('shop.product_detail', slug=slug))
