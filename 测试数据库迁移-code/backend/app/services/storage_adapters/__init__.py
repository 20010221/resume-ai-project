from app.services.storage_adapters.base import StorageAdapter
from app.services.storage_adapters.supabase_adapter import SupabaseStorageAdapter
from app.services.storage_adapters.local_adapter import LocalStorageAdapter
from app.services.storage_adapters.company_adapter import CompanyResumeAdapter

__all__ = [
    "StorageAdapter",
    "SupabaseStorageAdapter",
    "LocalStorageAdapter",
    "CompanyResumeAdapter",
]
