import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

supabase = None
_init_error = None

if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY and "[YOUR-PASSWORD]" not in SUPABASE_SERVICE_ROLE_KEY and SUPABASE_SERVICE_ROLE_KEY.startswith("eyJ"):
    try:
        from supabase import create_client, Client
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
        print("Supabase client initialized successfully")
    except Exception as e:
        print(f"Failed to initialize Supabase client: {str(e)}")
        _init_error = str(e)
else:
    if not SUPABASE_URL:
        _init_error = "SUPABASE_URL not found in environment variables"
        print(f"Warning: {_init_error}")
    if not SUPABASE_SERVICE_ROLE_KEY:
        _init_error = "SUPABASE_SERVICE_ROLE_KEY not found in environment variables"
        print(f"Warning: {_init_error}")
    if "[YOUR-PASSWORD]" in (SUPABASE_SERVICE_ROLE_KEY or ""):
        _init_error = "SUPABASE_SERVICE_ROLE_KEY appears to be a placeholder"
        print(f"Warning: {_init_error}")

def get_supabase():
    if not supabase:
        error_msg = _init_error or "Supabase client not initialized"
        raise Exception(error_msg)
    return supabase

def ensure_storage_bucket(bucket_name="resumes"):
    if not supabase:
        print("Warning: Cannot ensure storage bucket - Supabase client not initialized")
        return False
    try:
        buckets = supabase.storage.list_buckets()
        bucket_names = [b.name for b in buckets]
        if bucket_name not in bucket_names:
            supabase.storage.create_bucket(bucket_name, options={"public": True})
            print(f"Created storage bucket: {bucket_name}")
        else:
            print(f"Storage bucket '{bucket_name}' already exists")
        return True
    except Exception as e:
        print(f"Warning: Failed to ensure storage bucket: {e}")
        return False

def init_db():
    if supabase:
        print("Database initialization skipped - using Supabase")
        ensure_storage_bucket("resumes")
    else:
        print("Warning: Database not initialized - Supabase client is not available")
