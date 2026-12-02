"""Browser entrypoint for the existing research API."""
from pathlib import Path
from collections import deque
from threading import Lock
from time import monotonic
from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse
import api
from api import app
from agent.researcher import CompanyResearchAgent
from agent.reference import ReferenceSearchProvider, ResilientLLMProvider

api.agent = CompanyResearchAgent(search=ReferenceSearchProvider(), llm=ResilientLLMProvider())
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
