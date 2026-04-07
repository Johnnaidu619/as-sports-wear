from flask import Blueprint, render_template, request, flash, redirect, url_for, Response, make_response
from app.models.product import Product
from app.models.category import Category
from app.models.blog import BlogPost
from app.models.contact import ContactSubmission
from app.models.banner import Banner
from datetime import datetime

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    featured_products = Product.objects(is_active=True, is_featured=True).limit(8)
    new_arrivals = Product.objects(is_active=True).order_by('-created_at').limit(4)
    categories = Category.objects(is_active=True).limit(6)
    recent_posts = BlogPost.objects(is_published=True).order_by('-published_at').limit(3)
    banners = Banner.get_active_banners()

    return render_template('index.html',
                           featured_products=featured_products,
                           new_arrivals=new_arrivals,
                           categories=categories,
                           recent_posts=recent_posts,
                           banners=banners)


@main_bp.route('/about')
def about():
    return render_template('about.html')


@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        subject = request.form.get('subject', 'general')
        message = request.form.get('message', '').strip()

        # Validation
        if not name or not email or not message:
            flash('Please fill in all required fields.', 'error')
            return render_template('contact.html')

        # Save to database
        try:
            submission = ContactSubmission(
                name=name,
                email=email,
                phone=phone if phone else None,
                subject=subject if subject else 'general',
                message=message
            )
            submission.save()

            # Send notification email to admin
            try:
                from app.utils.email import send_contact_notification_email
                send_contact_notification_email(submission)
            except Exception:
                pass  # Don't fail if email fails

            flash('Thank you for your message! We will get back to you soon.', 'success')
            return redirect(url_for('main.contact'))
        except Exception as e:
            flash('Something went wrong. Please try again.', 'error')
            return render_template('contact.html')

    return render_template('contact.html')


@main_bp.route('/search')
def search():
    query = request.args.get('q', '')
    page = int(request.args.get('page', 1))
    per_page = 12

    if query:
        products = Product.objects(
            is_active=True
        ).search_text(query).order_by('$text_score')
    else:
        products = Product.objects.none()

    # Pagination
    total = products.count()
    products = products.skip((page - 1) * per_page).limit(per_page)

    return render_template('search.html',
                           products=products,
                           query=query,
                           page=page,
                           total=total,
                           per_page=per_page)


# Policy Pages
@main_bp.route('/privacy-policy')
def privacy_policy():
    return render_template('policies/privacy.html')


@main_bp.route('/terms-of-service')
def terms_of_service():
    return render_template('policies/terms.html')


@main_bp.route('/disclaimer')
def disclaimer():
    return render_template('policies/disclaimer.html')


@main_bp.route('/shipping-policy')
def shipping_policy():
    return render_template('policies/shipping.html')


@main_bp.route('/return-policy')
def return_policy():
    return render_template('policies/returns.html')


@main_bp.route('/robots.txt')
def robots():
    content = """User-agent: *
Allow: /
Disallow: /admin/
Disallow: /auth/
Disallow: /cart/
Disallow: /payment/

Sitemap: {sitemap_url}
""".format(sitemap_url=url_for('main.sitemap', _external=True))

    response = make_response(content)
    response.headers['Content-Type'] = 'text/plain'
    return response


@main_bp.route('/sitemap.xml')
def sitemap():
    pages = []

    # Static pages
    static_urls = [
        ('main.index', 1.0, 'daily'),
        ('main.about', 0.8, 'monthly'),
        ('main.contact', 0.8, 'monthly'),
        ('shop.index', 0.9, 'daily'),
        ('blog.index', 0.8, 'daily'),
        ('main.privacy_policy', 0.3, 'yearly'),
        ('main.terms_of_service', 0.3, 'yearly'),
        ('main.shipping_policy', 0.5, 'monthly'),
        ('main.return_policy', 0.5, 'monthly'),
    ]

    for endpoint, priority, changefreq in static_urls:
        pages.append({
            'loc': url_for(endpoint, _external=True),
            'lastmod': datetime.now().strftime('%Y-%m-%d'),
            'changefreq': changefreq,
            'priority': priority
        })

    # Categories
    categories = Category.objects(is_active=True)
    for category in categories:
        pages.append({
            'loc': url_for('shop.category', slug=category.slug, _external=True),
            'lastmod': datetime.now().strftime('%Y-%m-%d'),
            'changefreq': 'weekly',
            'priority': 0.8
        })

    # Products
    products = Product.objects(is_active=True)
    for product in products:
        pages.append({
            'loc': url_for('shop.product_detail', slug=product.slug, _external=True),
            'lastmod': product.updated_at.strftime('%Y-%m-%d') if product.updated_at else datetime.now().strftime('%Y-%m-%d'),
            'changefreq': 'weekly',
            'priority': 0.7
        })

    # Blog posts
    posts = BlogPost.objects(is_published=True)
    for post in posts:
        pages.append({
            'loc': url_for('blog.post_detail', slug=post.slug, _external=True),
            'lastmod': post.updated_at.strftime('%Y-%m-%d') if post.updated_at else post.published_at.strftime('%Y-%m-%d'),
            'changefreq': 'monthly',
            'priority': 0.6
        })

    # Generate XML
    xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')

    for page in pages:
        xml.append('  <url>')
        xml.append(f'    <loc>{page["loc"]}</loc>')
        xml.append(f'    <lastmod>{page["lastmod"]}</lastmod>')
        xml.append(f'    <changefreq>{page["changefreq"]}</changefreq>')
        xml.append(f'    <priority>{page["priority"]}</priority>')
        xml.append('  </url>')

    xml.append('</urlset>')

    response = make_response('\n'.join(xml))
    response.headers['Content-Type'] = 'application/xml'
    return response
