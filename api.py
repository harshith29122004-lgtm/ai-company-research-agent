"""Atlas HTTP interface with bounded provider concurrency."""
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from time import monotonic

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

load_dotenv()
from agent.researcher import CompanyResearchAgent, evidence_only_report

logger = logging.getLogger(__name__)
RESEARCH_TIMEOUT = 18
MAX_CONCURRENT_RESEARCH = 2
_slots = BoundedSemaphore(MAX_CONCURRENT_RESEARCH)
_executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_RESEARCH, thread_name_prefix="atlas")

app = FastAPI(
    title="AI Company Research Agent",
    description="Research public company information and return a source-backed structured brief.",
    version="1.1.0",
)
agent = CompanyResearchAgent()


class ResearchRequest(BaseModel):
    company: str = Field(..., min_length=1, max_length=120)
    website: str = Field(default="", max_length=250)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "AI Company Research Agent"}


def _release_slot(future):
    # A client timeout cannot interrupt a running provider request. Hold its
    # capacity until the actual worker finishes, rather than admitting more work.
    _slots.release()


def _observe_completion(future):
    if not future.cancelled():
        future.exception()  # Consume late errors after timeout/disconnect.


@app.post("/research")
async def research(request: ResearchRequest):
    company = request.company.strip()
    website = request.website.strip()
    if not company:
        raise HTTPException(status_code=400, detail="Company must not be blank.")
    if not _slots.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="Research capacity is busy. Please retry shortly.",
            headers={"Retry-After": "5"},
        )
    started = monotonic()
    try:
        worker = _executor.submit(agent.run, company, website)
    except Exception:
        _slots.release()
        raise
    worker.add_done_callback(_release_slot)
    result = asyncio.wrap_future(worker)
    result.add_done_callback(_observe_completion)
    try:
        report = await asyncio.wait_for(asyncio.shield(result), timeout=RESEARCH_TIMEOUT)
        logger.info("research succeeded duration_ms=%d", (monotonic() - started) * 1000)
        return report
    except TimeoutError:
        logger.warning("research timed out duration_ms=%d", (monotonic() - started) * 1000)
        report = evidence_only_report(company, [])
        report["executive_summary"] = "Research exceeded its time budget. No live evidence is asserted; try the reference mode."
        return report
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid research request.") from exc
    except Exception as exc:
        logger.warning("research provider failure type=%s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Research provider unavailable.") from exc
