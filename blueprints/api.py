from datetime import datetime
from flask import Blueprint, request, jsonify, redirect, url_for, flash
from flask_login import current_user

from extensions import db, csrf, limiter
from models.catalog import Product
from models.orders import Order, OrderItem, OrderStatus, ReturnRequest, ReturnStatus
from forms import InquiryForm, ReturnRequestForm
from utils.audit import log_event

bp = Blueprint("api", __name__)


@bp.route("/inquiry/<int:product_id>", methods=["POST"])
@limiter.limit("10 per hour")
def inquiry(product_id):
    product = Product.query.get_or_404(product_id)
    form = InquiryForm()
    if not form.validate_on_submit():
        flash("Please fill all required fields correctly.", "error")
        return redirect(url_for("public.product_detail", slug=product.slug))
    order = Order(
        user_id=current_user.id if current_user.is_authenticated else None,
        customer_name=form.name.data.strip(),
        customer_phone=form.phone.data.strip(),
        customer_email=(form.email.data or "").strip(),
        pincode=form.pincode.data,
        notes=form.notes.data,
        source="inquiry",
        status=OrderStatus.NEW,
        subtotal=product.price,
        total=product.price,
    )
    order.code = f"ORD-{int(datetime.utcnow().timestamp())}"
    db.session.add(order)
    db.session.flush()
    db.session.add(OrderItem(
        order_id=order.id, product_id=product.id, product_name=product.name,
        unit_price=product.price, qty=1, line_total=product.price,
    ))
    db.session.commit()
    log_event("inquiry.create", target=order.code)
    flash(f"Thanks! Inquiry {order.code} received. Our team will contact you on WhatsApp.", "success")
    return redirect(url_for("public.product_detail", slug=product.slug))


@bp.route("/return", methods=["POST"])
@limiter.limit("5 per hour")
def request_return():
    form = ReturnRequestForm()
    if not form.validate_on_submit():
        flash("Please fill all fields correctly.", "error")
        return redirect(url_for("public.delivery"))
    order = Order.query.filter_by(code=form.order_code.data.strip()).first()
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for("public.delivery"))
    if not order.is_return_eligible:
        flash("Returns are only available on orders above ₹10,000.", "error")
        return redirect(url_for("public.delivery"))
    r = ReturnRequest(order_id=order.id, reason=form.reason.data, status=ReturnStatus.PENDING)
    db.session.add(r)
    db.session.commit()
    log_event("return.request", target=order.code)
    flash("Return request submitted. Our team will review it.", "success")
    return redirect(url_for("public.delivery"))
