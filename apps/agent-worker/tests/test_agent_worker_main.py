import pytest
from agent_worker_process import main as process_main


def test_main_runs_the_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[str] = []

    async def fake_worker() -> None:
        started.append("worker")

    monkeypatch.setattr(process_main, "run_worker", fake_worker)
    process_main.main()
    assert started == ["worker"]
