import pytest
from agent_tool_server_process import main as process_main


def test_main_runs_the_tool_server(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[str] = []
    monkeypatch.setattr(process_main, "run_tool_server", lambda: started.append("tool-server"))
    process_main.main()
    assert started == ["tool-server"]
