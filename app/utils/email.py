from flask import render_template, current_app, url_for
from flask_mail import Message
from app import mail
from threading import Thread


def send_async_email(app, msg):
    """Send email asynchronously."""
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            current_app.logger.error(f"Failed to send email: {str(e)}")


def send_email(subject, recipients, html_body, text_body=None):
    """Send an email."""
    try:
        msg = Message(
            subject=subject,
            recipients=recipients if isinstance(recipients, list) else [recipients],
            html=html_body,
            body=text_body or html_body
        )

        # Send asynchronously to not block the request
        app = current_app._get_current_object()
        Thread(target=send_async_email, args=(app, msg)).start()
        return True
    except Exception as e:
        current_app.logger.error(f"Failed to send email: {str(e)}")
        return False


def send_password_reset_email(user, reset_url):
    """Send password reset email."""
    subject = f"Reset Your Password - {current_app.config.get('MAIL_DEFAULT_SENDER', 'AS Sportswear')}"

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f4;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 28px;">AS Sportswear</h1>
            </div>
            <div style="background: white; padding: 40px 30px; border-radius: 0 0 10px 10px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                <h2 style="color: #333; margin-top: 0;">Password Reset Request</h2>
                <p style="color: #666; line-height: 1.6;">Hi {user.first_name or 'there'},</p>
                <p style="color: #666; line-height: 1.6;">We received a request to reset your password. Click the button below to create a new password:</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_url}" style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); color: white; padding: 15px 40px; text-decoration: none; border-radius: 8px; font-weight: bold; display: inline-block;">Reset Password</a>
                </div>
                <p style="color: #666; line-height: 1.6;">This link will expire in 1 hour for security reasons.</p>
                <p style="color: #666; line-height: 1.6;">If you didn't request a password reset, please ignore this email or contact us if you have concerns.</p>
                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #999; font-size: 12px; text-align: center;">This is an automated message from AS Sportswear. Please do not reply to this email.</p>
            </div>
        </div>
    </body>
    </html>
    """

    send_email(subject, user.email, html_body)


def send_welcome_email(user):
    """Send welcome email to new user."""
    subject = "Welcome to AS Sportswear!"

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f4;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 28px;">AS Sportswear</h1>
            </div>
            <div style="background: white; padding: 40px 30px; border-radius: 0 0 10px 10px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                <h2 style="color: #333; margin-top: 0;">Welcome to AS Sportswear!</h2>
                <p style="color: #666; line-height: 1.6;">Hi {user.first_name or 'there'},</p>
                <p style="color: #666; line-height: 1.6;">Thank you for creating an account with us! We're excited to have you as part of the AS Sportswear family.</p>
                <p style="color: #666; line-height: 1.6;">Here's what you can do now:</p>
                <ul style="color: #666; line-height: 1.8;">
                    <li>Browse our latest sportswear collection</li>
                    <li>Save your favorite items to your wishlist</li>
                    <li>Track your orders easily</li>
                    <li>Get exclusive member discounts</li>
                </ul>
                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #999; font-size: 12px; text-align: center;">This is an automated message from AS Sportswear. Please do not reply to this email.</p>
            </div>
        </div>
    </body>
    </html>
    """

    send_email(subject, user.email, html_body)


def send_order_confirmation_email(order):
    """Send order confirmation email."""
    subject = f"Order Confirmed - #{order.order_number}"

    items_html = ""
    for item in order.items:
        items_html += f"""
        <tr>
            <td style="padding: 15px; border-bottom: 1px solid #eee;">
                <strong style="color: #333;">{item.product_name}</strong>
                <br><span style="color: #999; font-size: 12px;">Qty: {item.quantity}</span>
            </td>
            <td style="padding: 15px; border-bottom: 1px solid #eee; text-align: right; color: #333;">
                ₹{item.price * item.quantity}
            </td>
        </tr>
        """

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f4;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 28px;">AS Sportswear</h1>
            </div>
            <div style="background: white; padding: 40px 30px; border-radius: 0 0 10px 10px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                <div style="text-align: center; margin-bottom: 30px;">
                    <div style="width: 60px; height: 60px; background: #22c55e; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;">
                        <span style="color: white; font-size: 30px;">✓</span>
                    </div>
                    <h2 style="color: #333; margin: 20px 0 10px;">Order Confirmed!</h2>
                    <p style="color: #666;">Order #{order.order_number}</p>
                </div>

                <table style="width: 100%; border-collapse: collapse;">
                    <thead>
                        <tr style="background: #f8f8f8;">
                            <th style="padding: 15px; text-align: left; color: #666; font-size: 12px; text-transform: uppercase;">Item</th>
                            <th style="padding: 15px; text-align: right; color: #666; font-size: 12px; text-transform: uppercase;">Price</th>
                        </tr>
                    </thead>
                    <tbody>
                        {items_html}
                    </tbody>
                </table>

                <div style="background: #f8f8f8; padding: 20px; margin-top: 20px; border-radius: 8px;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                        <span style="color: #666;">Subtotal</span>
                        <span style="color: #333;">₹{order.subtotal}</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                        <span style="color: #666;">Shipping</span>
                        <span style="color: #333;">₹{order.shipping_cost}</span>
                    </div>
                    {"<div style='display: flex; justify-content: space-between; margin-bottom: 10px;'><span style='color: #22c55e;'>Discount</span><span style='color: #22c55e;'>-₹" + str(order.discount) + "</span></div>" if order.discount else ""}
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 15px 0;">
                    <div style="display: flex; justify-content: space-between;">
                        <strong style="color: #333; font-size: 18px;">Total</strong>
                        <strong style="color: #dc2626; font-size: 18px;">₹{order.total}</strong>
                    </div>
                </div>

                <div style="margin-top: 30px;">
                    <h3 style="color: #333; margin-bottom: 15px;">Shipping Address</h3>
                    <p style="color: #666; line-height: 1.6; margin: 0;">
                        {order.shipping_address.full_name}<br>
                        {order.shipping_address.address_line1}<br>
                        {order.shipping_address.address_line2 + '<br>' if order.shipping_address.address_line2 else ''}
                        {order.shipping_address.city}, {order.shipping_address.state} - {order.shipping_address.pincode}<br>
                        Phone: {order.shipping_address.phone}
                    </p>
                </div>

                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #999; font-size: 12px; text-align: center;">Thank you for shopping with AS Sportswear!</p>
            </div>
        </div>
    </body>
    </html>
    """

    # Send to customer
    if order.user and order.user.email:
        send_email(subject, order.user.email, html_body)


def send_contact_notification_email(submission):
    """Send notification email to admin when contact form is submitted."""
    from app.models.settings import SiteSettings
    settings = SiteSettings.get_settings()
    admin_email = settings.email

    if not admin_email:
        return

    subject = f"New Contact Form Submission - {submission.subject}"

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f4;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 28px;">New Contact Submission</h1>
            </div>
            <div style="background: white; padding: 40px 30px; border-radius: 0 0 10px 10px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                <h2 style="color: #333; margin-top: 0;">{submission.subject}</h2>

                <div style="background: #f8f8f8; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                    <p style="margin: 0 0 10px;"><strong>From:</strong> {submission.name}</p>
                    <p style="margin: 0 0 10px;"><strong>Email:</strong> <a href="mailto:{submission.email}">{submission.email}</a></p>
                    <p style="margin: 0;"><strong>Phone:</strong> {submission.phone or 'Not provided'}</p>
                </div>

                <h3 style="color: #333;">Message:</h3>
                <div style="background: #f8f8f8; padding: 20px; border-radius: 8px; border-left: 4px solid #dc2626;">
                    <p style="color: #666; line-height: 1.6; margin: 0; white-space: pre-wrap;">{submission.message}</p>
                </div>

                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #999; font-size: 12px; text-align: center;">Received on {submission.created_at.strftime('%B %d, %Y at %I:%M %p')}</p>
            </div>
        </div>
    </body>
    </html>
    """

    send_email(subject, admin_email, html_body)


def send_order_status_update_email(order):
    """Send order status update email to customer."""
    if not order.user or not order.user.email:
        return

    status_messages = {
        'pending': 'Your order is being processed.',
        'confirmed': 'Your order has been confirmed!',
        'processing': 'Your order is being prepared for shipment.',
        'shipped': f'Your order has been shipped! Tracking number: {order.tracking_number or "Will be updated soon"}',
        'delivered': 'Your order has been delivered!',
        'cancelled': 'Your order has been cancelled.'
    }

    status_colors = {
        'pending': '#f59e0b',
        'confirmed': '#3b82f6',
        'processing': '#8b5cf6',
        'shipped': '#06b6d4',
        'delivered': '#22c55e',
        'cancelled': '#ef4444'
    }

    subject = f"Order Update - #{order.order_number} - {order.status.title()}"
    status_message = status_messages.get(order.status, 'Your order status has been updated.')
    status_color = status_colors.get(order.status, '#666666')

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f4;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 28px;">AS Sportswear</h1>
            </div>
            <div style="background: white; padding: 40px 30px; border-radius: 0 0 10px 10px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                <h2 style="color: #333; margin-top: 0;">Order Status Update</h2>
                <p style="color: #666; line-height: 1.6;">Hi {order.user.first_name or 'there'},</p>

                <div style="background: #f8f8f8; padding: 20px; border-radius: 8px; text-align: center; margin: 20px 0;">
                    <p style="color: #666; margin: 0 0 10px;">Order #{order.order_number}</p>
                    <span style="background: {status_color}; color: white; padding: 8px 20px; border-radius: 20px; font-weight: bold; text-transform: uppercase; font-size: 14px;">{order.status}</span>
                </div>

                <p style="color: #666; line-height: 1.6; text-align: center; font-size: 16px;">{status_message}</p>

                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #999; font-size: 12px; text-align: center;">Thank you for shopping with AS Sportswear!</p>
            </div>
        </div>
    </body>
    </html>
    """

    send_email(subject, order.user.email, html_body)
