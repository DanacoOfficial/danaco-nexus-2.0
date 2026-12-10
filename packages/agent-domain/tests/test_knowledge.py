# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/test_knowledge.py
# Responsibility:   Implements test_knowledge.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Indeks wektorowy dokumentów: podział na fragmenty, zastępowanie wersji i rozdział kont."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from qdrant_client import QdrantClient

from nexus_agent import knowledge
from nexus_agent.knowledge import CHUNK_CHARS, KnowledgeBase, chunk_pages

WORDS = ("faktura", "umowa", "urlop", "serwer")


class FakeModel:
    """Klasa liczy osadzenie jako liczbę wystąpień czterech słów kluczowych (wektor 4D)."""

    def embed(self, texts: list[str], batch_size: int = 32) -> list[np.ndarray]:
        return [
            np.array([text.lower().count(word) + 0.01 for word in WORDS], dtype=float)
            for text in texts
        ]


@pytest.fixture
def base(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> KnowledgeBase:
    monkeypatch.setattr(
        knowledge, "QdrantClient", lambda **_kwargs: QdrantClient(location=":memory:")
    )
    monkeypatch.setitem(KnowledgeBase._models, "test-model", FakeModel())
    return KnowledgeBase(
        "http://qdrant.invalid", "documents", "test-model", tmp_path / "models"
    )


def test_chunk_pages_splits_on_sentence_and_skips_short() -> None:
    sentence = "To jest zdanie o fakturach i rozliczeniach firmy. "
    text = sentence * (CHUNK_CHARS // len(sentence) * 3)
    chunks = chunk_pages([(1, text), (2, "   "), (3, "za krótki")])
    assert len(chunks) >= 3
    assert all(chunk.page == 1 for chunk in chunks)
    assert all(chunk.text.endswith(".") for chunk in chunks[:-1])
    assert all(len(chunk.text) <= CHUNK_CHARS for chunk in chunks)
    unbroken = chunk_pages([(None, "x" * (CHUNK_CHARS * 2))])
    assert [len(chunk.text) for chunk in unbroken][:1] == [CHUNK_CHARS]


def test_index_search_and_replace_keep_accounts_apart(base: KnowledgeBase) -> None:
    anna, piotr = uuid.uuid4(), uuid.uuid4()
    invoice, leave = uuid.uuid4(), uuid.uuid4()
    assert base.search("faktura", owner_id=anna) == []
    assert (
        base.index(
            invoice,
            "invoices.pdf",
            None,
            [(1, "Faktura numer 7, faktura korygująca do umowy.")],
            owner_id=anna,
        )
        == 1
    )
    assert (
        base.index(
            leave,
            "leave.docx",
            None,
            [(None, "Wniosek o urlop wypoczynkowy, urlop na żądanie.")],
            owner_id=piotr,
        )
        == 1
    )
    assert base.index(uuid.uuid4(), "empty.txt", None, [(1, "  ")], owner_id=anna) == 0

    hits = base.search("faktura", limit=5, owner_id=anna)
    assert [hit["name"] for hit in hits] == ["invoices.pdf"]
    assert (
        hits[0]["owner_id"] == str(anna)
        and hits[0]["page"] == 1
        and hits[0]["chunk"] == 0
    )
    assert [hit["name"] for hit in base.search("urlop", owner_id=anna)] == [
        "invoices.pdf"
    ]
    assert base.search("faktura", owner_id=anna, file_ids=[str(leave)]) == []

    base.index(
        invoice,
        "invoices.pdf",
        None,
        [(2, "Nowa treść: umowa serwisowa serwera i serwer zapasowy.")],
        owner_id=anna,
    )
    replaced = base.search("serwer", owner_id=anna)
    assert len(replaced) == 1 and replaced[0]["page"] == 2

    base.delete(invoice)
    assert base.search("serwer", owner_id=anna) == []
    base.delete_account(piotr)
    assert base.search("urlop", owner_id=piotr) == []


def test_delete_on_missing_collection_is_noop(base: KnowledgeBase) -> None:
    base.delete(uuid.uuid4())
    base.delete_account(uuid.uuid4())


def test_model_is_loaded_once_per_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    created: list[dict[str, Any]] = []

    class TextEmbedding:
        def __init__(self, name: str, cache_dir: str) -> None:
            created.append({"name": name, "cache_dir": cache_dir})

    import fastembed

    monkeypatch.setattr(fastembed, "TextEmbedding", TextEmbedding)
    monkeypatch.setattr(
        knowledge, "QdrantClient", lambda **_kwargs: QdrantClient(location=":memory:")
    )
    monkeypatch.setattr(KnowledgeBase, "_models", {})
    first = KnowledgeBase("http://q", "c", "model-a", tmp_path / "cache")
    second = KnowledgeBase("http://q", "c", "model-a", tmp_path / "cache")
    assert first._model() is second._model()
    assert created == [{"name": "model-a", "cache_dir": str(tmp_path / "cache")}]
    assert (tmp_path / "cache").is_dir()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
