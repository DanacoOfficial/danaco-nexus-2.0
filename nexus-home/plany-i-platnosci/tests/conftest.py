"""Wspólne ustawienia testów; testy PostgreSQL korzystają z fixtur w `postgres_cluster.py`."""

pytest_plugins = ["postgres_cluster"]
