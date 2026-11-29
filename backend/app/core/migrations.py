"""
Database Schema Migration Helper
================================
Safely inspects existing SQLite/Postgres tables and adds new columns if they do not exist yet.
Ensures zero data loss and seamless backward compatibility for existing databases and seed records.
"""

from sqlalchemy import inspect, text
from app.core.database import engine

def run_migrations():
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()

    with engine.connect() as conn:
        # 1. Farmers table columns
        if "farmers" in existing_tables:
            farmer_cols = [c["name"] for c in inspector.get_columns("farmers")]
            
            if "preferred_language" not in farmer_cols:
                conn.execute(text("ALTER TABLE farmers ADD COLUMN preferred_language VARCHAR(20) DEFAULT 'hi'"))
            if "aadhaar_last4" not in farmer_cols:
                conn.execute(text("ALTER TABLE farmers ADD COLUMN aadhaar_last4 VARCHAR(4) DEFAULT NULL"))
            if "pan_masked" not in farmer_cols:
                conn.execute(text("ALTER TABLE farmers ADD COLUMN pan_masked VARCHAR(10) DEFAULT NULL"))
            if "aadhaar_status" not in farmer_cols:
                conn.execute(text("ALTER TABLE farmers ADD COLUMN aadhaar_status VARCHAR(30) DEFAULT 'not_verified'"))
            if "pan_status" not in farmer_cols:
                conn.execute(text("ALTER TABLE farmers ADD COLUMN pan_status VARCHAR(30) DEFAULT 'not_verified'"))
            conn.commit()

        # 2. Loans table columns
        if "loans" in existing_tables:
            loan_cols = [c["name"] for c in inspector.get_columns("loans")]
            if "land_parcel_id" not in loan_cols:
                conn.execute(text("ALTER TABLE loans ADD COLUMN land_parcel_id INTEGER DEFAULT NULL"))
            if "bank_account_id" not in loan_cols:
                conn.execute(text("ALTER TABLE loans ADD COLUMN bank_account_id INTEGER DEFAULT NULL"))
            conn.commit()

        # 3. MSP records table columns
        if "msp_records" in existing_tables:
            msp_cols = [c["name"] for c in inspector.get_columns("msp_records")]
            if "land_parcel_id" not in msp_cols:
                conn.execute(text("ALTER TABLE msp_records ADD COLUMN land_parcel_id INTEGER DEFAULT NULL"))
            if "bank_account_id" not in msp_cols:
                conn.execute(text("ALTER TABLE msp_records ADD COLUMN bank_account_id INTEGER DEFAULT NULL"))
            conn.commit()

        # 4. Insurance records table columns
        if "insurance_records" in existing_tables:
            ins_cols = [c["name"] for c in inspector.get_columns("insurance_records")]
            if "land_parcel_id" not in ins_cols:
                conn.execute(text("ALTER TABLE insurance_records ADD COLUMN land_parcel_id INTEGER DEFAULT NULL"))
            if "bank_account_id" not in ins_cols:
                conn.execute(text("ALTER TABLE insurance_records ADD COLUMN bank_account_id INTEGER DEFAULT NULL"))
            conn.commit()

        # 5. Grievances table columns
        if "grievances" in existing_tables:
            grv_cols = [c["name"] for c in inspector.get_columns("grievances")]
            if "bank_name" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN bank_name VARCHAR(100) DEFAULT 'Unassigned'"))
            if "bank_id" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN bank_id VARCHAR(50) DEFAULT NULL"))
            if "record_type" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN record_type VARCHAR(50) DEFAULT NULL"))
            if "record_ref" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN record_ref VARCHAR(50) DEFAULT NULL"))
            if "account_last4" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN account_last4 VARCHAR(10) DEFAULT NULL"))
            if "difference_amount" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN difference_amount FLOAT DEFAULT 0.0"))
            if "category" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN category VARCHAR(100) DEFAULT 'Loan Discrepancy'"))
            if "timeline" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN timeline JSON DEFAULT '[]'"))
            if "updated_at" not in grv_cols:
                conn.execute(text("ALTER TABLE grievances ADD COLUMN updated_at TIMESTAMP DEFAULT NULL"))
            conn.commit()

        # 6. Reports table columns
        if "reports" in existing_tables:
            rep_cols = [c["name"] for c in inspector.get_columns("reports")]
            if "record_type" not in rep_cols:
                conn.execute(text("ALTER TABLE reports ADD COLUMN record_type VARCHAR(50) DEFAULT NULL"))
            if "record_ref" not in rep_cols:
                conn.execute(text("ALTER TABLE reports ADD COLUMN record_ref VARCHAR(50) DEFAULT NULL"))
            conn.commit()

        # 7. Users table columns (Auth extension)
        if "users" in existing_tables:
            user_cols = [c["name"] for c in inspector.get_columns("users")]
            if "full_name" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN full_name VARCHAR(100) DEFAULT ''"))
            if "mobile" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN mobile VARCHAR(20) DEFAULT NULL"))
            if "bank_id" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN bank_id VARCHAR(100) DEFAULT NULL"))
            if "preferred_language" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN preferred_language VARCHAR(20) DEFAULT 'hi'"))
            if "is_active" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1"))
            if "is_demo" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN is_demo BOOLEAN DEFAULT 0"))
            if "mobile_verified_at" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN mobile_verified_at TIMESTAMP DEFAULT NULL"))
            if "email_verified_at" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN email_verified_at TIMESTAMP DEFAULT NULL"))
            if "failed_login_count" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN failed_login_count INTEGER DEFAULT 0"))
            if "locked_until" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN locked_until TIMESTAMP DEFAULT NULL"))
            if "last_login_at" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN last_login_at TIMESTAMP DEFAULT NULL"))
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_mobile ON users (mobile)"))
            conn.commit()
