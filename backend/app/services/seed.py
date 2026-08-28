"""
Database seeding script.

Plain Python + SQLAlchemy, no AI involved. Populates Postgres with
realistic fictional demo data so the dashboard looks populated the
first time you open it, and so later AI features (supplier search,
lead scoring, analytics) have real rows to query instead of nothing.

Run with:  python -m app.services.seed
"""

import random

from app.database.session import Base, SessionLocal, engine
from app.models.lead import Lead, LeadPriority, LeadStatus
from app.models.product import Product
from app.models.supplier import Supplier

random.seed(42)  # reproducible demo data across runs

INDUSTRIES = [
    "Manufacturing", "IT Services", "Retail", "Healthcare", "Education",
    "Logistics", "Hospitality", "Construction", "Finance", "E-commerce",
]

LOCATIONS = [
    "Mumbai", "Delhi", "Bengaluru", "Pune", "Hyderabad",
    "Chennai", "Ahmedabad", "Kolkata", "Jaipur", "Surat",
]

SUPPLIERS_SEED = [
    # (name, industry, location, rating, moq, delivery_days, bulk_discount_percent)
    ("OfficePro Supplies", "Office Furniture", "Mumbai", 4.7, 100, 7, 8),
    ("TechSource India", "IT Hardware", "Bengaluru", 4.6, 20, 5, 10),
    ("Mumbai Business Solutions", "Office Furniture", "Mumbai", 4.5, 50, 10, 5),
    ("Delhi Office Systems", "Office Furniture", "Delhi", 4.3, 75, 8, 6),
    ("Industrial Direct", "Industrial Equipment", "Pune", 4.4, 10, 12, 12),
    ("Chennai Networking Co", "Networking Equipment", "Chennai", 4.2, 15, 6, 7),
    ("Hyderabad Print Solutions", "Printers", "Hyderabad", 4.1, 5, 5, 5),
    ("Ahmedabad Packaging Ltd", "Packaging", "Ahmedabad", 4.0, 200, 4, 15),
    ("Kolkata Furniture House", "Office Furniture", "Kolkata", 3.9, 40, 9, 4),
    ("Jaipur Textile Traders", "Packaging", "Jaipur", 4.0, 100, 6, 6),
    ("Surat Industrial Supplies", "Industrial Equipment", "Surat", 3.8, 20, 14, 9),
    ("Pune Tech Distributors", "IT Hardware", "Pune", 4.5, 10, 4, 8),
    ("Bengaluru Server Hub", "Networking Equipment", "Bengaluru", 4.6, 5, 5, 10),
    ("National Office Mart", "Office Furniture", "Delhi", 4.2, 60, 8, 5,),
    ("Metro Print & Copy", "Printers", "Mumbai", 4.0, 10, 6, 4),
    ("Coastal Logistics Supplies", "Packaging", "Chennai", 3.9, 150, 5, 11),
    ("Sunrise Industrial Corp", "Industrial Equipment", "Hyderabad", 4.3, 15, 10, 8),
    ("Prime Networking Solutions", "Networking Equipment", "Delhi", 4.4, 10, 7, 6),
    ("EastWest Office Supplies", "Office Furniture", "Kolkata", 4.1, 30, 9, 5),
    ("Global Tech Traders", "IT Hardware", "Mumbai", 4.5, 25, 5, 9),
]

PRODUCTS_BY_CATEGORY = {
    "Office Furniture": [
        ("Ergonomic Office Chair", 1400, 10),
        ("Executive Office Chair", 4500, 5),
        ("Mesh Back Office Chair", 1100, 20),
        ("Adjustable Standing Desk", 8500, 5),
        ("4-Seater Workstation Desk", 15000, 2),
        ("Visitor Chair", 900, 10),
        ("Conference Table (8-seater)", 22000, 1),
        ("Filing Cabinet - 4 Drawer", 6500, 2),
    ],
    "IT Hardware": [
        ("Business Laptop 14-inch i5", 45000, 5),
        ("Business Laptop 15-inch i7", 65000, 5),
        ("27-inch Monitor FHD", 9500, 5),
        ("Wireless Keyboard & Mouse Combo", 1200, 10),
        ("Docking Station USB-C", 4200, 5),
        ("External SSD 1TB", 6800, 5),
    ],
    "Networking Equipment": [
        ("24-Port Gigabit Switch", 8500, 2),
        ("Enterprise WiFi Access Point", 6200, 3),
        ("Rack Server 1U", 185000, 1),
        ("Network Firewall Appliance", 42000, 1),
        ("Patch Panel 24-Port", 2200, 2),
        ("Cat6 Cable (305m box)", 4500, 1),
    ],
    "Printers": [
        ("Laser Printer Monochrome", 12500, 1),
        ("Laser Printer Color", 24000, 1),
        ("All-in-One Inkjet Printer", 8200, 1),
        ("Industrial Label Printer", 18500, 1),
        ("Toner Cartridge (Black)", 1800, 5),
    ],
    "Packaging": [
        ("Corrugated Boxes (Pack of 50)", 1500, 20),
        ("Bubble Wrap Roll 100m", 2200, 10),
        ("Packaging Tape (Pack of 24)", 950, 20),
        ("Stretch Film Roll", 1100, 15),
        ("Custom Printed Boxes (Pack of 100)", 6500, 5),
    ],
    "Industrial Equipment": [
        ("Industrial Air Compressor", 68000, 1),
        ("Forklift (Electric, 2 Ton)", 950000, 1),
        ("Industrial Shelving Unit", 12500, 5),
        ("Conveyor Belt System (5m)", 145000, 1),
        ("Safety Helmet (Pack of 20)", 4800, 5),
    ],
}

REQUIREMENT_TEMPLATES = [
    ("{qty} office chairs for a new office", "Office Furniture", (300, 900)),
    ("{qty} business laptops for our IT team", "IT Hardware", (30000, 70000)),
    ("Networking setup with {qty} access points for new branch", "Networking Equipment", (5000, 45000)),
    ("{qty} laser printers for our regional offices", "Printers", (8000, 25000)),
    ("Packaging supplies for {qty} shipments per month", "Packaging", (1000, 7000)),
    ("Industrial shelving for a new warehouse, {qty} units", "Industrial Equipment", (10000, 200000)),
    ("{qty} executive chairs for the leadership floor", "Office Furniture", (3000, 5000)),
    ("Servers and switches for a data center expansion", "Networking Equipment", (50000, 200000)),
    ("{qty} standing desks for a new hybrid-work office", "Office Furniture", (5000, 9000)),
    ("Bulk packaging material for e-commerce fulfillment, {qty} units", "Packaging", (900, 6500)),
]

COMPANY_PREFIXES = [
    "ABC", "XYZ", "Tech", "Global", "National", "Metro", "Prime", "Elite",
    "Summit", "Horizon", "Apex", "Bluewave", "Silverline", "Greenfield", "Vertex",
]
COMPANY_SUFFIXES = [
    "Manufacturing Pvt Ltd", "Corp", "Industries", "Solutions Pvt Ltd",
    "Enterprises", "Systems Ltd", "Logistics Pvt Ltd", "Retail Pvt Ltd",
    "Technologies", "Traders Pvt Ltd",
]

FIRST_NAMES = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Anjali", "Suresh", "Neha", "Karan", "Divya"]
LAST_NAMES = ["Sharma", "Verma", "Iyer", "Patel", "Reddy", "Nair", "Gupta", "Singh", "Rao", "Mehta"]


def seed_suppliers(db) -> list[Supplier]:
    suppliers = []
    for name, industry, location, rating, moq, delivery, discount in SUPPLIERS_SEED:
        supplier = Supplier(
            name=name,
            industry=industry,
            location=location,
            rating=rating,
            minimum_order_quantity=moq,
            average_delivery_days=delivery,
            bulk_discount_percent=discount,
        )
        db.add(supplier)
        suppliers.append(supplier)
    db.flush()  # assigns IDs without committing yet
    return suppliers


def seed_products(db, suppliers: list[Supplier]) -> None:
    # Each supplier's "industry" field (repurposed above as a product category
    # label, e.g. "Office Furniture") tells us which product catalog it sells.
    suppliers_by_category: dict[str, list[Supplier]] = {}
    for supplier in suppliers:
        suppliers_by_category.setdefault(supplier.industry, []).append(supplier)

    count = 0
    for category, items in PRODUCTS_BY_CATEGORY.items():
        matching_suppliers = suppliers_by_category.get(category, suppliers)
        for name, price, moq in items:
            supplier = random.choice(matching_suppliers)
            db.add(
                Product(
                    name=name,
                    category=category,
                    description=f"{name} - demo product supplied by {supplier.name}.",
                    price=price,
                    supplier_id=supplier.id,
                    minimum_order_quantity=moq,
                    availability=random.random() > 0.08,
                )
            )
            count += 1

    # Top up past 50 products by repeating a few catalog items under
    # different suppliers, common in real B2B marketplaces.
    while count < 55:
        category = random.choice(list(PRODUCTS_BY_CATEGORY.keys()))
        name, price, moq = random.choice(PRODUCTS_BY_CATEGORY[category])
        supplier = random.choice(suppliers_by_category.get(category, suppliers))
        db.add(
            Product(
                name=f"{name} (Bulk Pack)",
                category=category,
                description=f"{name} bulk pack - demo product supplied by {supplier.name}.",
                price=round(price * random.uniform(0.9, 1.3), 2),
                supplier_id=supplier.id,
                minimum_order_quantity=moq * 2,
                availability=True,
            )
        )
        count += 1


def _score_and_priority(budget: float, quantity: int, has_all_info: bool) -> tuple[float | None, LeadPriority | None]:
    # Only a subset of seeded leads are "already analyzed" so the Leads
    # page shows a realistic mix of NEW and ANALYZED rows, same as a
    # real pipeline where not everything has been triaged yet.
    if random.random() > 0.65:
        return None, None

    score = 5.0
    if budget and budget > 500000:
        score += 2
    elif budget and budget > 100000:
        score += 1
    if quantity and quantity > 200:
        score += 1.5
    elif quantity and quantity > 50:
        score += 0.7
    if has_all_info:
        score += 1
    score += random.uniform(-0.8, 0.8)
    score = round(max(0, min(10, score)), 1)

    if score >= 8:
        priority = LeadPriority.HIGH
    elif score >= 5:
        priority = LeadPriority.MEDIUM
    else:
        priority = LeadPriority.LOW
    return score, priority


def seed_leads(db, count: int = 55) -> None:
    for _ in range(count):
        template, category, budget_range = random.choice(REQUIREMENT_TEMPLATES)
        quantity = random.choice([20, 50, 100, 150, 200, 300, 500, 800])
        requirement = template.format(qty=quantity)
        budget = round(random.uniform(*budget_range) * (quantity / 100), -2)
        company = f"{random.choice(COMPANY_PREFIXES)} {random.choice(COMPANY_SUFFIXES)}"
        contact = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        industry = random.choice(INDUSTRIES)
        location = random.choice(LOCATIONS)
        has_all_info = random.random() > 0.2

        score, priority = _score_and_priority(budget, quantity, has_all_info)
        status = LeadStatus.NEW if score is None else random.choice(
            [LeadStatus.ANALYZED, LeadStatus.CONTACTED, LeadStatus.WON, LeadStatus.LOST]
        )

        db.add(
            Lead(
                company_name=company,
                contact_name=contact,
                industry=industry,
                location=location,
                requirement=requirement,
                budget=budget if has_all_info else None,
                quantity=quantity,
                additional_info="Delivery timeline not specified." if not has_all_info else None,
                lead_score=score,
                priority=priority,
                status=status,
            )
        )


def run() -> None:
    # create_all() is fine for a demo project with no migration history yet.
    # A real production app would use Alembic migrations instead.
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing_leads = db.query(Lead).count()
        if existing_leads > 0:
            print(f"Database already has {existing_leads} leads. Skipping seed (run with --reset to wipe first).")
            return

        suppliers = seed_suppliers(db)
        seed_products(db, suppliers)
        seed_leads(db, count=55)
        db.commit()
        print("Seed complete: 20 suppliers, 55+ products, 55 leads.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def reset() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("Database reset (all tables dropped and recreated).")
    run()


if __name__ == "__main__":
    import sys

    if "--reset" in sys.argv:
        reset()
    else:
        run()
