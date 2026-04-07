from flask import Blueprint, render_template
from app.models.blog import BlogPost

blog_bp = Blueprint('blog', __name__)


@blog_bp.route('/')
def index():
    from flask import request
    page = int(request.args.get('page', 1))
    per_page = 9
    tag = request.args.get('tag')

    query = BlogPost.objects(is_published=True).order_by('-published_at')

    if tag:
        query = query.filter(tags=tag)

    total = query.count()
    posts = query.skip((page - 1) * per_page).limit(per_page)

    # Get all tags for sidebar
    all_posts = BlogPost.objects(is_published=True)
    all_tags = set()
    for post in all_posts:
        all_tags.update(post.tags)

    return render_template('blog/index.html',
                           posts=posts,
                           all_tags=sorted(all_tags),
                           current_tag=tag,
                           page=page,
                           total=total,
                           per_page=per_page)


@blog_bp.route('/<slug>')
def post_detail(slug):
    post = BlogPost.objects(slug=slug, is_published=True).first_or_404()

    # Increment views
    post.views += 1
    post.save()

    # Related posts
    related_posts = BlogPost.objects(
        is_published=True,
        id__ne=post.id,
        tags__in=post.tags
    ).limit(3)

    return render_template('blog/post_detail.html',
                           post=post,
                           related_posts=related_posts)
