"""
scripts/seed_all.py
Master seed script — runs all data generators in dependency order.

Order:
1. Create admin user
2. Generate merchants
3. Generate customers
4. Generate devices
5. Generate blacklists
6. Generate synthetic transactions (if no IEEE-CIS data)

Prerequisites:
  - .venv must exist with requirements installed
  - Database must be running (docker compose --profile core up -d)
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.platform.logging.config import setup_logging

setup_logging("INFO")
logger = logging.getLogger(__name__)


async def create_admin_user() -> None:
    """Create the default admin user if it doesn't exist."""
    import os
    from app.platform.database.session import get_db, create_all_tables
    from app.gateway.auth.models import User
    from app.gateway.auth.jwt_handler import hash_password
    from sqlalchemy import select

    await create_all_tables()

    async with get_db() as db:
        email = os.getenv("ADMIN_EMAIL", "admin@fraudsystem.local")
        result = await db.execute(select(User).where(User.email == email))
        existing = result.scalar_one_or_none()
        if existing:
            logger.info("Admin user already exists")
            return

        admin = User(
            email=email,
            hashed_password=hash_password(os.getenv("ADMIN_PASSWORD", "AdminPassword123!")),
            full_name="System Administrator",
            role="admin",
        )
        db.add(admin)

    logger.info("✅ Admin user created", extra={"email": email})


async def seed_merchants(count: int = 200) -> None:
    """Generate synthetic merchant records."""
    from faker import Faker
    from app.platform.database.session import get_db
    from app.shared.models.merchant import Merchant

    fake = Faker("en_IN")

    merchant_categories = [
        ("GROCERY", "5411"), ("ELECTRONICS", "5734"), ("CLOTHING", "5651"),
        ("RESTAURANT", "5812"), ("FUEL", "5541"), ("HOTEL", "7011"),
        ("TRAVEL", "4722"), ("PHARMA", "5912"), ("JEWELLERY", "5944"),
        ("ONLINE_MARKETPLACE", "5999"),
    ]

    async with get_db() as db:
        for _ in range(count):
            category, mcc = fake.random_element(merchant_categories)
            risk_tier = fake.random_element(["LOW"] * 7 + ["MEDIUM"] * 2 + ["HIGH", "CRITICAL"])
            merchant = Merchant(
                name=fake.company(),
                category=category,
                mcc_code=mcc,
                country=fake.random_element(["India"] * 8 + ["UAE", "USA"]),
                risk_tier=risk_tier,
                is_blacklisted=fake.boolean(chance_of_getting_true=2),
                fraud_rate=fake.pyfloat(min_value=0.0, max_value=0.15, right_digits=4),
            )
            db.add(merchant)

    logger.info(f"✅ {count} merchants created")


async def seed_customers(count: int = 500) -> None:
    """Generate synthetic customer records with PII."""
    from faker import Faker
    from app.platform.database.session import get_db
    from app.shared.models.customer import Customer

    fake = Faker("en_IN")

    async with get_db() as db:
        for i in range(count):
            risk = fake.random_element(["LOW"] * 6 + ["MEDIUM"] * 3 + ["HIGH"])
            customer = Customer(
                name=fake.name(),
                email=fake.unique.email(),
                phone=f"+91{fake.numerify('##########')}",
                date_of_birth=fake.date_of_birth(minimum_age=21, maximum_age=70).isoformat(),
                pan=f"{''.join(fake.random_letters(length=5)).upper()}{fake.numerify('####')}{''.join(fake.random_letters(length=1)).upper()}",
                aadhaar=fake.numerify("#### #### ####"),
                address_line1=fake.street_address(),
                address_city=fake.city(),
                address_state=fake.state(),
                address_pincode=fake.postcode(),
                account_number=fake.numerify("############"),
                ifsc=f"{''.join(fake.random_letters(length=4)).upper()}0{fake.numerify('######')}",
                upi_id=f"{fake.user_name()}@upi",
                card_number=fake.credit_card_number(),
                risk_category=risk,
                occupation=fake.job(),
                income_band=fake.random_element(["<2.5L", "2.5L-5L", "5L-10L", "10L-25L", ">25L"]),
                previous_fraud_count=0 if risk == "LOW" else fake.random_int(0, 3),
                kyc_status=fake.random_element(["VERIFIED"] * 9 + ["PENDING"]),
            )
            db.add(customer)
            if i % 100 == 0:
                logger.info(f"  Customers: {i}/{count}")

    logger.info(f"✅ {count} customers created")


async def seed_blacklists() -> None:
    """Generate IP and merchant blacklist entries."""
    from faker import Faker
    from app.platform.database.session import get_db
    from app.shared.models.blacklist import Blacklist

    fake = Faker()

    entries = []
    for _ in range(100):
        entries.append(Blacklist(
            type="IP",
            value=fake.ipv4_public(),
            reason=fake.random_element(["Known fraud ring", "BotNet", "VPN exit node", "Prior chargeback"]),
            severity=fake.random_element(["HIGH", "CRITICAL"]),
            source="INTERNAL",
            is_active=True,
        ))

    async with get_db() as db:
        for entry in entries:
            db.add(entry)

    logger.info(f"✅ {len(entries)} blacklist entries created")


async def main() -> None:
    logger.info("Starting data seed...")

    await create_admin_user()
    await seed_merchants(count=200)
    await seed_customers(count=500)
    await seed_blacklists()

    logger.info("✅ All seed data created successfully.")
    print("\n✅ Database seeded. Run scripts/train.ps1 to train ML models.\n")


if __name__ == "__main__":
    asyncio.run(main())
