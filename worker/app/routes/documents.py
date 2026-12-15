from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.db import get_supabase_admin
from app.config import settings
from jose import jwt, JWTError

router = APIRouter()

class ReprocessRequest(BaseModel):
    pass

class StatsResponse(BaseModel):
    verified: int
    partial: int
    failed: int
    total: int
    tokens_used: dict

async def verify_token(authorization: str | None = None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, settings.SUPABASE_JWT_SECRET, algorithms=["HS256"])
        return payload["sub"]
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@router.post("/documents/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    request: ReprocessRequest,
    user_id: str = Depends(verify_token),
):
    """Re-run synthesis only (for debugging)."""
    supabase = get_supabase_admin()

    # Verify ownership
    doc = supabase.table("documents").select("id, status").eq("id", document_id).eq("user_id", user_id).single().execute()
    if not doc.data:
        raise HTTPException(status_code=404, detail="Document not found")

    # TODO: Implement reprocessing (Phase 4)
    return {"message": "Reprocessing not yet implemented"}

@router.get("/documents/{document_id}/stats", response_model=StatsResponse)
async def get_document_stats(
    document_id: str,
    user_id: str = Depends(verify_token),
):
    """Get verification and token stats for a document."""
    supabase = get_supabase_admin()

    doc = supabase.table("documents").select("id, stats").eq("id", document_id).eq("user_id", user_id).single().execute()
    if not doc.data:
        raise HTTPException(status_code=404, detail="Document not found")

    stats = doc.data.get("stats", {})
    return StatsResponse(
        verified=stats.get("verified", 0),
        partial=stats.get("partial", 0),
        failed=stats.get("failed", 0),
        total=stats.get("total", 0),
        tokens_used=stats.get("tokens_used", {})
    )