from datetime import datetime
from app import db
from app.models.user import User
from app.models.product import Product


class CustomFieldValue(db.EmbeddedDocument):
    """Stores customer-entered values for custom fields"""
    field_name = db.StringField(required=True, max_length=100)
    field_type = db.StringField(required=True, choices=['text', 'textarea', 'image'])
    value = db.StringField()  # Text value or image URL


class CartItem(db.EmbeddedDocument):
    product = db.ReferenceField(Product, required=True)
    quantity = db.IntField(default=1, min_value=1)
    size = db.StringField(max_length=20)
    color = db.StringField(max_length=50)
    custom_field_values = db.EmbeddedDocumentListField(CustomFieldValue)
    added_at = db.DateTimeField(default=datetime.utcnow)

    @property
    def subtotal(self):
        if self.product:
            return float(self.product.price) * self.quantity
        return 0


class Cart(db.Document):
    user = db.ReferenceField(User, required=True, unique=True)
    items = db.EmbeddedDocumentListField(CartItem)
    updated_at = db.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'carts',
        'strict': False,
        'indexes': ['user']
    }

    @property
    def total(self):
        return sum(item.subtotal for item in self.items if item.product)

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items)

    def add_item(self, product, quantity=1, size=None, color=None, custom_field_values=None):
        # For products with custom fields, always add as new item (don't merge)
        if custom_field_values:
            cart_item = CartItem(
                product=product,
                quantity=quantity,
                size=size,
                color=color,
                custom_field_values=custom_field_values
            )
            self.items.append(cart_item)
            self.updated_at = datetime.utcnow()
            self.save()
            return

        # Check if item already exists (only for items without custom fields)
        for item in self.items:
            if (item.product and item.product.id == product.id and
                    item.size == size and item.color == color and
                    not item.custom_field_values):
                item.quantity += quantity
                self.updated_at = datetime.utcnow()
                self.save()
                return

        # Add new item
        cart_item = CartItem(product=product, quantity=quantity, size=size, color=color)
        self.items.append(cart_item)
        self.updated_at = datetime.utcnow()
        self.save()

    def update_item_quantity(self, item_index, quantity):
        """Update item quantity by index"""
        if 0 <= item_index < len(self.items):
            if quantity <= 0:
                self.items.pop(item_index)
            else:
                self.items[item_index].quantity = quantity
            self.updated_at = datetime.utcnow()
            self.save()
            return True
        return False

    def remove_item_by_index(self, item_index):
        """Remove item by index"""
        if 0 <= item_index < len(self.items):
            self.items.pop(item_index)
            self.updated_at = datetime.utcnow()
            self.save()
            return True
        return False

    def update_item(self, product_id, quantity, size=None, color=None):
        for item in self.items:
            if (item.product and str(item.product.id) == str(product_id) and
                    item.size == size and item.color == color):
                if quantity <= 0:
                    self.items.remove(item)
                else:
                    item.quantity = quantity
                self.updated_at = datetime.utcnow()
                self.save()
                return True
        return False

    def remove_item(self, product_id, size=None, color=None):
        for item in self.items:
            if (item.product and str(item.product.id) == str(product_id) and
                    item.size == size and item.color == color):
                self.items.remove(item)
                self.updated_at = datetime.utcnow()
                self.save()
                return True
        return False

    def clear(self):
        self.items = []
        self.updated_at = datetime.utcnow()
        self.save()
