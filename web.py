"""Browser entrypoint for the existing research API."""
from pathlib import Path
from collections import deque
from threading import Lock
from time import monotonic
from fastapi import Request, Query, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
import api
from api import app
from agent.researcher import CompanyResearchAgent, evidence_only_report
from agent.reference import ReferenceSearchProvider, ResilientLLMProvider, WIKI, HEADERS
import requests


requests_this_hour = deque()
lock = Lock()

@app.middleware("http")
async def demo_budget(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/research":
        with lock:
            now = monotonic()
            while requests_this_hour and requests_this_hour[0] <= now - 3600:
                requests_this_hour.popleft()
            if len(requests_this_hour) >= 45:
                return JSONResponse({"detail":"Public demo quota reached. Please try later."}, status_code=429)
            requests_this_hour.append(now)
    return await call_next(request)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def demo_page():
    return (Path(__file__).parent / "demo.html").read_text(encoding="utf-8")


@app.get("/reference")
def reference(company: str = Query(..., min_length=1, max_length=120)):
    """Single-request reference lookup; no AI provider or credential required."""
    return reference_report(company)


def reference_report(company: str):
    company = company.strip()
    if not company:
        raise HTTPException(status_code=400, detail="Company name is required.")
    try:
        response = requests.get(WIKI, params={
            "action":"query", "generator":"search", "gsrsearch":company+" company",
            "gsrlimit":3, "prop":"extracts|info", "exintro":1,
            "explaintext":1, "exsentences":4, "inprop":"url",
            "format":"json", "formatversion":2
        }, headers=HEADERS, timeout=(3, 6))
        response.raise_for_status()
        pages = sorted(response.json().get("query",{}).get("pages",[]),
                       key=lambda p: (p.get("title","").casefold()!=company.casefold(),p.get("index",999)))
        sources=[{"title":p["title"],"snippet":p["extract"][:1800],"url":p["fullurl"]}
                 for p in pages if p.get("title") and p.get("extract") and p.get("fullurl")]
    except (requests.RequestException, ValueError, TypeError, KeyError):
        sources=[]
    if not sources:
        return evidence_only_report(company, [])
    return {
        "company":company, "mode":"reference_research",
        "executive_summary":"Public reference excerpt (verify entity match): "+sources[0]["snippet"],
        "risks_and_unknowns":["Reference lookup is not comprehensive. Confirm entity match and claims at original sources."],
        "sources":sources
    }

class RetrievedEvidence:
    def __init__(self, sources):
        self.sources = sources
    def search(self, query):
        return self.sources if "company overview products services" in query else []


class PublicResearchAgent:
    def run(self, company, website=""):
        reference = reference_report(company)
        if not reference.get("sources"):
            return reference
        llm = ResilientLLMProvider()
        if not llm.api_key:
            return reference
        # A short, already-retrieved evidence set avoids repeated external lookups.
        llm.request_timeout = (2, 6)
        try:
            result = CompanyResearchAgent(search=RetrievedEvidence(reference["sources"]), llm=llm).run(company, website)
        except (requests.RequestException, ValueError, TypeError, KeyError):
            return reference
        return result if result.get("mode") == "ai_research" else reference


api.agent = PublicResearchAgent()
