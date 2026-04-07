from flask import Blueprint, render_template, request
from app.models.gallery import GalleryImage

gallery_bp = Blueprint('gallery', __name__)


@gallery_bp.route('/')
def index():
    page = int(request.args.get('page', 1))
    per_page = 12
    search = request.args.get('q', '').strip()
    tag = request.args.get('tag', '').strip()

    query = GalleryImage.objects(is_active=True)

    if search:
        query = query.search_text(search)

    if tag:
        query = query.filter(tags=tag)

    if not search:
        query = query.order_by('-created_at')

    total = query.count()
    images = query.skip((page - 1) * per_page).limit(per_page)

    # Get all unique tags for filter
    all_tags = GalleryImage.objects(is_active=True).distinct('tags')

    return render_template('gallery/index.html',
                           images=images,
                           page=page,
                           per_page=per_page,
                           total=total,
                           search=search,
                           current_tag=tag,
                           all_tags=all_tags)
