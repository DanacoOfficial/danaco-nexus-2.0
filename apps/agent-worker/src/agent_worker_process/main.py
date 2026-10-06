"""Punkt wejścia polecenia `nexus-agent-worker`."""

import asyncio

from nexus_agent.execution.worker import main as run_worker


def main() -> None:
    asyncio.run(run_worker())
