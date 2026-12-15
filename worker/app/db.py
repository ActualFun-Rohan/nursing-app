"""
Supabase admin client for the worker.

Supports two credential styles:
1. Legacy service_role JWT (eyJ...) — passed directly.
2. New secret key (sb_secret_...) — mint a service_role JWT using
   SUPABASE_JWT_SECRET (HS256), since supabase-py historically rejected
   sb_secret_* keys even though Supabase REST accepts them.

The minted JWT carries role=service_role and is accepted by PostgREST as
a bearer/apikey credential, bypassing RLS (service role).
"""
import time
from typing import Any

import jwt as pyjose
import structlog
from supabase import create_client, Client

from app.config import settings

logger = structlog.get_logger()

_supabase_admin: Client | None = None


def _is_legacy_jwt(key: str) -> bool:
    return key.startswith("eyJ")


def _mint_service_role_jwt(jwt_secret: str, role: str = "service_role") -> str:
    """Mint an HS256 service_role JWT signed with the project JWT secret."""
    now = int(time.time())
    project_ref = settings.SUPABASE_URL.split("//")[1].split(".")[0]
    payload = {
        "iss": "supabase",
        "ref": project_ref,
        "role": role,
        "aud": "authenticated",
        "iat": now,
        "exp": now + 3600,
        "session_role": role,
    }
    token: str = pyjose.encode(
        payload,
        jwt_secret,
        algorithm="HS256",
        headers={"alg": "HS256", "typ": "JWT"},
    )
    return token if isinstance(token, str) else token.decode("utf-8")


def get_supabase_admin() -> Client:
    global _supabase_admin
    if _supabase_admin is None:
        key = settings.normalized_service_role_key
        url = settings.normalized_supabase_url
        if not key:
            raise ValueError("SUPABASE_SERVICE_ROLE_KEY is empty")

        if _is_legacy_jwt(key):
            auth_key = key
            mode = "legacy_jwt"
        else:
            jwt_secret = settings.SUPABASE_JWT_SECRET.strip().strip('"').strip("'")
            if not jwt_secret:
                raise ValueError(
                    "SUPABASE_JWT_SECRET is empty but a non-JWT (sb_secret_*) key was provided"
                )
            auth_key = _mint_service_role_jwt(jwt_secret)
            mode = "minted_service_jwt"

        _supabase_admin = create_client(url, auth_key)
        logger.info(
            "supabase_admin_initialized",
            url=url,
            auth_mode=mode,
            key_prefix=auth_key[:12],
        )
    return _supabase_admin