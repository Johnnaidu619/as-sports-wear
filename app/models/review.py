from datetime import datetime
from app import db


class Review(db.Document):
    """Product review model - only purchased customers can leave reviews"""
    product = db.ReferenceField('Product', required=True)
    user = db.ReferenceField('User', required=True)
    rating = db.IntField(required=True, min_value=1, max_value=5)
    title = db.StringField(max_length=200)
    comment = db.StringField(max_length=2000)
    is_verified_purchase = db.BooleanField(default=True)
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'reviews',
        'indexes': [
            'product',
            'user',
            '-created_at',
            {'fields': ['product', 'user'], 'unique': True}  # One review per product per user
        ],
        'ordering': ['-created_at']
    }

    def __str__(self):
        return f"Review by {self.user.email} for {self.product.name}"

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    @classmethod
    def get_product_reviews(cls, product_id):
        """Get all reviews for a product"""
        return cls.objects(product=product_id).order_by('-created_at')

    @classmethod
    def get_product_rating_stats(cls, product_id):
        """Get rating statistics for a product"""
        reviews = cls.objects(product=product_id)
        total = reviews.count()
        if total == 0:
            return {'average': 0, 'total': 0, 'breakdown': {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}}

        breakdown = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
        total_rating = 0
        for review in reviews:
            breakdown[review.rating] = breakdown.get(review.rating, 0) + 1
            total_rating += review.rating

        return {
            'average': round(total_rating / total, 1),
            'total': total,
            'breakdown': breakdown
        }

    @classmethod
    def user_has_reviewed(cls, product_id, user_id):
        """Check if user has already reviewed a product"""
        return cls.objects(product=product_id, user=user_id).first() is not None

    @classmethod
    def user_can_review(cls, product_id, user_id):
        """Check if user can review a product (has purchased and not yet reviewed)"""
        from app.models.order import Order

        # Check if already reviewed
        if cls.user_has_reviewed(product_id, user_id):
            return False, "You have already reviewed this product"

        # Check if user has purchased this product (delivered orders only)
        has_purchased = Order.objects(
            user=user_id,
            status='delivered',
            items__product=product_id
        ).first() is not None

        if not has_purchased:
            return False, "Only customers who have purchased this product can leave a review"

        return True, "You can review this product"
