"""Browser entrypoint for the existing research API."""
from pathlib import Path
from fastapi.responses import HTMLResponse
from api import app

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def demo_page():
    return (Path(__file__).parent / "demo.html").read_text(encoding="utf-8")
