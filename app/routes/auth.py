from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models.user import User, Address

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').lower().strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)

        user = User.objects(email=email).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated.', 'error')
                return render_template('auth/login.html')

            login_user(user, remember=bool(remember))
            next_page = request.args.get('next')
            flash('Login successful!', 'success')

            if user.is_admin:
                return redirect(next_page or url_for('admin.dashboard'))
            return redirect(next_page or url_for('main.index'))
        else:
            flash('Invalid email or password.', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').lower().strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()

        # Validation
        if User.objects(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('auth/register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('auth/register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/register.html')

        # Create user
        user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone=phone
        )
        user.set_password(password)
        user.save()

        # Send welcome email
        try:
            from app.utils.email import send_welcome_email
            send_welcome_email(user)
        except Exception:
            pass  # Don't fail registration if email fails

        login_user(user)
        flash('Registration successful! Welcome to AS Sportswear.', 'success')
        return redirect(url_for('main.index'))

    return render_template('auth/register.html')


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').lower().strip()
        user = User.objects(email=email).first()

        if user:
            # Generate reset token
            token = user.generate_reset_token()
            reset_url = url_for('auth.reset_password', token=token, _external=True)

            # Send reset email
            try:
                from app.utils.email import send_password_reset_email
                send_password_reset_email(user, reset_url)
            except Exception:
                pass  # Don't expose email sending errors

        # Always show success message to prevent email enumeration
        flash('If an account exists with that email, you will receive a password reset link shortly.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/forgot_password.html')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    # Find user with this token
    user = User.objects(reset_token=token).first()

    if not user or not user.verify_reset_token(token):
        flash('Invalid or expired reset link. Please request a new one.', 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('auth/reset_password.html', token=token)

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/reset_password.html', token=token)

        # Update password
        user.set_password(password)
        user.clear_reset_token()
        flash('Your password has been reset successfully. You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', token=token)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.first_name = request.form.get('first_name', '').strip()
        current_user.last_name = request.form.get('last_name', '').strip()
        current_user.phone = request.form.get('phone', '').strip()
        current_user.save()
        flash('Profile updated successfully.', 'success')

    return render_template('auth/profile.html')


@auth_bp.route('/addresses', methods=['GET', 'POST'])
@login_required
def addresses():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add':
            address = Address(
                full_name=request.form.get('full_name', '').strip(),
                phone=request.form.get('phone', '').strip(),
                address_line1=request.form.get('address_line1', '').strip(),
                address_line2=request.form.get('address_line2', '').strip(),
                city=request.form.get('city', '').strip(),
                state=request.form.get('state', '').strip(),
                pincode=request.form.get('pincode', '').strip(),
                is_default=len(current_user.addresses) == 0
            )
            current_user.addresses.append(address)
            current_user.save()
            flash('Address added successfully.', 'success')

        elif action == 'delete':
            index = int(request.form.get('index', -1))
            if 0 <= index < len(current_user.addresses):
                current_user.addresses.pop(index)
                current_user.save()
                flash('Address deleted.', 'success')

        elif action == 'set_default':
            index = int(request.form.get('index', -1))
            if 0 <= index < len(current_user.addresses):
                for i, addr in enumerate(current_user.addresses):
                    addr.is_default = (i == index)
                current_user.save()
                flash('Default address updated.', 'success')

    return render_template('auth/addresses.html')


@auth_bp.route('/orders')
@login_required
def orders():
    from app.models.order import Order
    orders = Order.objects(user=current_user.id).order_by('-created_at')
    return render_template('auth/orders.html', orders=orders)


@auth_bp.route('/orders/<order_number>')
@login_required
def order_detail(order_number):
    from app.models.order import Order
    order = Order.objects(order_number=order_number, user=current_user.id).first_or_404()
    return render_template('auth/order_detail.html', order=order)
