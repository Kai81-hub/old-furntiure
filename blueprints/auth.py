from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, request, flash, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from extensions import db, limiter
from models.user import User, Role, LoginAttempt
from forms import LoginForm, RegisterForm, ForgotForm, ResetForm, ForceChangeForm
from utils.audit import log_event

bp = Blueprint("auth", __name__)

LOCKOUT_THRESHOLD = 5
LOCKOUT_MINUTES = 15


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="pwreset")


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per 15 minutes", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("public.home"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        ip = request.remote_addr
        ua = (request.user_agent.string or "")[:255]
        if user and user.locked_until and user.locked_until > datetime.utcnow():
            flash("Account temporarily locked. Try later.", "error")
            db.session.add(LoginAttempt(email=form.email.data, ip=ip, user_agent=ua, success=False))
            db.session.commit()
            return render_template("auth/login.html", form=form)
        if user and user.is_active and user.check_password(form.password.data):
            user.failed_logins = 0
            user.locked_until = None
            user.last_login_at = datetime.utcnow()
            db.session.add(LoginAttempt(email=user.email, ip=ip, user_agent=ua, success=True))
            db.session.commit()
            session.clear()  # prevent fixation
            login_user(user, remember=form.remember.data)
            session.permanent = True
            log_event("auth.login", target=user.email)
            if user.must_change_password:
                return redirect(url_for("auth.force_change"))
            nxt = request.args.get("next")
            if user.is_staff:
                return redirect(nxt or url_for("admin.dashboard"))
            return redirect(nxt or url_for("public.home"))
        # Fail path
        if user:
            user.failed_logins = (user.failed_logins or 0) + 1
            if user.failed_logins >= LOCKOUT_THRESHOLD:
                user.locked_until = datetime.utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
            db.session.commit()
        db.session.add(LoginAttempt(email=form.email.data, ip=ip, user_agent=ua, success=False))
        db.session.commit()
        flash("Invalid email or password.", "error")
    return render_template("auth/login.html", form=form)


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("public.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash("Email already in use.", "error")
            return render_template("auth/register.html", form=form)
        u = User(
            email=email,
            full_name=form.full_name.data.strip(),
            phone=form.phone.data,
            role=Role.CUSTOMER,
        )
        u.set_password(form.password.data)
        db.session.add(u)
        db.session.commit()
        login_user(u)
        log_event("auth.register", target=u.email)
        flash("Welcome to SLA!", "success")
        return redirect(url_for("public.home"))
    return render_template("auth/register.html", form=form)


@bp.route("/logout")
@login_required
def logout():
    log_event("auth.logout", target=current_user.email)
    logout_user()
    session.clear()
    flash("Signed out.", "info")
    return redirect(url_for("public.home"))


@bp.route("/forgot", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def forgot():
    form = ForgotForm()
    token_link = None
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user:
            token = _serializer().dumps(user.email)
            token_link = url_for("auth.reset", token=token, _external=True)
            log_event("auth.forgot", target=user.email)
        flash("If the email exists, a reset link has been generated.", "info")
    # In production, email this link. For demo we display it on screen for the owner.
    return render_template("auth/forgot.html", form=form, token_link=token_link)


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    try:
        email = _serializer().loads(token, max_age=60 * 30)
    except SignatureExpired:
        flash("Reset link expired.", "error")
        return redirect(url_for("auth.forgot"))
    except BadSignature:
        flash("Invalid reset link.", "error")
        return redirect(url_for("auth.forgot"))
    user = User.query.filter_by(email=email).first_or_404()
    form = ResetForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.failed_logins = 0
        user.locked_until = None
        db.session.commit()
        log_event("auth.reset", target=user.email)
        flash("Password updated. Please sign in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", form=form)


@bp.route("/force-change", methods=["GET", "POST"])
@login_required
def force_change():
    form = ForceChangeForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password incorrect.", "error")
        else:
            current_user.set_password(form.password.data)
            current_user.must_change_password = False
            db.session.commit()
            log_event("auth.force_change", target=current_user.email)
            flash("Password updated.", "success")
            return redirect(url_for("admin.dashboard") if current_user.is_staff else url_for("public.home"))
    return render_template("auth/force_change.html", form=form)
