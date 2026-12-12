from fastapi import Depends, FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import Base, SessionLocal, engine, get_db
from app.models import CollectionRecord
from app.services.metrics_service import calculate_dashboard_metrics
from sample_data.seed import seed_sample_data

app = FastAPI(title="ResolveAI Sandbox Collection App", version="1.0.0")

Base.metadata.create_all(bind=engine)
with SessionLocal() as _db:
    seed_sample_data(_db)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "sandbox_app"}


@app.get("/api/dashboard/metrics")
def get_dashboard_metrics(db: Session = Depends(get_db)):
    return calculate_dashboard_metrics(db)


@app.get("/api/collections")
def list_collections(db: Session = Depends(get_db)):
    rows = db.scalars(select(CollectionRecord).order_by(CollectionRecord.id.asc())).all()
    return [
        {
            "id": r.id,
            "agent_name": r.agent_name,
            "customer_name": r.customer_name,
            "amount": r.amount,
            "status": r.status,
            "collection_date": r.collection_date,
        }
        for r in rows
    ]
