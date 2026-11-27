"""The verifier desks' own anonymous log, in the verifier's OWN database (ku_verifier).

The verifier is a different organisation from the issuer, so it has its own database and
login (infra/config/06_ku_verifier_db.sh) and no access to KU's tables. Each row holds only
time, desk, credential type, result and duration: no student identifiers, no claims.
Apache 2.0 License.
"""
import logging
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import BigInteger, DateTime, Integer, String, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

log = logging.getLogger("verifier-logbook")
DATABASE_URL = os.environ.get(
    "KUVC_VERIFIER_DATABASE_URL", "postgresql+psycopg2://ku_verifier:ku_verifier_local@database:5432/ku_verifier")


class Base(DeclarativeBase):
    pass


class VerifyLog(Base):
    __tablename__ = "verify_logs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column("timestamp", DateTime(timezone=True), server_default=func.now())
    credential_type: Mapped[str] = mapped_column(String(64))
    page: Mapped[str] = mapped_column(String(32))
    result: Mapped[str] = mapped_column(String(32))
    duration_ms: Mapped[int] = mapped_column(Integer)


_Session = None


def _session():
    global _Session
    if _Session is None:
        _Session = sessionmaker(create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5), expire_on_commit=False)
    return _Session()


def record(page: str, credential_type: str, result: str, duration_ms: int) -> None:
    """Never blocks a verification if the database is unavailable."""
    try:
        with _session() as s:
            s.add(VerifyLog(credential_type=credential_type, page=page, result=result, duration_ms=duration_ms))
            s.commit()
    except Exception as e:  # noqa: BLE001
        log.warning("verify_logs write failed: %s", e)


def stats(days: int = 7) -> dict:
    """Anonymous aggregate statistics, published for the issuer's dashboard."""
    with _session() as s:
        by_page_result = s.execute(select(VerifyLog.page, VerifyLog.result, func.count(),
                                          func.avg(VerifyLog.duration_ms))
                                   .group_by(VerifyLog.page, VerifyLog.result)).all()
        since = (datetime.now(timezone.utc) - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0)
        per_day = s.execute(select(func.date(VerifyLog.timestamp), func.count())
                            .where(VerifyLog.timestamp >= since)
                            .group_by(func.date(VerifyLog.timestamp))).all()
        recent = s.scalars(select(VerifyLog).order_by(VerifyLog.timestamp.desc()).limit(10)).all()
    day_counts = defaultdict(int, {str(d): n for d, n in per_day})
    return {
        "by_page_result": [{"page": p, "result": r, "count": n, "avg_ms": round(float(a or 0))}
                           for p, r, n, a in by_page_result],
        "per_day": [{"date": str(date.today() - timedelta(days=i)),
                     "count": day_counts[str(date.today() - timedelta(days=i))]} for i in range(days - 1, -1, -1)],
        "recent": [{"timestamp": r.timestamp.isoformat(), "page": r.page, "credential_type": r.credential_type,
                    "result": r.result, "duration_ms": r.duration_ms} for r in recent],
    }
