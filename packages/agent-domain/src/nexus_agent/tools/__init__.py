# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/__init__.py
# Responsibility:   Implements __init__.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzia agenta. Import modułów rejestruje narzędzia w rejestrze.

Każdy moduł ``nexus/tools/*.py`` (poza pomocniczymi ``base``, ``common``
i plikami zaczynającymi się od ``_``) jest importowany automatycznie –
nowe narzędzie wystarczy dodać w osobnym pliku z ``@registry.register``.
"""

import importlib
import pkgutil

from nexus_agent.tools.base import registry

#: Moduły pakietu, które nie rejestrują narzędzi: wspólne typy i pomocnicze funkcje, proces
#: transkrypcji uruchamiany osobno oraz serwer narzędzi. Serwer importuje ``file_service``, a ten
#: ``tools.base``; import serwera przy ładowaniu pakietu tworzył cykl importów dla każdego, kto
#: importował ``file_service`` przed pakietem ``tools``.
HELPERS = frozenset({"base", "common", "server", "transcription_worker"})

for _info in sorted(pkgutil.iter_modules(__path__), key=lambda item: item.name):
    if _info.name not in HELPERS and not _info.name.startswith("_"):
        importlib.import_module(f"{__name__}.{_info.name}")

#: Narzędzia, których agent nie widzi i nie wywołuje. Agent nie dostaje gotowców robiących pracę
#: za model: zna dziedziny programów serwera i sam z programów korzysta przez ``run_program``,
#: z pełnymi możliwościami każdego programu. Nakładek, z których korzystałby tylko agent, w kodzie
#: nie ma. Te poniżej zostają wyłącznie dla
#: tych, którzy wołają je wprost: moduł „Obrazy” (tło, gumka, powiększanie), moduł „Tłumacz”
#: i pokaz dla gości (``nexus.demo.scenariusze``).
HIDDEN_FROM_AGENT = frozenset(
    {
        "change_background",
        "convert_documents",
        "convert_images",
        "enhance_document_scan",
        "enhance_photo",
        "erase_objects",
        "imagemagick",
        "ocr_documents",
        "remove_background",
        "retouch_portrait",
        "transcribe_audio",
        "translate_document",
        "upscale_image",
        "write_document",
    }
)
registry.hide_from_agent(HIDDEN_FROM_AGENT)

__all__ = ["UKRYTE_PRZED_AGENTEM", "registry"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
