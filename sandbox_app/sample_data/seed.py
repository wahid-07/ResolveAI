from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import CollectionRecord

SAMPLE_RECORDS = [
    {
        "agent_name": "Rohan Verma",
        "customer_name": "Customer A",
        "amount": 4500.0,
        "status": "collected",
        "collection_date": "2026-12-01",
    },
    {
        "agent_name": "Priya Nair",
        "customer_name": "Customer B",
        "amount": 3500.0,
        "status": "collected",
        "collection_date": "2026-12-02",
    },
    {
        "agent_name": "Rohan Verma",
        "customer_name": "Customer C",
        "amount": 2000.0,
        "status": "collected",
        "collection_date": "2026-12-03",
    },
    {
        "agent_name": "Aman Gupta",
        "customer_name": "Customer D",
        "amount": 1500.0,
        "status": "pending",
        "collection_date": "2026-12-04",
    },
    {
        "agent_name": "Priya Nair",
        "customer_name": "Customer E",
        "amount": 2500.0,
        "status": "pending",
        "collection_date": "2026-12-05",
    },
    {
        "agent_name": "Aman Gupta",
        "customer_name": "Customer F",
        "amount": 2000.0,
        "status": "cancelled",
        "collection_date": "2026-12-06",
    },
]


def seed_sample_data(db: Session) -> None:
    existing = db.scalars(select(CollectionRecord)).first()
    if existing is not None:
        return
    for item in SAMPLE_RECORDS:
        db.add(CollectionRecord(**item))
    db.commit()
