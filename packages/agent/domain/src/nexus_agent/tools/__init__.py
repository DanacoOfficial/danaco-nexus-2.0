"""Narzędzia agenta. Import modułów rejestruje narzędzia w rejestrze.

Każdy moduł ``nexus/tools/*.py`` (poza pomocniczymi ``base``, ``common``
i plikami zaczynającymi się od ``_``) jest importowany automatycznie –
nowe narzędzie wystarczy dodać w osobnym pliku z ``@registry.register``.
"""

import importlib
import pkgutil

from nexus.tools.base import registry

HELPERS = frozenset({"base", "common", "transkrypcja_proces"})

for _info in sorted(pkgutil.iter_modules(__path__), key=lambda item: item.name):
    if _info.name not in HELPERS and not _info.name.startswith("_"):
        importlib.import_module(f"{__name__}.{_info.name}")

#: Narzędzia, których agent nie widzi i nie wywołuje. Właściciel ustalił 28 września 2026, że
#: agent nie dostaje gotowców robiących pracę za model: ma w instrukcji pełny wykaz programów
#: serwera i sam z nich korzysta przez ``run_program``, z pełnymi możliwościami każdego programu.
#: Nakładki, z których korzystał tylko agent, zniknęły z kodu. Te poniżej zostają wyłącznie dla
#: tych, którzy wołają je wprost: moduł „Obrazy” (tło, gumka, powiększanie), moduł „Tłumacz”
#: i pokaz dla gości (``nexus.demo.scenariusze``).
UKRYTE_PRZED_AGENTEM = frozenset(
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
registry.ukryj_przed_agentem(UKRYTE_PRZED_AGENTEM)

__all__ = ["UKRYTE_PRZED_AGENTEM", "registry"]
