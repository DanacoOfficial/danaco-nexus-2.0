"""Nazwy protokołu strony renderowanej klatka po klatce.

Strona ustawia `window.__gotowe = true`, gdy jest gotowa do renderu, udostępnia `window.__plan`
(opis materiału), `window.__scena.czas` (czas trwania w ms) oraz `window.__seek(ms)`, które
ustawia stan strony dla podanego czasu. Nazwy pochodzą z istniejących stron i nie podlegają
przemianowaniu na angielskie (zob. naming-proposals.md, krok „nexus_media.frames” planu video).
"""

READY_FLAG = "__gotowe"
SEEK_FUNCTION = "__seek"
PLAN_PROPERTY = "__plan"
SCENE_DURATION_PROPERTY = "__scena.czas"

READY_MARKER_NAME = "ready"
FRAME_NAME_DIGITS = 5
