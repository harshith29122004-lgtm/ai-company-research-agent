"""FastAPI service for the company research agent."""
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agent.researcher import CompanyResearchAgent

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
def research(request: ResearchRequest):
    try:
        return agent.run(request.company, request.website)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Research provider failed: {exc}") from exc
