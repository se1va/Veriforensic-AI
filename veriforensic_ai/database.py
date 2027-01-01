"""
Enterprise SQLModel Persistence Layer for VeriForensic AI.

Uses pure SQLModel + SQLAlchemy engine management for zero deprecation warnings
and seamless portability between local SQLite and production PostgreSQL.
"""

import json
import os
from dataclasses import asdict
from typing import List, Optional

from sqlmodel import Field, Session, SQLModel, create_engine, select

from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import (
    AnalyzerResult,
    ForensicReport,
    MetadataBreakdown,
    VerdictCategory,
)

DATABASE_URL = f"sqlite:///{SETTINGS.BASE_DIR / 'reflex.db'}"
_EXT = os.getenv("DATABASE_URL", "").strip()
if _EXT:
    DATABASE_URL = _EXT.replace("postgres://", "postgresql://", 1).replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})

class ForensicScanRecord(SQLModel, table=True):
    """Persistent database table storing completed image forensic audits."""

    __tablename__ = "forensic_scans"

    id: Optional[int] = Field(default=None, primary_key=True)
    scan_id: str = Field(index=True, unique=True)
    original_filename: str
    sha256_hash: str = Field(index=True)
    file_size_kb: float
    created_at_utc: str

    verdict: str
    overall_fake_score: float
    executive_summary: str
    total_processing_ms: float

    original_web_path: str
    gradcam_web_path: str
    ela_web_path: str
    fft_web_path: str
    noise_web_path: str

    report_payload_json: str

def init_database() -> None:
    """Create all database tables idempotently if they do not exist."""
    SQLModel.metadata.create_all(engine)
    try:
        with engine.connect() as _conn:
            _conn.exec_driver_sql("ALTER TABLE customer_reviews ADD COLUMN admin_reply VARCHAR DEFAULT ''")
            _conn.commit()
    except Exception:
        pass

class ForensicRepository:
    """Data access layer encapsulating all database queries for forensic scans."""

    @staticmethod
    def save_report(report: ForensicReport) -> None:
        """Persist a completed ForensicReport into the database."""
        init_database()
        payload = json.dumps(asdict(report), default=str)

        with Session(engine) as session:
            existing = session.exec(
                select(ForensicScanRecord).where(
                    ForensicScanRecord.scan_id == report.scan_id
                )
            ).first()
            if existing:
                return

            record = ForensicScanRecord(
                scan_id=report.scan_id,
                original_filename=report.original_filename,
                sha256_hash=report.sha256_hash,
                file_size_kb=report.file_size_kb,
                created_at_utc=report.created_at_utc,
                verdict=report.verdict.value,
                overall_fake_score=report.overall_fake_score,
                executive_summary=report.executive_summary,
                total_processing_ms=report.total_processing_ms,
                original_web_path=report.original_web_path,
                gradcam_web_path=report.gradcam_web_path,
                ela_web_path=report.ela_web_path,
                fft_web_path=report.fft_web_path,
                noise_web_path=report.noise_web_path,
                report_payload_json=payload,
            )
            session.add(record)
            session.commit()

    @staticmethod
    def get_recent_scans(limit: int = 12) -> List[ForensicScanRecord]:
        """Retrieve the most recent forensic audits ordered newest first."""
        R = ForensicScanRecord
        init_database()
        q = select(R.scan_id, R.original_filename, R.sha256_hash, R.verdict, R.overall_fake_score, R.created_at_utc)
        with Session(engine) as session:
            return list(session.exec(q.order_by(R.id.desc()).limit(limit)).all())

    @staticmethod
    def _summaries(where) -> list:
        init_database()
        R = ForensicScanRecord
        q = select(R.scan_id, R.original_filename, R.sha256_hash, R.verdict, R.overall_fake_score, R.created_at_utc)
        with Session(engine) as session:
            return list(session.exec(q.where(where).order_by(R.id.desc()).limit(30)).all())

    @staticmethod
    def get_by_ids(ids: list) -> list:
        if not ids:
            return []
        return ForensicRepository._summaries(ForensicScanRecord.scan_id.in_(ids))

    @staticmethod
    def find_exact(q: str) -> list:
        if len(q) not in (12, 64):
            return []
        col = ForensicScanRecord.scan_id if len(q) == 12 else ForensicScanRecord.sha256_hash
        return ForensicRepository._summaries(col == q)

    @staticmethod
    def get_report_by_scan_id(scan_id: str) -> Optional[ForensicReport]:
        """Reconstruct a full ForensicReport dataclass from a stored scan_id."""
        init_database()
        with Session(engine) as session:
            record = session.exec(
                select(ForensicScanRecord).where(
                    ForensicScanRecord.scan_id == scan_id
                )
            ).first()

            if not record:
                return None

            raw = json.loads(record.report_payload_json)
            return ForensicReport(
                scan_id=raw["scan_id"],
                original_filename=raw["original_filename"],
                sha256_hash=raw["sha256_hash"],
                file_size_kb=raw["file_size_kb"],
                created_at_utc=raw["created_at_utc"],
                verdict=VerdictCategory(raw["verdict"]),
                overall_fake_score=raw["overall_fake_score"],
                executive_summary=raw["executive_summary"],
                total_processing_ms=raw["total_processing_ms"],
                original_web_path=raw["original_web_path"],
                gradcam_web_path=raw["gradcam_web_path"],
                ela_web_path=raw["ela_web_path"],
                fft_web_path=raw["fft_web_path"],
                noise_web_path=raw["noise_web_path"],
                marked_web_path=raw.get("marked_web_path", ""),
                ai_result=AnalyzerResult(**raw["ai_result"]) if raw.get("ai_result") else None,
                gradcam_result=AnalyzerResult(**raw["gradcam_result"]) if raw.get("gradcam_result") else None,
                ela_result=AnalyzerResult(**raw["ela_result"]) if raw.get("ela_result") else None,
                fft_result=AnalyzerResult(**raw["fft_result"]) if raw.get("fft_result") else None,
                noise_result=AnalyzerResult(**raw["noise_result"]) if raw.get("noise_result") else None,
                metadata_result=AnalyzerResult(**raw["metadata_result"]) if raw.get("metadata_result") else None,
                metadata_details=MetadataBreakdown(**raw["metadata_details"]) if raw.get("metadata_details") else None,
            )

class CustomerReviewRecord(SQLModel, table=True):
    """Persistent database table storing public user reviews & feedback."""

    __tablename__ = "customer_reviews"

    id: Optional[int] = Field(default=None, primary_key=True)
    reviewer_name: str
    rating: int = Field(default=5)
    comment: str
    created_at_utc: str
    admin_reply: str = Field(default="")

class AdminRepository:
    """Privileged data operations for the Admin Control Center."""

    @staticmethod
    def add_review(name: str, rating: int, comment: str, timestamp: str) -> None:
        init_database()
        with Session(engine) as session:
            session.add(CustomerReviewRecord(reviewer_name=name, rating=rating, comment=comment, created_at_utc=timestamp))
            session.commit()

    @staticmethod
    def get_all_reviews(limit: int = 30) -> List[CustomerReviewRecord]:
        init_database()
        with Session(engine) as session:
            return list(session.exec(select(CustomerReviewRecord).order_by(CustomerReviewRecord.id.desc()).limit(limit)).all())

    @staticmethod
    def reply_review(review_id: int, reply_text: str) -> None:
        init_database()
        with Session(engine) as session:
            rec = session.exec(select(CustomerReviewRecord).where(CustomerReviewRecord.id == review_id)).first()
            if rec:
                rec.admin_reply = reply_text
                session.add(rec)
                session.commit()

    @staticmethod
    def delete_review(review_id: int) -> None:
        init_database()
        with Session(engine) as session:
            rec = session.exec(select(CustomerReviewRecord).where(CustomerReviewRecord.id == review_id)).first()
            if rec:
                session.delete(rec)
                session.commit()

    @staticmethod
    def delete_scan(scan_id: str) -> None:
        init_database()
        with Session(engine) as session:
            rec = session.exec(select(ForensicScanRecord).where(ForensicScanRecord.scan_id == scan_id)).first()
            if rec:
                session.delete(rec)
                session.commit()

    @staticmethod
    def get_metrics() -> dict:
        init_database()
        with Session(engine) as session:
            verdicts = list(session.exec(select(ForensicScanRecord.verdict)).all())
            reviews = list(session.exec(select(CustomerReviewRecord)).all())
            fake_cnt = sum(1 for v in verdicts if "FAKE" in v)
            real_cnt = sum(1 for v in verdicts if "REAL" in v)
            return {
                "total_scans": len(verdicts),
                "fake_scans": fake_cnt,
                "real_scans": real_cnt,
                "total_reviews": len(reviews),
            }

class AdminCredentialRecord(SQLModel, table=True):
    """Stores salted PBKDF2-SHA256 admin credentials so passwords can be changed via UI."""

    __tablename__ = "admin_credentials"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True)
    password_salt: str
    password_hash: str

_ENV_SYNCED = False

def get_or_create_admin_account() -> AdminCredentialRecord:
    """Ensure the primary admin account (Anamaht) exists in the database."""
    from veriforensic_ai.admin_security import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, hash_password

    global _ENV_SYNCED
    init_database()
    with Session(engine) as session:
        existing = session.exec(select(AdminCredentialRecord)).first()
        if existing:
            if not _ENV_SYNCED and os.getenv("ADMIN_PASSWORD"):
                existing.username = DEFAULT_ADMIN_USERNAME
                existing.password_salt, existing.password_hash = hash_password(DEFAULT_ADMIN_PASSWORD)
                session.add(existing)
                session.commit()
                session.refresh(existing)
            _ENV_SYNCED = True
            return existing
        salt_hex, hash_hex = hash_password(DEFAULT_ADMIN_PASSWORD)
        admin = AdminCredentialRecord(username=DEFAULT_ADMIN_USERNAME, password_salt=salt_hex, password_hash=hash_hex)
        session.add(admin)
        session.commit()
        session.refresh(admin)
        return admin

def update_admin_password_in_db(new_password: str) -> None:
    """Rotate the stored admin password hash with a fresh cryptographic salt."""
    from veriforensic_ai.admin_security import hash_password

    admin = get_or_create_admin_account()
    new_salt, new_hash = hash_password(new_password)
    with Session(engine) as session:
        rec = session.exec(select(AdminCredentialRecord).where(AdminCredentialRecord.id == admin.id)).first()
        if rec:
            rec.password_salt = new_salt
            rec.password_hash = new_hash
            session.add(rec)
            session.commit()
