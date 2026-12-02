"""FastAPI service for the company research agent."""
import asyncio
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agent.researcher import CompanyResearchAgent, evidence_only_report

app = FastAPI(
    title="AI Company Research Agent",
    description="Research public company information and return a source-backed structured brief.",
    version="1.0.0",
)
agent = CompanyResearchAgent()


class ResearchRequest(BaseModel):
    company: str = Field(..., min_length=1, max_length=120)
    website: str = Field(default="", max_length=250)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "AI Company Research Agent"}


@app.post("/research")
async def research(request: ResearchRequest):
    try:
        return await asyncio.wait_for(asyncio.to_thread(agent.run, request.company, request.website), timeout=18)
    except TimeoutError:
        report = evidence_only_report(request.company.strip(), [])
        report["executive_summary"] = "Research exceeded its time budget. No live evidence is asserted; try the reference mode."
        return report
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Research provider unavailable.") from exc
