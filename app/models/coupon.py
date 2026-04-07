from datetime import datetime
from app import db


class Coupon(db.Document):
    DISCOUNT_TYPE = (
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount')
    )

    code = db.StringField(required=True, unique=True, max_length=50)
    description = db.StringField(max_length=200)
    discount_type = db.StringField(choices=DISCOUNT_TYPE, default='percentage')
    discount_value = db.DecimalField(required=True, precision=2)
    min_order_amount = db.DecimalField(precision=2, default=0)
    max_discount = db.DecimalField(precision=2)  # Max discount for percentage type
    usage_limit = db.IntField()  # Total usage limit
    used_count = db.IntField(default=0)
    per_user_limit = db.IntField(default=1)
    is_active = db.BooleanField(default=True)
    valid_from = db.DateTimeField(default=datetime.utcnow)
    valid_until = db.DateTimeField()
    created_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'coupons',
        'indexes': ['code', 'is_active']
    }

    def is_valid(self, order_total=0):
        now = datetime.utcnow()

        if not self.is_active:
            return False, "Coupon is not active"

        if self.valid_from and now < self.valid_from:
            return False, "Coupon is not yet valid"

        if self.valid_until and now > self.valid_until:
            return False, "Coupon has expired"

        if self.usage_limit and self.used_count >= self.usage_limit:
            return False, "Coupon usage limit reached"

        if self.min_order_amount and order_total < float(self.min_order_amount):
            return False, f"Minimum order amount is ₹{self.min_order_amount}"

        return True, "Coupon is valid"

    def calculate_discount(self, order_total):
        if self.discount_type == 'percentage':
            discount = order_total * (float(self.discount_value) / 100)
            if self.max_discount:
                discount = min(discount, float(self.max_discount))
            return discount
        else:
            return min(float(self.discount_value), order_total)
