"""Seed database with owner user, settings, categories, sample products."""
import os
from app import app
from extensions import db
from models.user import User, Role
from models.catalog import Category, Product
from models.system import Setting


SAMPLE_CATEGORIES = [
    ("Sofas", "Premium handcrafted sofas for your living room."),
    ("Beds", "Solid wood beds that last generations."),
    ("Dining", "Family dining tables in teak and rosewood."),
    ("Wardrobes", "Spacious wardrobes with elegant finishes."),
    ("Office", "Workspace furniture for productivity."),
    ("Decor", "Accent pieces to complete your home."),
]

SAMPLE_PRODUCTS = [
    ("Heritage Teak 3-Seater Sofa", "Sofas", 48500, "Solid Teak + Velvet", '84" x 36" x 32"', "Hand-carved teak frame with cushioned seating."),
    ("Royal Tufted Leather Sofa", "Sofas", 62500, "Top-grain Leather", '90" x 38" x 34"', "Deep-buttoned leather sofa, perfect for premium living rooms."),
    ("Mysuru Rosewood King Bed", "Beds", 78900, "Rosewood", '78" x 72"', "Storage king bed with hand-polished rosewood."),
    ("Sheesham Storage Queen Bed", "Beds", 54200, "Sheesham", '78" x 60"', "Practical hydraulic storage with classic finish."),
    ("Visakha 6-Seater Dining Set", "Dining", 89000, "Teak", '72" x 36"', "Solid teak dining set including chairs."),
    ("Round Marble Top Dining Table", "Dining", 42500, "Marble + Mango Wood", "48\" diameter", "Italian marble top with engineered base."),
    ("Lalith 4-Door Wardrobe", "Wardrobes", 67500, "Engineered Wood + Veneer", '78" x 84" x 24"', "Premium veneer wardrobe with soft-close hinges."),
    ("Compact 2-Door Wardrobe", "Wardrobes", 28900, "Engineered Wood", '78" x 36" x 22"', "Space-saving design for modern apartments."),
    ("Executive Office Desk", "Office", 35400, "Walnut", '60" x 30" x 30"', "Ergonomic walnut desk with cable management."),
    ("Leather Executive Chair", "Office", 18900, "Top-grain Leather", "Adjustable", "High-back leather chair with lumbar support."),
    ("Brass Inlay Coffee Table", "Decor", 21500, "Mango Wood + Brass", '42" x 24"', "Statement coffee table with brass inlay work."),
    ("Carved Side Console", "Decor", 24800, "Sheesham", '48" x 14" x 32"', "Hand-carved console for entryways."),
]


def slugify(s):
    import re
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s[:200]


def main():
    with app.app_context():
        db.create_all()

        # Owner
        owner_email = os.getenv("OWNER_EMAIL", "owner@sla.local").lower()
        owner_pw = os.getenv("OWNER_TEMP_PASSWORD", "ChangeMe!2026")
        owner = User.query.filter_by(email=owner_email).first()
        if not owner:
            owner = User(
                email=owner_email,
                full_name="SLA Owner",
                role=Role.OWNER,
                must_change_password=True,
            )
            owner.set_password(owner_pw)
            db.session.add(owner)
            print(f"Owner created: {owner_email} / {owner_pw}")
        else:
            print(f"Owner already exists: {owner_email}")

        # Settings
        defaults = {
            "whatsapp_number": "+91XXXXXXXXXX",
            "phone_number": "+91 XXXXX XXXXX",
            "email_address": "hello@sla-furniture.com",
            "address": "Sri Lalith Ambika Furniture, Visakhapatnam, Andhra Pradesh, India",
            "hours": "Mon–Sat 10:00 AM – 8:30 PM",
            "map_url": "",
        }
        for k, v in defaults.items():
            if not Setting.get(k):
                Setting.set(k, v)

        # Categories
        cat_map = {}
        for name, desc in SAMPLE_CATEGORIES:
            c = Category.query.filter_by(name=name).first()
            if not c:
                c = Category(name=name, slug=slugify(name), description=desc)
                db.session.add(c)
                db.session.flush()
            cat_map[name] = c

        # Products
        for name, cat, price, material, dims, desc in SAMPLE_PRODUCTS:
            if Product.query.filter_by(name=name).first():
                continue
            db.session.add(Product(
                name=name,
                slug=slugify(name),
                category_id=cat_map[cat].id,
                price=price,
                mrp=int(price * 1.15),
                material=material,
                dimensions=dims,
                short_description=desc[:200],
                description=desc,
                availability="In Stock",
                is_featured=True,
                is_active=True,
            ))
        db.session.commit()
        print("Seed complete.")


if __name__ == "__main__":
    main()
