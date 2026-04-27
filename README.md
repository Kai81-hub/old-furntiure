# SLA — Sri Lalith Ambika · Furniture Showroom (Visakhapatnam)

Production-ready Flask + SQLite full-stack project: premium catalog, admin dashboard,
authentication with role-based access, audit logs, rate limiting, CSRF, security
headers, WhatsApp-first sales, SEO-ready.

## Stack
- **Backend:** Flask 3, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Limiter, Flask-Migrate
- **Database:** SQLite (via SQLAlchemy) — easy switch to Postgres via `DATABASE_URL`
- **Frontend:** Server-rendered Jinja2 + HTML5 + CSS3 + vanilla JS
- **Security:** Werkzeug pbkdf2 hashing, account lockout, CSRF, CSP, HSTS, session regeneration
- **Theme:** Warm luxury (ivory / walnut / brass), Playfair Display + Inter

## Quick start

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set a strong SECRET_KEY
python seed.py                    # creates owner + sample categories/products
python app.py                     # http://127.0.0.1:5000
```

Default owner login (printed on first seed): `owner@sla.local` / `ChangeMe!2026`
You will be forced to change the password on first login.

## Project layout

```
sla-furniture/
├── app.py                 # app factory, security headers
├── config.py              # Dev/Prod configs (cookies, sessions)
├── extensions.py          # db, login_manager, csrf, limiter
├── seed.py                # owner + demo data
├── requirements.txt
├── .env.example
├── instance/sla.db        # SQLite (auto-created)
├── blueprints/            # public, auth, account, admin, api
├── models/                # User, Catalog, Orders, System
├── forms/                 # Flask-WTF forms
├── utils/                 # security, uploads, whatsapp, audit
├── static/
│   ├── css/  base.css public.css admin.css auth.css
│   ├── js/   main.js gallery.js admin.js
│   └── images/
├── templates/
│   ├── public/  home, products, product_detail, about, contact, delivery, errors
│   ├── auth/    login, register, forgot, reset, force_change
│   ├── account/ orders, order_detail, profile
│   └── admin/   dashboard, products/, categories/, orders/, returns/, customers/, staff/, settings, audit
└── uploads/products/      # uploaded product images
```

## Pages
**Public:** `/`, `/products`, `/product/<slug>`, `/about`, `/delivery`, `/contact`, `/sitemap.xml`, `/robots.txt`
**Auth:** `/auth/login`, `/auth/register`, `/auth/forgot`, `/auth/reset/<token>`, `/auth/force-change`, `/auth/logout`
**Customer:** `/account/orders`, `/account/orders/<code>`, `/account/profile`
**Admin (`/admin/...`):** dashboard · products CRUD + multi-image upload · categories CRUD · orders + status workflow · returns (owner approve/reject) · customers · staff (owner) · settings (owner) · audit logs (owner)

## Order workflow
`New → Confirmed → Packed → Shipped → Delivered` (or `Cancelled`).
Inquiries from product pages create an `Order` row with status `New`.
Vizag orders use **Showroom Delivery**. Outside Vizag: set delivery mode to **DTDC** and store the tracking number.

## Returns
Only orders with `total ≥ ₹10,000` are eligible. Customers submit a request from
`/delivery`. Owner manually approves or rejects in `/admin/returns`. No automatic refunds.

## Security
- Werkzeug `pbkdf2:sha256` password hashing
- CSRF on every form via Flask-WTF
- Rate limits (Flask-Limiter): login `5 / 15 min`, register `10/hr`, contact `5/hr`, inquiries `10/hr`, returns `5/hr`
- Account lockout after 5 failed logins for 15 minutes
- All login attempts logged in `login_attempts`
- All admin mutations + auth events logged in `audit_logs`
- Force password change on first owner / staff login (`must_change_password`)
- Strong session protection, session regeneration on login, 30 min idle auto-logout
- HttpOnly + SameSite=Lax cookies; `Secure` cookies + HSTS in production
- Security headers: CSP, X-Frame-Options DENY, X-Content-Type-Options, Referrer-Policy, Permissions-Policy
- Image upload validation: extension whitelist + Pillow re-encode + 1600px cap + 8MB request cap
- 2FA-ready (`User.totp_secret` column exists; UI not enabled)

## SEO
- Per-page meta titles + descriptions, canonical URL
- JSON-LD: `FurnitureStore` on every page, `Product` on detail pages
- `/sitemap.xml` enumerates all active products
- `/robots.txt` blocks `/admin` and `/account`
- Clean slug URLs (`/product/heritage-teak-3-seater-sofa`)
- Lazy-loaded images, preconnect to Google Fonts

## WhatsApp integration
Number is editable in **Admin → Settings**. Helpers in `utils/whatsapp.py`:
- Product page: prefilled "Hello, I want Product #ID — name"
- Floating WhatsApp button on every page
- Order / return support messages

## Deployment

### Option 1: Gunicorn + Nginx (VPS)
```bash
gunicorn -w 3 -b 127.0.0.1:8000 app:app
```
Nginx reverse-proxies port 80/443 → 8000. Set `FLASK_ENV=production` and a real `SECRET_KEY` in `.env`. Use Let's Encrypt for HTTPS so `Secure` cookies + HSTS activate.

### Option 2: Render / Railway
- Build: `pip install -r requirements.txt && python seed.py`
- Start: `gunicorn app:app`
- Env vars: `SECRET_KEY`, `FLASK_ENV=production`, `SITE_URL`

### Option 3: PythonAnywhere
- Upload project, create virtualenv, install requirements, point WSGI to `app:app`.

### Switching to Postgres
Set `DATABASE_URL=postgresql+psycopg2://user:pw@host/db` and run `flask db upgrade` (or `python -c "from app import app, db; app.app_context().push(); db.create_all()"`).

## Backups
SQLite DB lives at `instance/sla.db`. Back it up with `cp` while the app is idle, or use `sqlite3 sla.db ".backup 'backup.db'"`.

## Customisation checklist
- [ ] Replace placeholder WhatsApp / phone / email / address in **Admin → Settings**
- [ ] Upload a real logo (replace `static/images/favicon.svg`)
- [ ] Replace hero CSS gradients with real showroom photos
- [ ] Add real product photos via Admin → Products
- [ ] Wire `/auth/forgot` to a real email provider (SMTP / SendGrid). Currently the reset link is shown on screen for the owner to copy.
- [ ] Optional: enable 2FA UI on top of the existing `totp_secret` column.

---
© SLA — Sri Lalith Ambika. Project scaffolding ready for production deployment.
