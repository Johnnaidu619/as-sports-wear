from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.cart import Cart, CustomFieldValue
from app.models.product import Product
from app.models.coupon import Coupon
from app.models.settings import SiteSettings
from app.utils.helpers import save_image

cart_bp = Blueprint('cart', __name__)


@cart_bp.route('/')
@login_required
def view_cart():
    cart = Cart.objects(user=current_user.id).first()
    if not cart:
        cart = Cart(user=current_user.id)
        cart.save()

    return render_template('shop/cart.html', cart=cart)


@cart_bp.route('/add', methods=['POST'])
@login_required
def add_to_cart():
    # Check if orders are paused
    settings = SiteSettings.get_settings()
    if settings.orders_paused:
        flash(settings.orders_paused_message or 'Orders are temporarily paused.', 'error')
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': settings.orders_paused_message})
        return redirect(request.referrer or url_for('shop.index'))

    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 1))
    size = request.form.get('size')
    color = request.form.get('color')

    product = Product.objects(id=product_id, is_active=True).first()
    if not product:
        flash('Product not found.', 'error')
        return redirect(request.referrer or url_for('shop.index'))

    if product.stock < quantity:
        flash('Not enough stock available.', 'error')
        return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))

    # Check if product has required custom fields but no custom field data was submitted
    # This happens when user tries to add from listing page
    if product.custom_fields:
        has_required_fields = any(field.is_required for field in product.custom_fields)
        # Check if custom field data was submitted (check both old and new format)
        custom_field_submitted = (
            request.form.get('custom_field_name_0') is not None or  # Old format
            request.form.get('custom_field_name_0_0') is not None   # New format
        )

        if has_required_fields and not custom_field_submitted:
            # Redirect to product detail page with error
            flash('This product requires customization. Please fill in the required fields below.', 'error')
            return redirect(url_for('shop.product_detail', slug=product.slug))

    # Process custom fields - now supports multiple sets per quantity
    custom_field_values = []
    if product.custom_fields:
        # Check if new format (custom_fields_qty) or old format
        custom_fields_qty = request.form.get('custom_fields_qty')

        if custom_fields_qty:
            # New format: custom_field_{qty_index}_{field_index}
            qty_count = int(custom_fields_qty)

            # For multiple quantity: require at least first item's fields
            # For single quantity: require all required fields
            for q in range(qty_count):
                for i, field in enumerate(product.custom_fields):
                    field_name = request.form.get(f'custom_field_name_{q}_{i}', field.name)
                    field_type = request.form.get(f'custom_field_type_{q}_{i}', field.field_type)

                    # Add item number prefix for display when quantity > 1
                    display_name = f"Item {q + 1} - {field_name}" if qty_count > 1 else field_name

                    # Required fields are mandatory for first item (q=0) always
                    # For subsequent items, fields are optional
                    is_field_required = field.is_required and q == 0

                    if field_type == 'image':
                        # Handle image upload
                        uploaded_file = request.files.get(f'custom_field_{q}_{i}')
                        if uploaded_file and uploaded_file.filename:
                            image_url = save_image(uploaded_file, 'custom_fields')
                            if image_url:
                                custom_field_values.append(CustomFieldValue(
                                    field_name=display_name,
                                    field_type=field_type,
                                    value=image_url
                                ))
                        elif is_field_required:
                            flash(f'{field.name} is required.', 'error')
                            return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))
                    else:
                        # Handle text fields
                        value = request.form.get(f'custom_field_{q}_{i}', '').strip()
                        if value:
                            custom_field_values.append(CustomFieldValue(
                                field_name=display_name,
                                field_type=field_type,
                                value=value
                            ))
                        elif is_field_required:
                            flash(f'{field.name} is required.', 'error')
                            return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))

            # Final check: if product has custom fields, ensure at least one value was collected for first item
            if not custom_field_values:
                flash('Please fill in the customization fields.', 'error')
                return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))
        else:
            # Old format fallback: custom_field_{field_index}
            for i, field in enumerate(product.custom_fields):
                field_name = request.form.get(f'custom_field_name_{i}', field.name)
                field_type = request.form.get(f'custom_field_type_{i}', field.field_type)

                if field_type == 'image':
                    # Handle image upload
                    uploaded_file = request.files.get(f'custom_field_{i}')
                    if uploaded_file and uploaded_file.filename:
                        image_url = save_image(uploaded_file, 'custom_fields')
                        if image_url:
                            custom_field_values.append(CustomFieldValue(
                                field_name=field_name,
                                field_type=field_type,
                                value=image_url
                            ))
                    elif field.is_required:
                        flash(f'{field.name} is required.', 'error')
                        return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))
                else:
                    # Handle text fields
                    value = request.form.get(f'custom_field_{i}', '').strip()
                    if value:
                        custom_field_values.append(CustomFieldValue(
                            field_name=field_name,
                            field_type=field_type,
                            value=value
                        ))
                    elif field.is_required:
                        flash(f'{field.name} is required.', 'error')
                        return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))

            # Final check for old format: if product has custom fields, ensure at least one value was collected
            if not custom_field_values:
                flash('Please fill in the customization fields.', 'error')
                return redirect(request.referrer or url_for('shop.product_detail', slug=product.slug))

    cart = Cart.objects(user=current_user.id).first()
    if not cart:
        cart = Cart(user=current_user.id, items=[])
        cart.save()

    cart.add_item(product, quantity, size, color, custom_field_values if custom_field_values else None)
    flash(f'{product.name} added to cart.', 'success')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True, 'cart_count': cart.item_count})

    return redirect(request.referrer or url_for('cart.view_cart'))


@cart_bp.route('/update', methods=['POST'])
@login_required
def update_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 1))
    size = request.form.get('size')
    color = request.form.get('color')
    item_index = request.form.get('item_index')

    cart = Cart.objects(user=current_user.id).first()
    if cart:
        # Use index-based update if provided (for items with custom fields)
        if item_index is not None:
            cart.update_item_quantity(int(item_index), quantity)
        else:
            cart.update_item(product_id, quantity, size, color)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True,
            'cart_total': cart.total if cart else 0,
            'cart_count': cart.item_count if cart else 0
        })

    return redirect(url_for('cart.view_cart'))


@cart_bp.route('/remove', methods=['POST'])
@login_required
def remove_from_cart():
    product_id = request.form.get('product_id')
    size = request.form.get('size')
    color = request.form.get('color')
    item_index = request.form.get('item_index')

    cart = Cart.objects(user=current_user.id).first()
    if cart:
        # Use index-based removal if provided (for items with custom fields)
        if item_index is not None:
            cart.remove_item_by_index(int(item_index))
        else:
            cart.remove_item(product_id, size, color)
        flash('Item removed from cart.', 'success')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True,
            'cart_total': cart.total if cart else 0,
            'cart_count': cart.item_count if cart else 0
        })

    return redirect(url_for('cart.view_cart'))


@cart_bp.route('/clear', methods=['POST'])
@login_required
def clear_cart():
    cart = Cart.objects(user=current_user.id).first()
    if cart:
        cart.clear()
        flash('Cart cleared.', 'success')

    return redirect(url_for('cart.view_cart'))


@cart_bp.route('/apply-coupon', methods=['POST'])
@login_required
def apply_coupon():
    code = request.form.get('coupon_code', '').upper().strip()
    cart = Cart.objects(user=current_user.id).first()

    if not cart or not cart.items:
        return jsonify({'success': False, 'message': 'Cart is empty'})

    coupon = Coupon.objects(code=code).first()
    if not coupon:
        return jsonify({'success': False, 'message': 'Invalid coupon code'})

    is_valid, message = coupon.is_valid(cart.total)
    if not is_valid:
        return jsonify({'success': False, 'message': message})

    discount = coupon.calculate_discount(cart.total)
    return jsonify({
        'success': True,
        'message': 'Coupon applied successfully',
        'discount': discount,
        'coupon_code': code
    })
