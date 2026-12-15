import asyncio
import structlog
from app.config import settings
from app.db import get_supabase_admin

logger = structlog.get_logger()

_poller_task: asyncio.Task | None = None
_shutdown = False

async def start_poller():
    global _poller_task, _shutdown
    _shutdown = False
    _poller_task = asyncio.create_task(_poll_loop())
    logger.info("poller_started", interval=settings.POLL_INTERVAL_SECONDS)

async def stop_poller():
    global _poller_task, _shutdown
    _shutdown = True
    if _poller_task:
        _poller_task.cancel()
        try:
            await _poller_task
        except asyncio.CancelledError:
            pass
    logger.info("poller_stopped")

async def _poll_loop():
    while not _shutdown:
        try:
            await _claim_and_run_job()
        except Exception as e:
            logger.error("poller_error", error=str(e))
        await asyncio.sleep(settings.POLL_INTERVAL_SECONDS)

async def _claim_and_run_job():
    """Claim next queued job and execute it."""
    supabase = get_supabase_admin()

    # Use SELECT ... FOR UPDATE SKIP LOCKED to atomically claim a job
    # This is a simplified version - in production, use a raw SQL query
    result = supabase.table("jobs").select("*").eq("status", "queued").order("created_at").limit(1).execute()

    if not result.data:
        return

    job = result.data[0]
    job_id = job["id"]

    # Try to claim the job
    update_result = supabase.table("jobs").update({
        "status": "running",
        "locked_at": "now()",
        "attempts": job["attempts"] + 1,
    }).eq("id", job_id).eq("status", "queued").execute()

    if not update_result.data:
        # Another worker claimed it
        return

    logger.info("job_claimed", job_id=job_id, type=job["type"])

    try:
        # Update document status to processing
        supabase.table("documents").update({"status": "processing"}).eq("id", job["document_id"]).execute()

        # TODO: Implement actual job processing based on job type
        # For now, just mark as done
        if job["type"] == "ingest":
            await _process_ingest_job(job)
        elif job["type"] == "synthesize_section":
            await _process_synthesis_job(job)
        elif job["type"] == "flashcards":
            await _process_flashcards_job(job)

        supabase.table("jobs").update({"status": "done", "progress": {"stage": "complete", "percent": 100}}).eq("id", job_id).execute()
        logger.info("job_completed", job_id=job_id)

    except Exception as e:
        logger.error("job_failed", job_id=job_id, error=str(e))
        attempts = job["attempts"] + 1
        if attempts >= settings.MAX_JOB_ATTEMPTS:
            supabase.table("jobs").update({"status": "failed", "progress": {"error": str(e)}}).eq("id", job_id).execute()
            supabase.table("documents").update({"status": "failed", "error": str(e)}).eq("id", job["document_id"]).execute()
        else:
            supabase.table("jobs").update({"status": "queued", "progress": {"error": str(e)}}).eq("id", job_id).execute()

async def _process_ingest_job(job: dict):
    """Process ingestion job - placeholder for Phase 3."""
    document_id = job["document_id"]
    supabase = get_supabase_admin()

    # Update progress
    supabase.table("jobs").update({
        "progress": {"stage": "downloading", "percent": 10, "message": "Downloading PDF"}
    }).eq("id", job["id"]).execute()

    # TODO: Implement actual ingestion (Phase 3)
    # - Download PDF from storage
    # - Extract text per page
    # - OCR scanned pages
    # - Build page map
    # - Extract tables
    # - Chunk and embed
    # - Detect outline
    # - Create sections

    # For now, create a dummy section and mark outline_ready
    supabase.table("sections").insert({
        "document_id": document_id,
        "ordinal": 1,
        "title": "Full Document",
        "page_start": 1,
        "page_end": 1,
        "status": "pending",
    }).execute()

    supabase.table("documents").update({"status": "outline_ready"}).eq("id", document_id).execute()
    supabase.table("jobs").update({
        "progress": {"stage": "outline_ready", "percent": 50, "message": "Outline ready"}
    }).eq("id", job["id"]).execute()

async def _process_synthesis_job(job: dict):
    """Process section synthesis job - placeholder for Phase 4."""
    # TODO: Implement synthesis (Phase 4)
    pass

async def _process_flashcards_job(job: dict):
    """Process flashcard generation job - placeholder for Phase 7."""
    # TODO: Implement flashcard generation (Phase 7)
    pass