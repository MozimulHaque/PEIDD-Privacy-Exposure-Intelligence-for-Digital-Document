"""SQLAlchemy Core schema (works on SQLite for dev and PostgreSQL for deployment)."""
from sqlalchemy import (MetaData, Table, Column, Integer, String, DateTime, ForeignKey, UniqueConstraint,
                        CheckConstraint, Index, Boolean, Text, func, create_engine)

metadata = MetaData()

users = Table("users", metadata,
    Column("id", Integer, primary_key=True),
    Column("email", String(255), nullable=False, unique=True),
    Column("password_hash", String(255), nullable=False),
    Column("role", String(20), nullable=False, server_default="student"),
    Column("created_at", DateTime, server_default=func.now()),
    CheckConstraint("role in ('student','teacher','admin','auditor')", name="ck_role"))

classrooms = Table("classrooms", metadata,
    Column("id", Integer, primary_key=True), Column("code", String(20), nullable=False, unique=True),
    Column("n_rows", Integer, nullable=False), Column("n_cols", Integer, nullable=False))

students = Table("students", metadata,   # sensitive data kept apart from account metadata
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id"), unique=True),
    Column("student_code", String(20), nullable=False, unique=True),
    Column("full_name", String(120), nullable=False),
    Column("department", String(60), nullable=False))

seating_assignments = Table("seating_assignments", metadata,
    Column("id", Integer, primary_key=True),
    Column("classroom_id", Integer, ForeignKey("classrooms.id"), nullable=False),
    Column("student_id", Integer, ForeignKey("students.id"), nullable=False, unique=True),
    Column("seat_row", Integer, nullable=False), Column("seat_col", Integer, nullable=False),
    UniqueConstraint("classroom_id", "seat_row", "seat_col", name="uq_seat"))

teacher_classrooms = Table("teacher_classrooms", metadata,
    Column("teacher_user_id", Integer, ForeignKey("users.id"), primary_key=True),
    Column("classroom_id", Integer, ForeignKey("classrooms.id"), primary_key=True))

revoked_tokens = Table("revoked_tokens", metadata,
    Column("jti", String(64), primary_key=True), Column("expires_at", DateTime, nullable=False))

audit_logs = Table("audit_logs", metadata,   # hash-chained => tamper-evident; no raw PII stored
    Column("id", Integer, primary_key=True),
    Column("ts", DateTime, server_default=func.now()),
    Column("user_id", Integer), Column("action", String(60), nullable=False),
    Column("outcome", String(20), nullable=False), Column("detail", String(200)),
    Column("prev_hash", String(64)), Column("entry_hash", String(64), nullable=False))

security_events = Table("security_events", metadata,
    Column("id", Integer, primary_key=True), Column("ts", DateTime, server_default=func.now()),
    Column("user_id", Integer), Column("kind", String(40), nullable=False), Column("detail", String(200)))
Index("ix_audit_user", audit_logs.c.user_id)

documents = Table("documents", metadata,     # metadata only: raw document text is NOT stored
    Column("id", Integer, primary_key=True), Column("owner_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("filename_hash", String(64)), Column("created_at", DateTime, server_default=func.now()),
    Column("risk_score", Integer), Column("risk_level", String(20)), Column("anonymized", Boolean, server_default="0"))


def make_engine(url: str):
    return create_engine(url, pool_pre_ping=True, future=True)
