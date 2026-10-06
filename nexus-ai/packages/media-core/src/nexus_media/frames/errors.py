"""Wyjątki renderu klatek."""


class FrameRenderError(Exception):
    """Render klatek zakończył się błędem."""


class RenderEnvironmentError(FrameRenderError):
    """Brak wymaganego programu (node, chrome, Playwright) albo zły katalog wyjściowy."""


class ChromeVersionMismatch(RenderEnvironmentError):
    """Wersja chrome różni się od przypiętej w artefakcie wydania."""


class PageProtocolError(FrameRenderError):
    """Strona nie spełnia protokołu renderu albo zgłosiła błąd w trakcie renderu."""
