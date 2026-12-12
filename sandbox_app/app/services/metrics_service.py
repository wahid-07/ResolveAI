import logging
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import CollectionRecord

LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "app.log"

logger = logging.getLogger("sandbox_app.metrics")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    logger.addHandler(handler)


def calculate_dashboard_metrics(db: Session) -> dict:
    """Compute collection dashboard metrics from collection_records."""
    records = db.scalars(select(CollectionRecord)).all()

    # INTENTIONAL BUG: filters out 'pending' instead of filtering strictly for 'collected',
    # causing 'cancelled' records (amount=2000.0) to be summed into total_collected.
    collected_records = [r for r in records if r.status != "pending"]
    pending_records = [r for r in records if r.status == "pending"]

    total_collected = round(sum(r.amount for r in collected_records), 2)
    pending_amount = round(sum(r.amount for r in pending_records), 2)
    denominator = total_collected + pending_amount
    recovery_percentage = (
        round((total_collected / denominator) * 100, 2) if denominator > 0 else 0.0
    )

    cancelled_included = [r for r in collected_records if r.status == "cancelled"]
    if cancelled_included:
        logger.warning(
            "Aggregation mismatch: total_collected=%.2f includes %d cancelled record(s)",
            total_collected,
            len(cancelled_included),
        )
    else:
        logger.info(
            "Computed dashboard metrics: total_collected=%.2f pending_amount=%.2f",
            total_collected,
            pending_amount,
        )

    return {
        "total_collected": total_collected,
        "pending_amount": pending_amount,
        "recovery_percentage": recovery_percentage,
        "record_count": len(records),
    }
