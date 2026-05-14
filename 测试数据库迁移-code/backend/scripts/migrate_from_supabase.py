import asyncio
import os
import sys
import hashlib
import binascii
import uuid
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

sys.path.insert(0, str(Path(__file__).parent.parent))

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://resumai:resumai123@localhost:5432/resumai")

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

TABLES = [
    "jobs",
    "hrs",
    "user_roles",
    "job_interviewers",
    "hr_interviewers",
    "candidates",
    "interviews",
    "announcements",
    "announcement_reads",
    "talent_pool",
]

def get_supabase_client():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in .env")
        sys.exit(1)
    from supabase import create_client, Client
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

def _hash_password(password: str, salt=None):
    if salt is None:
        salt = os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return binascii.hexlify(pwd_hash).decode("utf-8"), binascii.hexlify(salt).decode("utf-8")

async def migrate_table(session: AsyncSession, table_name: str, data: list):
    if not data:
        print(f"  Table {table_name}: no data to migrate")
        return 0

    columns = list(data[0].keys())

    for row in data:
        if table_name == "user_roles":
            if "password_hash" not in row or not row.get("password_hash"):
                random_password = os.urandom(16).hex()
                password_hash, password_salt = _hash_password(random_password)
                row["password_hash"] = password_hash
                row["password_salt"] = password_salt

        cols = ", ".join(columns)
        placeholders = ", ".join([f":{col}" for col in columns])
        insert_sql = text(f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders}) ON CONFLICT DO NOTHING")

        params = {}
        for col in columns:
            val = row.get(col)
            if isinstance(val, dict) or isinstance(val, list):
                import json
                val = json.dumps(val, ensure_ascii=False)
            params[col] = val

        await session.execute(insert_sql, params)

    await session.commit()
    print(f"  Table {table_name}: migrated {len(data)} rows")
    return len(data)

async def run_migration():
    print("=" * 60)
    print("Supabase → PostgreSQL Data Migration")
    print("=" * 60)

    supabase = get_supabase_client()

    async with AsyncSessionLocal() as session:
        total_migrated = 0

        for table_name in TABLES:
            print(f"\nMigrating table: {table_name}")
            try:
                response = supabase.table(table_name).select("*").execute()
                data = response.data or []
                count = await migrate_table(session, table_name, data)
                total_migrated += count
            except Exception as e:
                print(f"  ERROR migrating {table_name}: {e}")
                continue

        print(f"\n{'=' * 60}")
        print(f"Migration complete! Total rows migrated: {total_migrated}")
        print(f"{'=' * 60}")

        if total_migrated > 0:
            print("\nIMPORTANT NOTES:")
            print("1. User passwords have been reset to random values.")
            print("   Use the admin panel to reset passwords for each user.")
            print("2. Resume files with 'supabase://' paths need to be")
            print("   re-uploaded to MinIO. Use the storage migration tool.")

    await engine.dispose()

async def migrate_storage_paths():
    print("=" * 60)
    print("Storage Path Migration Tool")
    print("=" * 60)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("SELECT id, resume_path FROM candidates WHERE resume_path LIKE 'supabase://%'")
        )
        rows = result.fetchall()

        if not rows:
            print("No supabase:// paths found in candidates table.")
            return

        print(f"Found {len(rows)} candidates with supabase:// paths:")
        for row in rows:
            print(f"  Candidate ID={row[0]}: {row[1]}")

        print("\nThese paths need to be manually updated after re-uploading")
        print("resume files to MinIO. The new path format is: minio://<filename>")

    await engine.dispose()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--storage":
        asyncio.run(migrate_storage_paths())
    else:
        asyncio.run(run_migration())
