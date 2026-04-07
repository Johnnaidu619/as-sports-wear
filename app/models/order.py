from datetime import datetime
from app import db
from app.models.user import User, Address
from app.models.product import Product


class OrderCustomFieldValue(db.EmbeddedDocument):
    """Stores customer-entered values for custom fields in order"""
    field_name = db.StringField(required=True, max_length=100)
    field_type = db.StringField(required=True, choices=['text', 'textarea', 'image'])
    value = db.StringField()  # Text value or image URL


class OrderItem(db.EmbeddedDocument):
    product = db.ReferenceField(Product)
    product_name = db.StringField(required=True)
    product_image = db.StringField()
    price = db.DecimalField(required=True, precision=2)
    quantity = db.IntField(default=1)
    size = db.StringField(max_length=20)
    color = db.StringField(max_length=50)
    custom_field_values = db.EmbeddedDocumentListField(OrderCustomFieldValue)

    @property
    def subtotal(self):
        return float(self.price) * self.quantity


class Order(db.Document):
    ORDER_STATUS = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded')
    )

    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded')
    )

    order_number = db.StringField(required=True, unique=True)
    user = db.ReferenceField(User)
    items = db.EmbeddedDocumentListField(OrderItem)
    shipping_address = db.EmbeddedDocumentField(Address)
    billing_address = db.EmbeddedDocumentField(Address)
    subtotal = db.DecimalField(precision=2)
    shipping_cost = db.DecimalField(precision=2, default=0)
    discount = db.DecimalField(precision=2, default=0)
    coupon_code = db.StringField(max_length=50)
    total = db.DecimalField(required=True, precision=2)
    status = db.StringField(choices=ORDER_STATUS, default='pending')
    payment_status = db.StringField(choices=PAYMENT_STATUS, default='pending')
    payment_method = db.StringField(max_length=50)
    razorpay_order_id = db.StringField()
    razorpay_payment_id = db.StringField()
    razorpay_signature = db.StringField()
    notes = db.StringField()
    tracking_number = db.StringField()
    created_at = db.DateTimeField(default=datetime.utcnow)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'orders',
        'strict': False,
        'indexes': ['order_number', 'user', 'status', 'payment_status', 'created_at'],
        'ordering': ['-created_at']
    }

    @classmethod
    def generate_order_number(cls):
        import random
        import string
        prefix = datetime.utcnow().strftime('%Y%m%d')
        suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"AS{prefix}{suffix}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
