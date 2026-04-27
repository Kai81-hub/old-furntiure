from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user

from models.orders import Order

bp = Blueprint("account", __name__)


@bp.route("/orders")
@login_required
def orders():
    items = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("account/orders.html", orders=items)


@bp.route("/orders/<code>")
@login_required
def order_detail(code):
    order = Order.query.filter_by(code=code).first_or_404()
    if order.user_id and order.user_id != current_user.id and not current_user.is_staff:
        abort(403)
    return render_template("account/order_detail.html", order=order)


@bp.route("/profile")
@login_required
def profile():
    return render_template("account/profile.html")
