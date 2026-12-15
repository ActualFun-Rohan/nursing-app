from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.db import get_supabase_admin
from app.config import settings
import jwt as pyjose

router = APIRouter()

class JobPollRequest(BaseModel):
    pass

class JobPollResponse(BaseModel):
    claimed: bool
    job_id: Optional[str] = None
    job_type: Optional[str] = None
    document_id: Optional[str] = None

async def verify_service_role(authorization: str | None = None) -> bool:
    """Verify the request comes from an authorized source (internal cron or worker)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization")
    token = authorization.split(" ")[1]

    # Accept the configured secret key (legacy or sb_secret_*) directly.
    configured = settings.normalized_service_role_key
    if token == configured:
        return True

    # Or accept a minted service_role JWT.
    try:
        payload = pyjose.decode(
            token,
            settings.SUPABASE_JWT_SECRET.strip().strip('"').strip("'"),
            algorithms=["HS256"],
        )
        if payload.get("role") == "service_role":
            return True
    except Exception:
        pass

    raise HTTPException(status_code=403, detail="Invalid service role key")

@router.post("/jobs/poll", response_model=JobPollResponse)
async def poll_job(
    request: JobPollRequest,
    authorized: bool = Depends(verify_service_role),
):
    """
    Internal endpoint for worker to claim and run the next job.
    This is called by the background poller, not directly by clients.
    """
    # The actual polling logic is in app/poller.py
    # This endpoint exists for manual triggering or external cron
    return JobPollResponse(claimed=False)