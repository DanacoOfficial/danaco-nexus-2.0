from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Wspólna baza modeli; tabele dodaje krok modelu danych."""
