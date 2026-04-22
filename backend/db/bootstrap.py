from __future__ import annotations

from sqlalchemy.orm import Session

from backend.db.models import BusinessRule
from backend.db.session import Base, SessionLocal, engine


DEFAULT_RULES = [
    {
        "name": "revenue",
        "description": "Revenue equals quantity multiplied by price when explicit revenue columns are absent.",
        "sql_expression": "quantity * price",
        "synonyms": ["sales", "turnover", "gmv"],
    },
    {
        "name": "profit",
        "description": "Profit is revenue minus cost.",
        "sql_expression": "(quantity * price) - cost",
        "synonyms": ["margin", "earnings"],
    },
]


def seed_defaults(db: Session) -> None:
    existing_rules = {rule.name for rule in db.query(BusinessRule).all()}
    for rule_data in DEFAULT_RULES:
        if rule_data["name"] not in existing_rules:
            db.add(BusinessRule(**rule_data))

    db.commit()


def bootstrap_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_defaults(db)
