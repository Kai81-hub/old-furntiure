from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, make_response
from sqlalchemy import or_

from extensions import db, limiter
from models.catalog import Category, Product
from models.orders import Order, OrderStatus
from forms import ContactForm, InquiryForm
from utils.audit import log_event
from utils.whatsapp import whatsapp_url, product_message

bp = Blueprint("public", __name__)


@bp.route("/")
def home():
    featured = (
        Product.query.filter_by(is_active=True, is_featured=True)
        .order_by(Product.created_at.desc())
        .limit(8)
        .all()
    )
    if not featured:
        featured = Product.query.filter_by(is_active=True).order_by(Product.created_at.desc()).limit(8).all()
    categories = Category.query.filter_by(is_active=True).order_by(Category.name).all()
    return render_template("public/home.html", featured=featured, categories=categories)


@bp.route("/products")
def products():
    q = request.args.get("q", "").strip()
    cat_slug = request.args.get("category", "").strip()
    page = max(1, int(request.args.get("page", 1)))

    query = Product.query.filter_by(is_active=True)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Product.name.ilike(like), Product.description.ilike(like), Product.material.ilike(like)))
    if cat_slug:
        cat = Category.query.filter_by(slug=cat_slug).first_or_404()
        query = query.filter_by(category_id=cat.id)
    pagination = query.order_by(Product.created_at.desc()).paginate(page=page, per_page=12, error_out=False)
    categories = Category.query.filter_by(is_active=True).order_by(Category.name).all()
    return render_template(
        "public/products.html",
        pagination=pagination,
        products=pagination.items,
        categories=categories,
        q=q,
        active_cat=cat_slug,
    )


@bp.route("/product/<slug>")
def product_detail(slug):
    product = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    product.views = (product.views or 0) + 1
    db.session.commit()
    related = (
        Product.query.filter(Product.category_id == product.category_id, Product.id != product.id, Product.is_active == True)
        .limit(4)
        .all()
    )
    inquiry_form = InquiryForm()
    return render_template(
        "public/product_detail.html",
        product=product,
        related=related,
        inquiry_form=inquiry_form,
        wa_url=whatsapp_url(product_message(product)),
    )


@bp.route("/about")
def about():
    return render_template("public/about.html")


@bp.route("/delivery")
def delivery():
    return render_template("public/delivery.html")


@bp.route("/contact", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        order = Order(
            customer_name=form.name.data,
            customer_phone=form.phone.data,
            customer_email=form.email.data,
            notes=form.message.data,
            source="contact",
            status=OrderStatus.NEW,
        )
        order.code = f"INQ-{int(datetime.utcnow().timestamp())}"
        db.session.add(order)
        db.session.commit()
        log_event("contact.submit", target=order.code)
        flash("Thanks! Our team will reach out shortly.", "success")
        return redirect(url_for("public.contact"))
    return render_template("public/contact.html", form=form)


@bp.route("/sitemap.xml")
def sitemap():
    base = request.url_root.rstrip("/")
    pages = ["", "/products", "/about", "/delivery", "/contact"]
    urls = [f"{base}{p}" for p in pages]
    for p in Product.query.filter_by(is_active=True).all():
        urls.append(f"{base}/product/{p.slug}")
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        xml.append(f"<url><loc>{u}</loc></url>")
    xml.append("</urlset>")
    resp = make_response("\n".join(xml))
    resp.headers["Content-Type"] = "application/xml"
    return resp


@bp.route("/robots.txt")
def robots():
    base = request.url_root.rstrip("/")
    body = f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /account\nSitemap: {base}/sitemap.xml\n"
    resp = make_response(body)
    resp.headers["Content-Type"] = "text/plain"
    return resp
