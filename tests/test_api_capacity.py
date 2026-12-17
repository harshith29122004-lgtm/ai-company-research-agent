"""Regression tests for the Atlas API's provider capacity boundaries."""
import asyncio
from threading import Event

import pytest
from fastapi import HTTPException

import api


def test_blank_company_rejected():
    with pytest.raises(HTTPException) as error:
        asyncio.run(api.research(api.ResearchRequest(company="   ")))
    assert error.value.status_code == 400


def test_success_trims_input(monkeypatch):
    monkeypatch.setattr(api.agent, "run", lambda company, website: {"company": company, "website": website})
    report = asyncio.run(api.research(api.ResearchRequest(company=" Acme ", website=" example.com ")))
    assert report == {"company": "Acme", "website": "example.com"}


def test_saturation_returns_retry_after(monkeypatch):
    calls = []
    monkeypatch.setattr(api.agent, "run", lambda *args: calls.append(args))
    acquired = 0
    try:
        for _ in range(api.MAX_CONCURRENT_RESEARCH):
            assert api._slots.acquire(blocking=False)
            acquired += 1
        with pytest.raises(HTTPException) as error:
            asyncio.run(api.research(api.ResearchRequest(company="Acme")))
        assert error.value.status_code == 503
        assert error.value.headers["Retry-After"] == "5"
        assert not calls
    finally:
        for _ in range(acquired):
            api._slots.release()


def test_timeout_keeps_worker_capacity_until_completion(monkeypatch):
    release = Event()
    entered = Event()
    completed = Event()
    original_slots = api._slots
    from threading import BoundedSemaphore
    slots = BoundedSemaphore(1)
    monkeypatch.setattr(api, "_slots", slots)
    monkeypatch.setattr(api, "RESEARCH_TIMEOUT", 0.05)
    def slow_provider(*args):
        entered.set()
        release.wait(5)
        return {"company": "Acme"}
    monkeypatch.setattr(api.agent, "run", slow_provider)
    original_release = api._release_slot
    def signal_release(future):
        original_release(future)
        completed.set()
    monkeypatch.setattr(api, "_release_slot", signal_release)
    try:
        report = asyncio.run(api.research(api.ResearchRequest(company="Acme")))
        assert entered.wait(1)
        assert "time budget" in report["executive_summary"]
        with pytest.raises(HTTPException) as error:
            asyncio.run(api.research(api.ResearchRequest(company="Acme")))
        assert error.value.status_code == 503
    finally:
        release.set()
        assert completed.wait(3)
    assert slots.acquire(blocking=False)
    slots.release()
