import os
import uuid
from werkzeug.utils import secure_filename
from flask import current_app


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif', 'webp'})


def save_image(file, subfolder=''):
    """Save uploaded image and return the path"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add unique prefix to avoid filename conflicts
        unique_filename = f"{uuid.uuid4().hex[:8]}_{filename}"

        upload_folder = current_app.config.get('UPLOAD_FOLDER')
        if subfolder:
            upload_folder = os.path.join(upload_folder, subfolder)
            os.makedirs(upload_folder, exist_ok=True)

        filepath = os.path.join(upload_folder, unique_filename)
        file.save(filepath)

        # Return relative URL path
        if subfolder:
            return f"/static/images/uploads/{subfolder}/{unique_filename}"
        return f"/static/images/uploads/{unique_filename}"

    return None


def delete_image(image_path):
    """Delete image file from storage"""
    if image_path and image_path.startswith('/static/'):
        full_path = os.path.join(
            current_app.root_path,
            image_path.lstrip('/')
        )
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
    return False


def generate_slug(text):
    """Generate URL-friendly slug from text"""
    import re
    slug = text.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s_]+', '-', slug)
    slug = re.sub(r'-+', '-', slug)
    return slug.strip('-')
