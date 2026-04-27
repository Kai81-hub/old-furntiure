import re
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models.catalog import Category, Product, ProductImage
from models.user import User, Role
from models.orders import Order, OrderItem, ReturnRequest, OrderStatus, ReturnStatus
from models.system import AuditLog, Setting
from forms import (
    CategoryForm, ProductForm, StaffForm, OrderStatusForm,
    ReturnDecisionForm, SettingsForm,
)
from utils.security import staff_required, owner_required
from utils.uploads import save_product_image
from utils.audit import log_event

bp = Blueprint("admin", __name__)


def slugify(s):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s[:200] or "item"


def unique_slug(model, base):
    slug, n = base, 1
    while model.query.filter_by(slug=slug).first():
        n += 1
        slug = f"{base}-{n}"
    return slug


# -------- Dashboard --------
@bp.route("/")
@login_required
@staff_required
def dashboard():
    stats = {
        "products": Product.query.count(),
        "categories": Category.query.count(),
        "orders_new": Order.query.filter_by(status=OrderStatus.NEW).count(),
        "orders_total": Order.query.count(),
        "customers": User.query.filter_by(role=Role.CUSTOMER).count(),
        "returns_pending": ReturnRequest.query.filter_by(status=ReturnStatus.PENDING).count(),
        "revenue_30d": db.session.query(func.coalesce(func.sum(Order.total), 0))
        .filter(Order.status == OrderStatus.DELIVERED, Order.created_at >= datetime.utcnow() - timedelta(days=30))
        .scalar(),
    }
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(8).all()
    return render_template("admin/dashboard.html", stats=stats, recent_orders=recent_orders)


# -------- Categories --------
@bp.route("/categories")
@login_required
@staff_required
def categories():
    items = Category.query.order_by(Category.name).all()
    return render_template("admin/categories/list.html", items=items)


@bp.route("/categories/new", methods=["GET", "POST"])
@bp.route("/categories/<int:cid>/edit", methods=["GET", "POST"])
@login_required
@staff_required
def category_edit(cid=None):
    cat = Category.query.get(cid) if cid else None
    form = CategoryForm(obj=cat)
    if form.validate_on_submit():
        if not cat:
            cat = Category(slug=unique_slug(Category, slugify(form.name.data)))
            db.session.add(cat)
        cat.name = form.name.data
        cat.description = form.description.data
        cat.is_active = form.is_active.data
        if form.image.data:
            try:
                cat.image = save_product_image(form.image.data)
            except ValueError as e:
                flash(str(e), "error")
        db.session.commit()
        log_event("category.save", target=cat.id)
        flash("Category saved.", "success")
        return redirect(url_for("admin.categories"))
    return render_template("admin/categories/edit.html", form=form, cat=cat)


@bp.route("/categories/<int:cid>/delete", methods=["POST"])
@login_required
@staff_required
def category_delete(cid):
    cat = Category.query.get_or_404(cid)
    db.session.delete(cat)
    db.session.commit()
    log_event("category.delete", target=cid)
    flash("Category deleted.", "info")
    return redirect(url_for("admin.categories"))


# -------- Products --------
@bp.route("/products")
@login_required
@staff_required
def products():
    items = Product.query.order_by(Product.created_at.desc()).all()
    return render_template("admin/products/list.html", items=items)


@bp.route("/products/new", methods=["GET", "POST"])
@bp.route("/products/<int:pid>/edit", methods=["GET", "POST"])
@login_required
@staff_required
def product_edit(pid=None):
    product = Product.query.get(pid) if pid else None
    form = ProductForm(obj=product)
    form.category_id.choices = [(c.id, c.name) for c in Category.query.order_by(Category.name).all()]
    if form.validate_on_submit():
        if not product:
            product = Product(slug=unique_slug(Product, slugify(form.name.data)))
            db.session.add(product)
        for field in ("name", "sku", "category_id", "price", "mrp", "material", "dimensions",
                      "color", "short_description", "description", "availability",
                      "is_featured", "is_active"):
            setattr(product, field, getattr(form, field).data)
        db.session.flush()
        # Images
        for f in (form.images.data or []):
            if not f or not getattr(f, "filename", ""):
                continue
            try:
                fname = save_product_image(f)
            except ValueError as e:
                flash(str(e), "error")
                continue
            db.session.add(ProductImage(product_id=product.id, filename=fname, sort_order=len(product.images)))
        db.session.commit()
        log_event("product.save", target=product.id)
        flash("Product saved.", "success")
        return redirect(url_for("admin.products"))
    return render_template("admin/products/edit.html", form=form, product=product)


@bp.route("/products/<int:pid>/delete", methods=["POST"])
@login_required
@staff_required
def product_delete(pid):
    p = Product.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    log_event("product.delete", target=pid)
    flash("Product deleted.", "info")
    return redirect(url_for("admin.products"))


@bp.route("/products/images/<int:img_id>/delete", methods=["POST"])
@login_required
@staff_required
def product_image_delete(img_id):
    img = ProductImage.query.get_or_404(img_id)
    pid = img.product_id
    db.session.delete(img)
    db.session.commit()
    return redirect(url_for("admin.product_edit", pid=pid))


# -------- Orders --------
@bp.route("/orders")
@login_required
@staff_required
def orders():
    status = request.args.get("status", "")
    q = Order.query
    if status:
        q = q.filter_by(status=status)
    items = q.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders/list.html", items=items, status=status, statuses=OrderStatus.ALL)


@bp.route("/orders/<int:oid>", methods=["GET", "POST"])
@login_required
@staff_required
def order_detail(oid):
    order = Order.query.get_or_404(oid)
    form = OrderStatusForm(status=order.status, courier_tracking=order.courier_tracking, notes=order.notes)
    form.status.choices = [(s, s) for s in OrderStatus.ALL]
    if form.validate_on_submit():
        order.status = form.status.data
        order.courier_tracking = form.courier_tracking.data
        order.notes = form.notes.data
        db.session.commit()
        log_event("order.update", target=order.code, meta=order.status)
        flash("Order updated.", "success")
        return redirect(url_for("admin.order_detail", oid=oid))
    return render_template("admin/orders/detail.html", order=order, form=form)


# -------- Returns --------
@bp.route("/returns")
@login_required
@staff_required
def returns():
    items = ReturnRequest.query.order_by(ReturnRequest.created_at.desc()).all()
    return render_template("admin/returns/list.html", items=items)


@bp.route("/returns/<int:rid>", methods=["GET", "POST"])
@login_required
@staff_required
def return_detail(rid):
    r = ReturnRequest.query.get_or_404(rid)
    form = ReturnDecisionForm(status=r.status, decision_notes=r.decision_notes)
    form.status.choices = [(s, s) for s in ReturnStatus.ALL]
    if form.validate_on_submit():
        # Owner-only for approval/rejection per spec
        if form.status.data in (ReturnStatus.APPROVED, ReturnStatus.REJECTED) and not current_user.is_owner:
            abort(403)
        r.status = form.status.data
        r.decision_notes = form.decision_notes.data
        r.decided_by = current_user.id
        db.session.commit()
        log_event("return.update", target=r.id, meta=r.status)
        flash("Return updated.", "success")
        return redirect(url_for("admin.return_detail", rid=rid))
    return render_template("admin/returns/detail.html", r=r, form=form)


# -------- Customers --------
@bp.route("/customers")
@login_required
@staff_required
def customers():
    items = User.query.filter_by(role=Role.CUSTOMER).order_by(User.created_at.desc()).all()
    return render_template("admin/customers/list.html", items=items)


# -------- Staff (owner only) --------
@bp.route("/staff")
@login_required
@owner_required
def staff_list():
    items = User.query.filter(User.role.in_([Role.OWNER, Role.STAFF])).order_by(User.created_at.desc()).all()
    return render_template("admin/staff/list.html", items=items)


@bp.route("/staff/new", methods=["GET", "POST"])
@login_required
@owner_required
def staff_new():
    form = StaffForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("Email already exists.", "error")
        else:
            u = User(
                email=form.email.data.lower(),
                full_name=form.full_name.data,
                phone=form.phone.data,
                role=Role.STAFF,
                must_change_password=True,
            )
            u.set_password(form.password.data)
            db.session.add(u)
            db.session.commit()
            log_event("staff.create", target=u.email)
            flash("Staff created.", "success")
            return redirect(url_for("admin.staff_list"))
    return render_template("admin/staff/edit.html", form=form)


@bp.route("/staff/<int:uid>/toggle", methods=["POST"])
@login_required
@owner_required
def staff_toggle(uid):
    u = User.query.get_or_404(uid)
    if u.is_owner:
        flash("Cannot disable an owner here.", "error")
    else:
        u.is_active = not u.is_active
        db.session.commit()
        log_event("staff.toggle", target=u.email, meta=str(u.is_active))
    return redirect(url_for("admin.staff_list"))


# -------- Settings --------
@bp.route("/settings", methods=["GET", "POST"])
@login_required
@owner_required
def settings():
    keys = ["whatsapp_number", "phone_number", "email_address", "address", "hours", "map_url"]
    current = {k: Setting.get(k, "") for k in keys}
    form = SettingsForm(data=current)
    if form.validate_on_submit():
        for k in keys:
            Setting.set(k, getattr(form, k).data or "")
        log_event("settings.update")
        flash("Settings saved.", "success")
        return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", form=form)


# -------- Audit --------
@bp.route("/audit")
@login_required
@owner_required
def audit():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(500).all()
    return render_template("admin/audit.html", logs=logs)
