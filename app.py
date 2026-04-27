import os
from flask import Flask, render_template, send_from_directory, g, session
from werkzeug.middleware.proxy_fix import ProxyFix

from config import get_config
from extensions import db, login_manager, csrf, limiter, migrate
from utils.security import apply_security_headers, enforce_session_timeout


def create_app():
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(get_config())
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "products"), exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "instance"), exist_ok=True)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Models (register with SQLAlchemy)
    from models import user as _user, catalog as _catalog, orders as _orders, system as _system  # noqa

    @login_manager.user_loader
    def load_user(uid):
        from models.user import User
        return db.session.get(User, int(uid))

    # Blueprints
    from blueprints.public import bp as public_bp
    from blueprints.auth import bp as auth_bp
    from blueprints.account import bp as account_bp
    from blueprints.admin import bp as admin_bp
    from blueprints.api import bp as api_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(account_bp, url_prefix="/account")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")

    # Security & session lifecycle
    app.before_request(enforce_session_timeout)
    app.after_request(apply_security_headers)

    # Inject site-wide context
    @app.context_processor
    def inject_globals():
        from models.system import Setting
        return {
            "BRAND_NAME": app.config["BRAND_NAME"],
            "BRAND_CITY": app.config["BRAND_CITY"],
            "settings": Setting.as_dict(),
        }

    # Uploaded files
    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    # Errors
    @app.errorhandler(404)
    def not_found(e):
        return render_template("public/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("public/500.html"), 500

    @app.errorhandler(429)
    def ratelimited(e):
        return render_template("public/429.html", error=str(e.description)), 429

    # CLI helper
    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Database initialized.")

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", False))
