"""Konfiguracja aplikacji odczytywana ze zmiennych środowiskowych ``NEXUS_*``.

Agent działa przez Claude Code CLI z własnym profilem projektu
(``NEXUS_CLAUDE_PROFILE_DIR``); token OAuth konta leży w pliku
``<profil>/oauth-token``.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from nexus.sciezki_programow import sciezka_programu

logger = logging.getLogger(__name__)

#: Produkcja na serwerze (układ ``/danaco/nexus/aplikacja``): ``biezaca`` to dowiązanie do wersji,
#: na której stoi. Wartość domyślna skryptu occ — chmura jest jedna, produkcyjna.
KATALOG_PRODUKCJI = Path("/danaco/nexus/aplikacja/produkcja")


def _w_konfiguracji(nazwa: str) -> Callable[[dict[str, Any]], Path]:
    """Wartość domyślna pliku z kluczem: ``konfiguracja/`` etapu, obok jego danych (``<etap>/dane``)."""
    return lambda pola: Path(pola["data_dir"]).parent / "konfiguracja" / nazwa


class Settings(BaseSettings):
    """Ustawienia wspólne dla API i procesu roboczego."""

    model_config = SettingsConfigDict(env_prefix="NEXUS_", extra="ignore")

    database_url: str = "postgresql+asyncpg://nexus@127.0.0.1:5433/nexus"
    data_dir: Path = Path("dane/app")
    static_dir: Path = Path("frontend/dist")
    # Dzienniki API, procesu roboczego i serwera MCP; bez NEXUS_LOGI_DIR — ``<data_dir>/logs``.
    logi_dir: Path = Field(default_factory=lambda pola: pola["data_dir"] / "logs")

    claude_bin: str = "claude"
    claude_profile_dir: Path = Path("dane/claude-profil")
    # Model główny; musi być na liście availableModels w deploy/claude (inaczej CLI po cichu bierze domyślny).
    claude_model: str = "claude-opus-5-5"
    claude_fallback_model: str = "claude-sonnet-5"
    claude_effort: str = ""
    claude_voice_effort: str = "low"
    # Effort według trybu rozmowy (pary „tryb=poziom” po przecinku). NEXUS_CLAUDE_EFFORT, gdy
    # ustawione, obowiązuje we wszystkich trybach; rozmowa głosowa bierze claude_voice_effort.
    claude_effort_tryby: str = "chat=high,research=xhigh,code=xhigh,strona=high"
    # Najwięcej kroków agenta w jednym zadaniu (--max-turns); 0 = bez limitu po stronie CLI.
    # Zadanie i tak kończą wcześniej kredyty, pułap planu albo bezczynność (strażnik przebiegu).
    claude_max_turns: int = 1000
    # Konfiguracja CLI agenta z wydania (deploy/claude): pliki --settings i zmienne procesu według
    # profilu (czat, kod). Bez wartości — katalog deploy/claude obok kodu, z którego działa proces.
    claude_konfiguracja_dir: Path | None = None
    # Trwałe zasady serwera i instrukcja właściciela dla modelu Nexusa w jednym pliku: sekcje `nexus`
    # z /etc/danaco/zasady/serwer.md i treść /etc/danaco/zasady/CLAUDE-nexus.md (odpowiednik
    # CLAUDE.md, edytuje właściciel). Plik składa `danaco-zasady.service`; runner dołącza go do
    # instrukcji systemowej każdego przebiegu i podagenta (nad granicą cache).
    claude_zasady_serwera: Path = Path("/etc/danaco/zasady/nexus.md")
    max_output_tokens: int = 0
    max_tool_output_tokens: int = 60000
    # Doba na jedno zadanie: debugowanie i pisanie dużego kodu trwają nieraz kilkanaście godzin.
    # Wcześniej kończą je kredyty klienta, bezczynność agenta albo usunięcie rozmowy.
    run_timeout_minutes: int = 24 * 60
    # Przebieg bez żadnego zdarzenia CLI (odpowiedzi modelu, narzędzia) przez tyle sekund
    # jest kończony — np. agent zostawił w tle serwer podglądu i już nic nie robi.
    run_idle_s: int = 6 * 3600
    # Co ile sekund strażnik przebiegu sprawdza saldo kredytów i bezczynność agenta.
    run_check_s: float = 30.0
    # Tyle godzin rozmowa zatrzymana z braku kredytów czeka na doładowanie z pełnym
    # kontekstem; potem zapis sesji CLI jest kasowany (rozmowa i jej pliki zostają).
    sesja_po_kredytach_h: int = 24
    # Rozmowa incognito bez wiadomości i bez trwającego zadania przez tyle minut znika razem
    # z plikami i zapisem sesji CLI (NEXUS_INCOGNITO_BEZCZYNNOSC_MIN, nexus.incognito).
    incognito_bezczynnosc_min: int = 120
    # Ile razy przebieg przerwany restartem procesu roboczego (wydanie, awaria) wraca do
    # kolejki i kontynuuje tę samą sesję CLI; granica chroni przed pętlą awarii.
    run_resume_max: int = 10
    # Pułap kredytów jednego zadania według planu konta, niezależny od salda: pary
    # „klucz=kredyty” po przecinku — „gosc” (konto próbne bez rejestracji), „probny” (okres
    # próbny i konto bez opłaconego planu), kod planu z katalogu i „*” dla pozostałych.
    # Pusto albo 0 = bez pułapu. Strażnik przebiegu zatrzymuje zadanie z powodem „pulap”.
    pulap_przebiegu: str = ""
    # Konto próbne (bez rejestracji): krótszy limit czasu zadania i zadania badawczego w minutach;
    # 0 = jak dla pozostałych kont (run_timeout_minutes, run_timeout_research_minutes).
    gosc_run_timeout_minutes: int = 0
    gosc_run_timeout_research_minutes: int = 0
    # Okres próbny z kartą (S26; wielkość zakresu i mechanikę rozstrzyga właściciel po konsultacji
    # prawnej). ``probny_uzupelnienie``: faktura otwierająca okres próbny uzupełnia saldo do zakresu
    # próbnego (saldo := max(saldo, zakres)), raz na konto — także po wykorzystanym starcie konta.
    # Wyłączone: jak dotąd, zakres próbny dostaje tylko konto bez wcześniejszego przydziału.
    probny_uzupelnienie: bool = False
    # Zakres próbny w kredytach dla uzupełnienia; 0 = z katalogu planów (``probny_kredyty``).
    probny_zakres_kredyty: int = 0
    # Jedna próba na konto i klienta Stripe: kasa bez okresu próbnego, gdy konto albo klient
    # Stripe miał już subskrypcję; ekran planów mówi wtedy, że okres próbny został wykorzystany.
    probny_jeden_raz: bool = False
    tool_timeout_minutes: int = 90
    mcp_startup_timeout_s: int = 60

    # Przebiegi naraz na całą instalację. Plany dają 4–8 zadań naraz każdemu kontu, a przebieg
    # agenta to głównie czekanie na model, więc 4 miejsca blokowały już dwóch użytkowników.
    worker_concurrency: int = 24
    tool_threads: int = 8
    upload_limit_mb: int = 2048
    # Pętle procesu roboczego, które zmieniają wspólne dane (ponawianie zdarzeń Stripe,
    # wycofywanie publikacji), działają wyłącznie tam, gdzie NEXUS_PETLE_PRODUKCYJNE=1 — czyli
    # w produkcja.env. Przedsionek dzieli z produkcją bazę, więc bez tego ta sama praca szłaby
    # dwa razy, z dwóch wersji kodu. Domyślnie wyłączone: brak wpisu to brak pętli.
    petle_produkcyjne: bool = False
    # Ile dni zostają dzienniki serwera MCP narzędzi (pliki dobowe ``mcp-RRRR-MM-DD.log``);
    # okres przechowywania dzienników aplikacji rozstrzyga D18 (propozycja: 30 dni jak brama).
    logi_mcp_dni: int = 30

    redis_url: str = ""
    qdrant_url: str = "http://127.0.0.1:6335"
    qdrant_collection: str = "nexus_documents"
    # Plik z kluczem API Qdranta (sam klucz, prawa 600); brak = połączenie bez klucza.
    # Qdrant dostaje ten sam klucz w zmiennej QDRANT__SERVICE__API_KEY swojej jednostki.
    qdrant_api_key_file: Path | None = None

    @field_validator("qdrant_api_key_file", mode="before")
    @classmethod
    def _pusta_sciezka_to_brak(cls, wartosc: object) -> object:
        """Pusta zmienna znaczy „bez klucza”, a nie ścieżkę ``Path("")``, czyli katalog bieżący."""
        return None if wartosc in ("", None) else wartosc

    @property
    def qdrant_api_key(self) -> str:
        """Klucz API Qdranta z pliku ``qdrant_api_key_file`` (pusty = połączenie bez klucza)."""
        if self.qdrant_api_key_file is None:
            return ""
        try:
            return self.qdrant_api_key_file.read_text(encoding="utf-8").strip()
        except OSError as blad:
            logger.warning(
                "Nie można odczytać klucza API Qdranta z pliku %s: %s", self.qdrant_api_key_file, blad
            )
            return ""

    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    tika_url: str = ""
    tika_app_jar: Path = sciezka_programu("tika", "tika-app-4.0.0.jar")
    java_bin: str = str(sciezka_programu("java", "bin", "java"))
    languagetool_url: str = "http://127.0.0.1:8010"
    chmura_url: str = "http://127.0.0.1:8940"
    chmura_public_url: str = ""
    chmura_user: str = "admin"
    chmura_token_file: Path = Path("dane/app/chmura-token")
    chmura_occ: Path = KATALOG_PRODUKCJI / "biezaca/deploy/chmura/occ.sh"
    realesrgan_dir: Path = sciezka_programu("realesrgan")
    voice_stt_model_dir: Path = Path("/danaco/programy/modele/whisper-large-v3-turbo")
    voice_tts_dir: Path = Path("/danaco/programy/modele/piper")
    voice_default: str = ""
    voice_google_key_file: Path = Field(default_factory=_w_konfiguracji("google-api-key"))
    voice_threads: int = 16
    voice_warm_up: bool = True
    whisper_python: str = str(sciezka_programu("mowa", "bin", "python"))
    whisper_model_dir: Path = Path("/danaco/programy/modele/mowa")

    session_days: int = 30
    cookie_secure: bool = True
    cookie_domain: str = ""
    # Nazwa ciasteczka sesji aplikacji. Przedsionek dzieli z produkcją bazę sesji, więc pod tą
    # samą nazwą uznałby ciasteczko produkcji (domena nadrzędna) za własne — ma więc własną
    # nazwę i ciasteczko tylko dla swojego hosta (pusta NEXUS_COOKIE_DOMAIN).
    cookie_name: str = "nexus_session"

    @field_validator("cookie_name")
    @classmethod
    def _nazwa_ciasteczka(cls, wartosc: str) -> str:
        """Pusta nazwa to nazwa domyślna; znaki spoza nazwy ciasteczka zatrzymują start usługi."""
        nazwa = wartosc.strip() or "nexus_session"
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", nazwa):
            raise ValueError(f"NEXUS_COOKIE_NAME: niedozwolona nazwa ciasteczka {nazwa!r}")
        return nazwa
    public_url: str = ""
    # --- dostawca OIDC (nexus/oidc) ---
    # Wystawca tokenów; pusty — ``public_url`` etapu (produkcja i przedsionek mają własny).
    oidc_wystawca: str = ""
    # Klucze podpisu ES256 (``<kid>.pem``, 0600); zakłada je pierwsze użycie albo ``nexus-cli oidc-klucze``.
    oidc_klucze_dir: Path = Field(default_factory=_w_konfiguracji("oidc-klucze"))
    # Serwer Sync Nexus One: adres wewnętrzny (przedsionek: 127.0.0.1:8970) i sekret współdzielony
    # dla ``/wewnetrzne/…``. Bez pliku sekretu usuwanie konta nie wywołuje serwera Sync.
    sync_nexus_one_url: str = "http://127.0.0.1:8960"
    sync_nexus_one_sekret_file: Path = Field(default_factory=_w_konfiguracji("nexus-one-sync-sekret"))
    login_attempts_per_15_min: int = 8
    #: Ile kont próbnych wolno założyć z jednego adresu IP na dobę. Piątka blokowała całe
    #: biuro i użytkowników jednego operatora komórkowego (wspólny adres za NAT-em), a
    #: „Wejdź bez rejestracji” jest główną drogą wejścia ze strony produktu.
    goscie_na_adres: int = 20
    # Sól skrótu adresu w liczniku kont próbnych w Valkey (adres IP nie leży tam jawnie).
    # Pusta — sól wyprowadzona z ustawień instalacji; ustawiona — nie da się jej odgadnąć.
    goscie_sol: str = ""

    @property
    def sol_gosci(self) -> str:
        """Sól licznika kont próbnych: ``NEXUS_GOSCIE_SOL`` albo skrót ustawień tej instalacji."""
        if self.goscie_sol:
            return self.goscie_sol
        import hashlib

        return hashlib.sha256(f"{self.database_url}|{self.data_dir}".encode()).hexdigest()

    # --- moduł research ---
    # Pobieranie stron (web_fetch_page, zapis strony w bazie wiedzy): limity i czas oczekiwania.
    research_page_max_mb: int = 8
    research_page_max_chars: int = 200_000
    research_fetch_timeout_s: int = 30
    # Adres kontaktowy dla OpenAlex/Crossref („polite pool”, szybsza obsługa); pusty = brak.
    research_contact_email: str = ""
    # Własna instancja SearXNG (np. http://127.0.0.1:8888) dla web_search; pusty = DuckDuckGo.
    research_searxng_url: str = ""
    # Opcjonalny klucz API Semantic Scholar (wyższy limit zapytań); zapisuje go
    # deploy/zapisz-klucz-semantic-scholar.sh. Brak pliku = zapytania bez klucza.
    research_semantic_scholar_key_file: Path = Field(default_factory=_w_konfiguracji("semantic-scholar-key"))
    # --- moduł biuro ---
    # Poczta: plik z loginem, hasłem i serwerami (deploy/zapisz-poczte.sh; ścieżka względna = w data_dir).
    poczta_config_file: Path = Path("poczta.json")
    # Zapasowa przestrzeń konta, gdy plan nie podaje własnej (katalog planów w
    # nexus/platnosci/plany.py rozstrzyga pierwszy: 100 MB w okresie próbnym, 1 GB
    # w planie Osobistym, 2 GB w Pro i w Grupie).
    konto_limit_mb: int = 1024
    poczta_timeout_s: int = 30
    poczta_attachments_limit_mb: int = 25
    # Kalendarz (CalDAV Nextcloud, konto chmura_user): kalendarz domyślny i strefa czasowa.
    kalendarz_default: str = "personal"
    kalendarz_timezone: str = "Europe/Warsaw"
    # --- moduł pulpit ---
    # Limit czasu narzędzi pc_* (odpowiedź komputera) i dodatkowy czas na zgodę użytkownika
    # przy poleceniach PowerShell zmieniających system.
    pulpit_timeout_s: int = 90
    pulpit_confirm_timeout_s: int = 300

    # --- katalogi danych ---
    # Dane kont i katalogi robocze poza data_dir (układ serwera produkcyjnego). Puste = files, kod,
    # strony, work, agent, cache i pobieranie w data_dir, konta poczty i chmury klientów obok
    # plików z kluczami. Podkatalogi: kont — pliki/, kod/, strony/, poczta-konta/, chmura-konta/;
    # pracy — work/, agent/.
    uzytkownicy_dir: Path | None = None
    praca_dir: Path | None = None
    # NEXUS_CACHE_DIR: nazwę cache_dir nosi katalog wynikowy niżej. Alias równy nazwie pola
    # jest pełną nazwą zmiennej — przedrostek NEXUS_ nie jest do niego doklejany.
    nexus_cache_dir: Path | None = Field(None, validation_alias="nexus_cache_dir")
    pobieranie_dir: Path | None = None
    # /pobierz z klientów zbudowanych w wersji (<wersja>/pobieranie z MANIFEST.json, Z53) zamiast
    # z pobieranie_dir. Wyłączone do akceptacji nowych paczek (decyzje D04 i D22).
    pobieranie_z_wydania: bool = False

    @field_validator("uzytkownicy_dir", "praca_dir", "nexus_cache_dir", "pobieranie_dir", mode="before")
    @classmethod
    def _pusty_katalog_to_brak(cls, wartosc: object) -> object:
        """Pusta zmienna znaczy „jak dotąd, w data_dir”, a nie katalog bieżący (``Path("")``)."""
        return None if wartosc in ("", None) else wartosc

    @property
    def files_dir(self) -> Path:
        """Katalog przechowywanych plików."""
        if self.uzytkownicy_dir is not None:
            return self.uzytkownicy_dir / "pliki"
        return self.data_dir / "files"

    @property
    def cache_dir(self) -> Path:
        """Katalog pamięci podręcznej modeli (osadzenia, konwersje)."""
        return self.nexus_cache_dir or self.data_dir / "cache"

    @property
    def work_dir(self) -> Path:
        """Katalog roboczy narzędzi (pliki tymczasowe zadań)."""
        return (self.praca_dir or self.data_dir) / "work"

    @property
    def agent_dir(self) -> Path:
        """Katalog bieżący procesu agenta w rozmowie bez przestrzeni projektu."""
        return (self.praca_dir or self.data_dir) / "agent"

    @property
    def strony_dir(self) -> Path:
        """Katalog stron Twórcy stron."""
        return (self.uzytkownicy_dir or self.data_dir) / "strony"

    @property
    def poczta_konta_dir(self) -> Path:
        """Pliki skrzynek kont klientów (``<konto>.json``); właściciel ma ``poczta_config_file``."""
        if self.uzytkownicy_dir is not None:
            return self.uzytkownicy_dir / "poczta-konta"
        return (self.data_dir / self.poczta_config_file).parent / "poczta"

    @property
    def chmura_konta_dir(self) -> Path:
        """Hasła kont Nextcloud klientów i znaczniki ich ustawień."""
        if self.uzytkownicy_dir is not None:
            return self.uzytkownicy_dir / "chmura-konta"
        return self.chmura_token_file.parent / "chmura-konta"

    # --- moduł agenci ---
    claude_subagents: bool = True
    # Piaskownica procesu CLI (bwrap): agent widzi wyłącznie przestrzeń użytkownika,
    # nie kod Nexusa ani cudze projekty na serwerze. Wyłączać tylko do diagnostyki.
    agent_piaskownica: bool = True
    # Pliki z sekretami w łańcuchu narzędzi (.env wydań wzorcowych, gh.env, dane logowania do
    # rejestrów) zasłonięte w piaskownicy pustym plikiem. Wyłączać tylko, gdy maskowanie zabrało
    # programowi potrzebny plik — do czasu poprawki wzorców (nexus/agent/piaskownica.py).
    piaskownica_maskuj_sekrety: bool = True
    # Sieć piaskownicy procesu CLI i terminala modułu Kod: „posrednik” — bez sieci hosta,
    # internet wyłącznie przez pośrednika sieci; „host” — sieć hosta (--share-net), tylko jako
    # wyjście awaryjne. Każda inna wartość działa jak „posrednik”.
    # run_program zawsze idzie przez pośrednika.
    piaskownica_siec: str = "posrednik"
    # Reguły pośrednika sieci piaskownicy: porty, na które łączy (po przecinku; pusto = żaden),
    # i adresy albo sieci samego serwera, do których nie łączy — obok adresów jego interfejsów.
    posrednik_porty: str = "80,443"
    posrednik_adresy_wlasne: str = ""
    # Strefy środowisk (maszyny Windows i kolejne): gniazdo usługi danaco-srodowiska, z którym
    # łączy się narzędzie ``srodowisko`` (serwer MCP poza piaskownicą). Pusty = narzędzie wyłączone.
    srodowiska_gniazdo: str = "/run/danaco-srodowiska/api.sock"
    claude_web_tools: bool = True
    claude_subagent_model: str = ""
    agenci_max_podagentow: int = 15
    run_timeout_research_minutes: int = 360
    worker_stop_grace_s: int = 90
    kod_git_name: str = "Danaco Nexus"
    kod_git_email: str = "nexus@danaco-nexus.pl"
    kod_clone_timeout_s: int = 600
    kod_file_preview_kb: int = 1024
    # Terminal powłoki (nexus/api/modules/terminal.py, WebSocket + PTY w piaskownicy): bezczynność
    # w sekundach (brak wejścia), liczba terminali na konto (plan Pro – osobny limit), czas życia
    # powłoki po zerwaniu połączenia oraz limity zasobów zakresu systemd (`systemd-run --user --scope`).
    terminal_bezczynnosc_s: int = 900
    terminal_terminale: int = 2
    terminal_terminale_pro: int = 4
    terminal_wznowienie_s: int = 60
    terminal_pamiec: str = "2G"
    terminal_cpu: str = "100%"
    terminal_procesy: int = 256

    @property
    def kod_dir(self) -> Path:
        """Katalog przestrzeni projektów modułu Kod."""
        return (self.uzytkownicy_dir or self.data_dir) / "kod"

    # --- moduł start ---
    # Powiadomienia Web Push: klucz VAPID (PEM, plik 600) tworzony przy pierwszym starcie API.
    push_enabled: bool = True
    push_vapid_file: Path | None = None
    push_contact: str = ""
    # Kto może osadzać kompaktowy panel (/?widok=panel) w ramce: strony (panel wstrzykiwany przez
    # rozszerzenie), strony rozszerzeń i Nexus Desktop. „*” nie obejmuje schematów innych niż http(s).
    panel_frame_ancestors: str = "* chrome-extension: moz-extension: safari-web-extension: file:"

    @property
    def vapid_file(self) -> Path:
        """Plik klucza prywatnego VAPID (domyślnie ``<data_dir>/vapid``)."""
        return self.push_vapid_file or self.data_dir / "vapid"

    @property
    def downloads_dir(self) -> Path:
        """Katalog instalatorów udostępnianych pod ``/pobierz/<plik>``."""
        return self.pobieranie_dir or self.data_dir / "pobieranie"

    # --- moduł tworczy ---
    # Strony WWW (Twórca stron): limit rozmiaru jednej strony.
    tworczy_site_max_mb: int = 200
    # Ile stron konto może mieć opublikowanych naraz według planu (``platnosci.publikacja``):
    # pary „klucz=liczba” po przecinku — kod planu z katalogu, „probny” (okres próbny, konto
    # próbne i konto bez opłaconego planu; bez wpisu 0) i „*” dla planów bez własnego wpisu
    # (bez wpisu 0). Pusto = bramka wyłączona, publikacja bez limitu, jak dotąd (decyzja D13).
    strony_limity: str = ""
    # Po ilu dniach od wykrycia publikacja ponad limit planu (plan wygasł albo zmienił się na
    # niższy) jest wycofywana; do tego czasu moduł Strony podaje datę wycofania.
    strony_karencja_dni: int = 14
    # Usuwanie tła obrazów: uruchamiacz rembg i model (pusty = domyślny model rembg).
    tworczy_rembg_bin: str = "/danaco/programy/bin/rembg"
    tworczy_rembg_model: str = ""
    tworczy_rembg_fast_model: str = "isnet-general-use"
    # Tłumacz: model Claude (przez Claude Code CLI), limit czasu partii, rozmiar partii w znakach.
    tworczy_translate_model: str = "claude-sonnet-5"
    tworczy_translate_timeout_s: int = 300
    tworczy_translate_batch_chars: int = 6000
    # --- moduł rozszerzenie ---
    # Najstarsza wersja rozszerzenia przeglądarki zgodna z serwerem (zwracana klientowi).
    rozszerzenie_wersja_minimalna: str = "0.1.0"
    # --- licencje narzędzi ---
    # Narzędzia niekomercyjne, co do których właściciel podjął decyzję i przyjął ryzyko
    # (nazwy po przecinku). Diagnostyka przestaje wtedy zapalać czerwone światło przy
    # każdym wdrożeniu, ale nadal wypisuje, czego decyzja dotyczy — wpis ma być
    # świadomym przyjęciem sprawy, a nie jej zamiataniem. Wykaz sprzeczności zostaje
    # w dokumentach zgodności niezależnie od tego ustawienia.
    licencje_przyjete: str = ""
    # --- wydania ---
    # Katalog aplikacji (/danaco/nexus/aplikacja: wersje/, przedsionek/, produkcja/). Pusty =
    # wydania w repozytorium (wydania/wersje) — układ prób lokalnych, nie serwera.
    # Ten sam parametr czytają skrypty deploy/wydania/*.sh.
    aplikacja_dir: str = ""


@lru_cache
def get_settings() -> Settings:
    """Zwraca konfigurację (jednokrotnie odczytaną)."""
    return Settings()
