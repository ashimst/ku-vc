"""SQLAlchemy models for the KU tables (schema: infra/config/ku_tables.sql).

Postgres is reachable only on the internal Docker network, so this module is used by
the containerised apps (admin portal, verifier pages), not by the host-side CLI/tests.
"""
from contextlib import contextmanager
from datetime import date, datetime

from sqlalchemy import (BigInteger, Boolean, Date, DateTime, ForeignKey, Integer, String,
                        Text, create_engine, func)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from . import config

SCHEMA = "certify"


class Base(DeclarativeBase):
    pass


class Student(Base):
    __tablename__ = "ku_students"
    __table_args__ = {"schema": SCHEMA}
    student_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(128))
    date_of_birth: Mapped[date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(String(16))
    school: Mapped[str] = mapped_column(String(128))
    programme: Mapped[str] = mapped_column(String(128))
    enrolment_year: Mapped[int] = mapped_column(Integer)
    valid_until: Mapped[date] = mapped_column(Date)
    photo: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    cr_dtimes: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    upd_dtimes: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    health: Mapped["HealthCard | None"] = relationship(back_populates="student", uselist=False,
                                                       cascade="all, delete-orphan")
    credentials: Mapped[list["IssuedCredential"]] = relationship(
        back_populates="student", cascade="all, delete-orphan",
        order_by="desc(IssuedCredential.issued_at)")

    @property
    def is_expired(self) -> bool:
        return self.valid_until < date.today()


class HealthCard(Base):
    __tablename__ = "ku_health_cards"
    __table_args__ = {"schema": SCHEMA}
    student_id: Mapped[str] = mapped_column(ForeignKey(f"{SCHEMA}.ku_students.student_id"), primary_key=True)
    blood_group: Mapped[str] = mapped_column(String(8), default="")
    allergies: Mapped[str] = mapped_column(Text, default="")
    vaccinations: Mapped[str] = mapped_column(Text, default="")
    fitness_for_sports: Mapped[str] = mapped_column(String(16), default="fit")
    last_checkup_date: Mapped[date | None] = mapped_column(Date)
    issuing_clinic: Mapped[str] = mapped_column(String(128), default="")
    cr_dtimes: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    upd_dtimes: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    student: Mapped[Student] = relationship(back_populates="health")


class IssuedCredential(Base):
    __tablename__ = "ku_issued_credentials"
    __table_args__ = {"schema": SCHEMA}
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    credential_id: Mapped[str] = mapped_column(String(255), unique=True)
    student_id: Mapped[str] = mapped_column(ForeignKey(f"{SCHEMA}.ku_students.student_id"))
    credential_type: Mapped[str] = mapped_column(String(64))
    status_list_credential: Mapped[str | None] = mapped_column(String(512))
    status_list_index: Mapped[int | None] = mapped_column(BigInteger)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    valid_until: Mapped[str | None] = mapped_column(String(40))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_reason: Mapped[str | None] = mapped_column(String(256))
    vc_json: Mapped[dict] = mapped_column(JSONB)
    student: Mapped[Student] = relationship(back_populates="credentials")


class Setting(Base):
    __tablename__ = "ku_settings"
    __table_args__ = {"schema": SCHEMA}
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))


class LedgerEntry(Base):
    """Inji Certify's own register of every credential it issued (read-only here).

    Filled by Certify for every channel: the Admin Portal, the KU student wallet and MOSIP
    Inji Web. `indexed_attributes` holds the claims named in mosip.certify.indexed-mappings
    (student_id, school); `credential_status_details` holds the status-list slot.
    """
    __tablename__ = "ledger"
    __table_args__ = {"schema": SCHEMA}
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    credential_id: Mapped[str | None] = mapped_column(String(255))
    issuer_id: Mapped[str] = mapped_column(String(255))
    issuance_date: Mapped[datetime] = mapped_column(DateTime)
    expiration_date: Mapped[datetime | None] = mapped_column(DateTime)
    credential_type: Mapped[str] = mapped_column(String(100))
    indexed_attributes: Mapped[dict | None] = mapped_column(JSONB)
    credential_status_details: Mapped[list] = mapped_column(JSONB)

    @property
    def student_id(self) -> str:
        return (self.indexed_attributes or {}).get("student_id", "")

    @property
    def ku_type(self) -> str:
        return next((t for t in self.credential_type.split(",") if t != "VerifiableCredential"), self.credential_type)

    @property
    def status_slot(self) -> tuple[str, int] | None:
        d = next((x for x in self.credential_status_details or [] if x.get("status_purpose") == "revocation"), None)
        return (d["status_list_credential_id"], int(d["status_list_index"])) if d else None


class StatusTransaction(Base):
    """Inji Certify's queue of status changes (revocations); read-only here."""
    __tablename__ = "credential_status_transaction"
    __table_args__ = {"schema": SCHEMA}
    transaction_log_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status_purpose: Mapped[str | None] = mapped_column(String(100))
    status_value: Mapped[bool | None] = mapped_column(Boolean)
    status_list_credential_id: Mapped[str | None] = mapped_column(String(255))
    status_list_index: Mapped[int | None] = mapped_column(BigInteger)
    cr_dtimes: Mapped[datetime] = mapped_column(DateTime)
    processed_dtimes: Mapped[datetime | None] = mapped_column(DateTime)
    is_processed: Mapped[bool] = mapped_column(Boolean)


_engine = None
_Session = None


def engine():
    global _engine, _Session
    if _engine is None:
        _engine = create_engine(config.DATABASE_URL, pool_pre_ping=True, pool_size=5)
        _Session = sessionmaker(_engine, expire_on_commit=False)
    return _engine


@contextmanager
def session():
    engine()
    s = _Session()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
