import pytest
import uvicorn
from fastapi import FastAPI
from studio_api import main


def test_run_serves_app_on_configured_port(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[object, str, int]] = []

    def fake_serve(app: object, *, host: str, port: int) -> None:
        calls.append((app, host, port))

    monkeypatch.setenv("NEXUS_STUDIO_HTTP_PORT", "9425")
    monkeypatch.setattr(uvicorn, "run", fake_serve)
    main.run()
    ((app, host, port),) = calls
    assert isinstance(app, FastAPI)
    assert (host, port) == ("127.0.0.1", 9425)
