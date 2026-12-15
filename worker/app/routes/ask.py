from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from app.db import get_supabase_admin
from app.config import settings
from jose import jwt, JWTError

router = APIRouter()

class AskRequest(BaseModel):
    document_id: str
    question: str
    conversation_id: Optional[str] = None

class AskResponse(BaseModel):
    not_found: bool
    bullets: list
    dropped_count: int = 0

async def verify_token(authorization: str | None = None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, settings.SUPABASE_JWT_SECRET, algorithms=["HS256"])
        return payload["sub"]
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@router.post("/ask", response_model=AskResponse)
async def ask_question(
    request: AskRequest,
    user_id: str = Depends(verify_token),
):
    """
    Clinical RAG Q&A endpoint.
    Retrieves relevant chunks, generates grounded answer, verifies citations.
    """
    supabase = get_supabase_admin()

    # Verify document ownership
    doc_result = supabase.table("documents").select("id").eq("id", request.document_id).eq("user_id", user_id).single().execute()
    if not doc_result.data:
        raise HTTPException(status_code=404, detail="Document not found")

    # TODO: Implement RAG retrieval and answer generation (Phase 6)
    # For now, return not_found
    return AskResponse(
        not_found=True,
        bullets=[],
        dropped_count=0
    )