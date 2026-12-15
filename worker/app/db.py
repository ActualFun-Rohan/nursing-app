from supabase import create_client, Client
from app.config import settings

_supabase_admin: Client | None = None


def get_supabase_admin() -> Client:
    global _supabase_admin
    if _supabase_admin is None:
        # supabase-py 2.x supports both legacy JWT (eyJ...) and new sb_secret_* keys.
        # Normalize stray whitespace/quotes that can sneak into env values.
        _supabase_admin = create_client(
            settings.normalized_supabase_url,
            settings.normalized_service_role_key,
        )
        import structlog as _sl
        _sl.get_logger().info(
            "supabase_client_initialized",
            url=settings.normalized_supabase_url,
            key_prefix=settings.normalized_service_role_key[:12],
            key_len=len(settings.normalized_service_role_key),
        )
    return _supabase_admin