import razorpay
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from app.models.cart import Cart
from app.models.order import Order, OrderItem, OrderCustomFieldValue
from app.models.coupon import Coupon
from app.models.settings import SiteSettings
from app.models.user import Address

payment_bp = Blueprint('payment', __name__)


def get_razorpay_client():
    return razorpay.Client(
        auth=(
            current_app.config['RAZORPAY_KEY_ID'],
            current_app.config['RAZORPAY_KEY_SECRET']
        )
    )


@payment_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart = Cart.objects(user=current_user.id).first()
    if not cart or not cart.items:
        flash('Your cart is empty.', 'error')
        return redirect(url_for('cart.view_cart'))

    settings = SiteSettings.get_settings()

    if request.method == 'POST':
        # Get or create shipping address
        address_index = request.form.get('address_index')

        if address_index and address_index.isdigit():
            shipping_address = current_user.addresses[int(address_index)]
        else:
            # New address
            shipping_address = Address(
                full_name=request.form.get('full_name'),
                phone=request.form.get('phone'),
                address_line1=request.form.get('address_line1'),
                address_line2=request.form.get('address_line2'),
                city=request.form.get('city'),
                state=request.form.get('state'),
                pincode=request.form.get('pincode')
            )
            # Optionally save address to user
            if request.form.get('save_address'):
                current_user.addresses.append(shipping_address)
                current_user.save()

        # Calculate totals
        subtotal = cart.total
        shipping_cost = 0
        if settings.free_shipping_threshold and subtotal < float(settings.free_shipping_threshold):
            shipping_cost = float(settings.shipping_cost or 0)

        # Apply coupon
        coupon_code = request.form.get('coupon_code', '').upper().strip()
        discount = 0
        if coupon_code:
            coupon = Coupon.objects(code=coupon_code).first()
            if coupon:
                is_valid, _ = coupon.is_valid(subtotal)
                if is_valid:
                    discount = coupon.calculate_discount(subtotal)
                    coupon.used_count += 1
                    coupon.save()

        total = subtotal + shipping_cost - discount

        # Create order
        order = Order(
            user=current_user.id,
            shipping_address=shipping_address,
            billing_address=shipping_address,
            subtotal=subtotal,
            shipping_cost=shipping_cost,
            discount=discount,
            coupon_code=coupon_code if discount > 0 else None,
            total=total,
            payment_method='razorpay'
        )

        # Add items
        for cart_item in cart.items:
            if cart_item.product:
                order_item = OrderItem(
                    product=cart_item.product,
                    product_name=cart_item.product.name,
                    product_image=cart_item.product.primary_image,
                    price=cart_item.product.price,
                    quantity=cart_item.quantity,
                    size=cart_item.size,
                    color=cart_item.color
                )
                # Copy custom field values
                if cart_item.custom_field_values:
                    for cfv in cart_item.custom_field_values:
                        order_item.custom_field_values.append(OrderCustomFieldValue(
                            field_name=cfv.field_name,
                            field_type=cfv.field_type,
                            value=cfv.value
                        ))
                order.items.append(order_item)

        order.save()

        # Create Razorpay order
        try:
            client = get_razorpay_client()
            razorpay_order = client.order.create({
                'amount': int(total * 100),  # Amount in paise
                'currency': 'INR',
                'receipt': order.order_number,
                'payment_capture': 1
            })
            order.razorpay_order_id = razorpay_order['id']
            order.save()

            return render_template('shop/payment.html',
                                   order=order,
                                   razorpay_order=razorpay_order,
                                   razorpay_key=current_app.config['RAZORPAY_KEY_ID'])
        except Exception as e:
            flash(f'Payment initialization failed: {str(e)}', 'error')
            order.delete()
            return redirect(url_for('cart.view_cart'))

    return render_template('shop/checkout.html',
                           cart=cart,
                           settings=settings)


@payment_bp.route('/verify', methods=['POST'])
@login_required
def verify_payment():
    data = request.get_json()

    razorpay_order_id = data.get('razorpay_order_id')
    razorpay_payment_id = data.get('razorpay_payment_id')
    razorpay_signature = data.get('razorpay_signature')

    order = Order.objects(razorpay_order_id=razorpay_order_id).first()
    if not order:
        return jsonify({'success': False, 'message': 'Order not found'})

    # Verify signature
    try:
        client = get_razorpay_client()
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })

        # Fetch payment details from Razorpay and verify amount
        payment = client.payment.fetch(razorpay_payment_id)
        expected_amount = int(order.total * 100)  # Amount in paise

        if payment['amount'] != expected_amount:
            order.payment_status = 'failed'
            order.notes = f"Amount mismatch: expected {expected_amount}, got {payment['amount']}"
            order.save()
            return jsonify({'success': False, 'message': 'Payment amount mismatch'})

        if payment['status'] != 'captured':
            order.payment_status = 'failed'
            order.notes = f"Payment not captured: status is {payment['status']}"
            order.save()
            return jsonify({'success': False, 'message': 'Payment not captured'})

        # Payment successful
        order.razorpay_payment_id = razorpay_payment_id
        order.razorpay_signature = razorpay_signature
        order.payment_status = 'paid'
        order.status = 'confirmed'
        order.save()

        # Update product stock
        for item in order.items:
            if item.product:
                item.product.stock = max(0, item.product.stock - item.quantity)
                item.product.save()

        # Clear cart
        cart = Cart.objects(user=current_user.id).first()
        if cart:
            cart.clear()

        # Send order confirmation email
        try:
            from app.utils.email import send_order_confirmation_email
            send_order_confirmation_email(order)
        except Exception:
            pass  # Don't fail payment verification if email fails

        return jsonify({
            'success': True,
            'redirect_url': url_for('payment.order_success', order_number=order.order_number)
        })

    except razorpay.errors.SignatureVerificationError:
        order.payment_status = 'failed'
        order.save()
        return jsonify({'success': False, 'message': 'Payment verification failed'})


@payment_bp.route('/success/<order_number>')
@login_required
def order_success(order_number):
    order = Order.objects(order_number=order_number, user=current_user.id).first_or_404()
    return render_template('shop/order_success.html', order=order)


@payment_bp.route('/failed/<order_number>')
@login_required
def order_failed(order_number):
    order = Order.objects(order_number=order_number, user=current_user.id).first_or_404()
    return render_template('shop/order_failed.html', order=order)
