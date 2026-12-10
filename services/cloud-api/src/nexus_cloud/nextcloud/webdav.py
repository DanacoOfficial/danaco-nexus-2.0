# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/nextcloud/webdav.py
# Responsibility:   Implements webdav.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Klient WebDAV plików konta Nextcloud (``/remote.php/dav/files/<uid>``).

Każde wywołanie działa na koncie Nextcloud użytkownika Nexusa (uid = ``sub``), więc izolację kont
zapewnia sam Nextcloud. Odpowiedzi DAV przechodzą na błędy z katalogu ``problems.json``: 404
``not-found``, 409 i 405 ``conflict``, 412 ``precondition-failed``, 507 ``plan-limit-exceeded``,
a błąd połączenia i odpowiedź 5xx ``service-unavailable``. XML odpowiedzi czyta ``defusedxml``.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Final, Literal
from urllib.parse import quote, unquote, urlsplit
from xml.etree.ElementTree import Element
from xml.sax.saxutils import escape

import httpx
from defusedxml import ElementTree
from nexus_api_contracts.problems import ProblemError

from nexus_cloud.files import paths

DAV: Final = "{DAV:}"
OC: Final = "{http://owncloud.org/ns}"
NC: Final = "{http://nextcloud.org/ns}"

PROPFIND_BODY: Final = (
    b'<?xml version="1.0"?>'
    b'<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop>'
    b"<d:getlastmodified/><d:getetag/><d:getcontenttype/><d:getcontentlength/>"
    b"<d:resourcetype/><oc:fileid/><oc:size/><oc:favorite/>"
    b"</d:prop></d:propfind>"
)

FOLDER_MIME: Final = "httpd/unix-directory"

TRASH_BODY: Final = (
    b'<?xml version="1.0"?>'
    b'<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns" '
    b'xmlns:nc="http://nextcloud.org/ns"><d:prop>'
    b"<nc:trashbin-filename/><nc:trashbin-original-location/><nc:trashbin-deletion-time/>"
    b"<d:resourcetype/><d:getcontentlength/><oc:size/><oc:fileid/>"
    b"</d:prop></d:propfind>"
)

FAVORITES_BODY: Final = (
    b'<?xml version="1.0"?>'
    b'<oc:filter-files xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop>'
    b"<d:getlastmodified/><d:getetag/><d:getcontenttype/><d:getcontentlength/>"
    b"<d:resourcetype/><oc:fileid/><oc:size/><oc:favorite/>"
    b"</d:prop><oc:filter-rules><oc:favorite>1</oc:favorite></oc:filter-rules>"
    b"</oc:filter-files>"
)

QUOTA_BODY: Final = (
    b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
    b"<d:quota-used-bytes/><d:quota-available-bytes/></d:prop></d:propfind>"
)

CHUNKS_BODY: Final = (
    b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
    b"<d:getcontentlength/></d:prop></d:propfind>"
)

VERSIONS_BODY: Final = (
    b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
    b"<d:getcontentlength/><d:getlastmodified/><d:getetag/></d:prop></d:propfind>"
)

SIZE_BODY: Final = (
    b'<?xml version="1.0"?>'
    b'<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop>'
    b"<oc:size/></d:prop></d:propfind>"
)

#: Nextcloud zgłasza ujemną wartość ``quota-available-bytes`` dla konta bez kwoty.
UNLIMITED: Final = -3

#: Klient czeka na Nextcloud najwyżej tyle sekund na jedną operację na metadanych.
TIMEOUT_SECONDS: Final = 30.0

#: Klient czeka najwyżej tyle sekund na zapis kawałka i na złożenie pliku.
TRANSFER_TIMEOUT_SECONDS: Final = 300.0


@dataclass(frozen=True)
class Space:
    """Klasa opisuje przestrzeń konta; ``available_bytes`` = ``None`` oznacza brak kwoty."""

    used_bytes: int
    available_bytes: int | None


@dataclass(frozen=True)
class Entry:
    """Klasa opisuje plik albo folder konta."""

    path: str
    name: str
    is_folder: bool
    file_id: int
    etag: str
    mime: str
    size: int
    modified: datetime
    favorite: bool


@dataclass(frozen=True)
class TrashItem:
    """Klasa opisuje element kosza konta."""

    item_id: str
    name: str
    original_path: str
    is_folder: bool
    size: int
    deleted_at: datetime
    file_id: int = 0


@dataclass(frozen=True)
class Version:
    """Klasa opisuje poprzednią wersję pliku; ``version_id`` to znacznik czasu Nextclouda."""

    version_id: str
    size: int
    modified: datetime


@dataclass(frozen=True)
class Download:
    """Klasa niesie odpowiedź pobrania: status, nagłówki dla klienta i strumień treści."""

    status: int
    headers: dict[str, str]
    body: AsyncIterator[bytes]
    response: httpx.Response


#: Pobranie przekazuje klientowi te nagłówki bez zmian.
DOWNLOAD_HEADERS: Final = (
    "content-type",
    "content-length",
    "content-range",
    "accept-ranges",
    "etag",
    "last-modified",
)


def _unavailable() -> ProblemError:
    return ProblemError(
        "service-unavailable",
        "Magazyn plików jest chwilowo niedostępny. Spróbuj ponownie za chwilę.",
        dependency="nextcloud",
        retry_after_seconds=30,
    )


def _problem(status: int, path: str) -> ProblemError:
    if status == 404:
        return ProblemError("not-found", f"Nie ma pliku ani folderu {path}.")
    if status in (405, 409):
        return ProblemError(
            "conflict",
            f"Operacja na {path} koliduje ze stanem dysku (element istnieje albo brakuje folderu).",
            conflict="state",
        )
    if status == 412:
        return ProblemError("precondition-failed", f"Plik {path} zmienił się na serwerze.")
    if status == 507:
        return ProblemError(
            "plan-limit-exceeded",
            "Brak miejsca na dysku w ramach planu.",
            limit_name="storage.bytes",
        )
    return _unavailable()


def _text(element: Element, tag: str) -> str:
    found = element.find(tag)
    return (found.text or "") if found is not None else ""


def _modified(raw: str) -> datetime:
    try:
        return parsedate_to_datetime(raw).astimezone(UTC)
    except (TypeError, ValueError):
        return datetime.fromtimestamp(0, UTC)


class DavClient:
    """Klasa wykonuje operacje WebDAV na plikach jednego konta Nextcloud."""

    def __init__(self, http: httpx.AsyncClient, base_url: str, user: str, password: str) -> None:
        self._http = http
        self._auth = httpx.BasicAuth(user, password)
        self._root = f"{base_url.rstrip('/')}/remote.php/dav/files/{quote(user, safe='')}"
        self._root_path = urlsplit(self._root).path
        self._uploads = f"{base_url.rstrip('/')}/remote.php/dav/uploads/{quote(user, safe='')}"
        self._trashbin = f"{base_url.rstrip('/')}/remote.php/dav/trashbin/{quote(user, safe='')}"
        self._dav_root = f"{base_url.rstrip('/')}/remote.php/dav/"
        self._versions = f"{base_url.rstrip('/')}/remote.php/dav/versions/{quote(user, safe='')}"
        self._preview = f"{base_url.rstrip('/')}/index.php/core/preview"
        self._user = user

    def url(self, path: str) -> str:
        """Metoda zwraca adres DAV ścieżki kanonicznej."""
        return self._root + quote(path)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        existing_is_conflict: bool = False,
        url: str | None = None,
        timeout: float = TIMEOUT_SECONDS,
        **options: object,
    ) -> httpx.Response:
        try:
            response = await self._http.request(
                method,
                url or self.url(path),
                headers=headers,
                auth=self._auth,
                timeout=timeout,
                **options,  # type: ignore[arg-type]
            )
        except httpx.HTTPError as error:
            raise _unavailable() from error
        status = response.status_code
        if status >= 400:
            # MOVE i COPY bez nadpisania zwracają 412, gdy cel istnieje: to konflikt nazw.
            raise _problem(409 if status == 412 and existing_is_conflict else status, path)
        return response

    def _entry(self, response: Element) -> Entry:
        href = unquote(_text(response, f"{DAV}href"))
        path = paths.normalize(href.removeprefix(self._root_path))
        prop = response.find(f"{DAV}propstat/{DAV}prop")
        if prop is None:
            raise _unavailable()
        resource = prop.find(f"{DAV}resourcetype")
        is_folder = resource is not None and resource.find(f"{DAV}collection") is not None
        size = _text(prop, f"{OC}size") or _text(prop, f"{DAV}getcontentlength") or "0"
        return Entry(
            path=path,
            name=paths.name(path),
            is_folder=is_folder,
            file_id=int(_text(prop, f"{OC}fileid") or "0"),
            etag=_text(prop, f"{DAV}getetag").strip('"'),
            mime=FOLDER_MIME
            if is_folder
            else (_text(prop, f"{DAV}getcontenttype") or "application/octet-stream"),
            size=int(size),
            modified=_modified(_text(prop, f"{DAV}getlastmodified")),
            favorite=_text(prop, f"{OC}favorite") == "1",
        )

    async def _propfind(self, path: str, depth: str) -> list[Entry]:
        response = await self._request(
            "PROPFIND",
            path,
            headers={"Depth": depth, "Content-Type": "application/xml; charset=utf-8"},
            content=PROPFIND_BODY,
        )
        root = ElementTree.fromstring(response.content)
        return [self._entry(item) for item in root.findall(f"{DAV}response")]

    async def info(self, path: str) -> Entry:
        """Metoda zwraca metadane jednego pliku albo folderu."""
        entries = await self._propfind(path, "0")
        if not entries:
            raise _problem(404, path)
        return entries[0]

    async def list_folder(self, path: str) -> list[Entry]:
        """Metoda zwraca zawartość folderu (bez samego folderu), foldery przed plikami."""
        entries = [entry for entry in await self._propfind(path, "1") if entry.path != path]
        return sorted(entries, key=lambda entry: (not entry.is_folder, entry.name.casefold()))

    async def make_folder(self, path: str) -> None:
        """Metoda tworzy folder; istniejący element daje ``conflict``."""
        await self._request("MKCOL", path)

    async def upload(
        self, path: str, content: bytes, *, if_match: str | None = None, mtime: int | None = None
    ) -> str:
        """Metoda zapisuje plik jednym żądaniem i zwraca jego nowy ``etag``."""
        headers = {"Content-Type": "application/octet-stream"}
        if if_match:
            headers["If-Match"] = f'"{if_match.strip(chr(34))}"'
        if mtime is not None:
            headers["X-OC-Mtime"] = str(mtime)
        response = await self._request("PUT", path, headers=headers, content=content)
        etag = response.headers.get("etag") or response.headers.get("oc-etag") or ""
        return etag.strip('"')

    async def download(
        self, path: str, *, byte_range: str | None = None, url: str | None = None
    ) -> Download:
        """Metoda otwiera strumień pobrania pliku albo zasobu ``url`` (wersji); wywołujący
        zamyka ``response`` po przesłaniu."""
        headers = {"Range": byte_range} if byte_range else {}
        request = self._http.build_request(
            "GET", url or self.url(path), headers=headers, timeout=TIMEOUT_SECONDS
        )
        try:
            response = await self._http.send(request, auth=self._auth, stream=True)
        except httpx.HTTPError as error:
            raise _unavailable() from error
        if response.status_code >= 400:
            await response.aclose()
            if response.status_code == 416:
                raise ProblemError("bad-request", "Zakres bajtów wykracza poza plik.")
            raise _problem(response.status_code, path)
        forwarded = {
            name: response.headers[name] for name in DOWNLOAD_HEADERS if name in response.headers
        }
        return Download(response.status_code, forwarded, response.aiter_bytes(), response)

    async def move(self, path: str, new_path: str, *, overwrite: bool = False) -> None:
        """Metoda przenosi albo zmienia nazwę elementu."""
        await self._request(
            "MOVE",
            path,
            headers={"Destination": self.url(new_path), "Overwrite": "T" if overwrite else "F"},
            existing_is_conflict=True,
        )

    async def copy(self, path: str, new_path: str) -> None:
        """Metoda kopiuje element pod nową ścieżkę bez nadpisywania."""
        await self._request(
            "COPY",
            path,
            headers={"Destination": self.url(new_path), "Overwrite": "F"},
            existing_is_conflict=True,
        )

    async def delete(self, path: str) -> None:
        """Metoda usuwa element; Nextcloud przenosi go do kosza konta."""
        await self._request("DELETE", path)

    async def trash_items(self) -> list[TrashItem]:
        """Metoda zwraca elementy kosza konta, od ostatnio usuniętych."""
        response = await self._request(
            "PROPFIND",
            "/",
            url=f"{self._trashbin}/trash",
            headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
            content=TRASH_BODY,
        )
        items: list[TrashItem] = []
        for element in ElementTree.fromstring(response.content).findall(f"{DAV}response"):
            item_id = unquote(_text(element, f"{DAV}href")).rstrip("/").rpartition("/")[2]
            prop = element.find(f"{DAV}propstat/{DAV}prop")
            if prop is None or item_id == "trash":
                continue
            resource = prop.find(f"{DAV}resourcetype")
            size = _text(prop, f"{OC}size") or _text(prop, f"{DAV}getcontentlength") or "0"
            deleted = _text(prop, f"{NC}trashbin-deletion-time") or "0"
            original = _text(prop, f"{NC}trashbin-original-location")
            items.append(
                TrashItem(
                    item_id=item_id,
                    name=_text(prop, f"{NC}trashbin-filename") or item_id,
                    original_path=paths.normalize("/" + original),
                    is_folder=resource is not None
                    and resource.find(f"{DAV}collection") is not None,
                    size=int(size),
                    deleted_at=datetime.fromtimestamp(int(deleted), UTC),
                    file_id=int(_text(prop, f"{OC}fileid") or "0"),
                )
            )
        return sorted(items, key=lambda item: (item.deleted_at, item.item_id), reverse=True)

    def _trash_url(self, item_id: str) -> str:
        return f"{self._trashbin}/trash/{quote(item_id, safe='')}"

    async def restore(self, item_id: str) -> None:
        """Metoda przywraca element kosza do pierwotnej lokalizacji."""
        await self._request(
            "MOVE",
            item_id,
            url=self._trash_url(item_id),
            headers={"Destination": f"{self._trashbin}/restore/{quote(item_id, safe='')}"},
        )

    async def purge(self, item_id: str) -> None:
        """Metoda trwale usuwa element kosza."""
        await self._request("DELETE", item_id, url=self._trash_url(item_id))

    async def empty_trash(self) -> None:
        """Metoda trwale usuwa wszystkie elementy kosza."""
        await self._request("DELETE", "/", url=f"{self._trashbin}/trash")

    def _search_body(self, where: str, limit: int) -> bytes:
        scope = escape(f"/files/{self._user}")
        return (
            '<?xml version="1.0"?>'
            '<d:searchrequest xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">'
            "<d:basicsearch><d:select><d:prop>"
            "<d:getlastmodified/><d:getetag/><d:getcontenttype/><d:getcontentlength/>"
            "<d:resourcetype/><oc:fileid/><oc:size/><oc:favorite/>"
            "</d:prop></d:select>"
            f"<d:from><d:scope><d:href>{scope}</d:href><d:depth>infinity</d:depth></d:scope>"
            f"</d:from><d:where>{where}</d:where>"
            "<d:orderby><d:order><d:prop><d:displayname/></d:prop><d:ascending/></d:order>"
            f"</d:orderby><d:limit><d:nresults>{limit}</d:nresults></d:limit>"
            "</d:basicsearch></d:searchrequest>"
        ).encode()

    async def _search(self, where: str, limit: int) -> list[Entry]:
        response = await self._request(
            "SEARCH",
            "/",
            url=self._dav_root,
            headers={"Content-Type": "text/xml; charset=utf-8"},
            content=self._search_body(where, limit),
        )
        root = ElementTree.fromstring(response.content)
        return [self._entry(item) for item in root.findall(f"{DAV}response")]

    async def by_id(self, file_id: int) -> Entry:
        """Metoda zwraca element konta o identyfikatorze ``file_id``."""
        where = f"<d:eq><d:prop><oc:fileid/></d:prop><d:literal>{int(file_id)}</d:literal></d:eq>"
        found = await self._search(where, 1)
        if not found:
            raise ProblemError("not-found", "Nie ma takiego pliku ani folderu.")
        return found[0]

    async def search(self, phrase: str, limit: int) -> list[Entry]:
        """Metoda zwraca elementy konta, których nazwa zawiera ``phrase`` (bez rozróżniania
        wielkości liter)."""
        pattern = phrase.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where = (
            "<d:like><d:prop><d:displayname/></d:prop>"
            f"<d:literal>%{escape(pattern)}%</d:literal></d:like>"
        )
        return await self._search(where, limit)

    async def favorites(self) -> list[Entry]:
        """Metoda zwraca elementy konta oznaczone jako ulubione."""
        response = await self._request(
            "REPORT",
            "/",
            headers={"Content-Type": "text/xml; charset=utf-8"},
            content=FAVORITES_BODY,
        )
        root = ElementTree.fromstring(response.content)
        return [self._entry(item) for item in root.findall(f"{DAV}response")]

    async def set_favorite(self, path: str, favorite: bool) -> None:
        """Metoda oznacza element jako ulubiony albo zdejmuje oznaczenie."""
        body = (
            '<?xml version="1.0"?>'
            '<d:propertyupdate xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">'
            f"<d:set><d:prop><oc:favorite>{1 if favorite else 0}</oc:favorite></d:prop></d:set>"
            "</d:propertyupdate>"
        ).encode()
        await self._request(
            "PROPPATCH",
            path,
            headers={"Content-Type": "text/xml; charset=utf-8"},
            content=body,
        )

    def version_url(self, file_id: int, version_id: str = "") -> str:
        """Metoda zwraca adres DAV wersji pliku albo folderu wersji pliku."""
        base = f"{self._versions}/versions/{int(file_id)}"
        return f"{base}/{quote(version_id, safe='')}" if version_id else base

    async def versions(self, file_id: int) -> list[Version]:
        """Metoda zwraca poprzednie wersje pliku, od najnowszej."""
        response = await self._request(
            "PROPFIND",
            str(file_id),
            url=self.version_url(file_id),
            headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
            content=VERSIONS_BODY,
        )
        found: list[Version] = []
        for element in ElementTree.fromstring(response.content).findall(f"{DAV}response"):
            name = unquote(_text(element, f"{DAV}href")).rstrip("/").rpartition("/")[2]
            prop = element.find(f"{DAV}propstat/{DAV}prop")
            if prop is None or name == str(file_id):
                continue
            found.append(
                Version(
                    version_id=name,
                    size=int(_text(prop, f"{DAV}getcontentlength") or "0"),
                    modified=_modified(_text(prop, f"{DAV}getlastmodified")),
                )
            )
        # Identyfikatory wersji są liczbami dziesiętnymi, więc dłuższy identyfikator jest nowszy.
        return sorted(
            found, key=lambda version: (len(version.version_id), version.version_id), reverse=True
        )

    async def restore_version(self, file_id: int, version_id: str) -> None:
        """Metoda przywraca wersję pliku; bieżąca treść staje się nową wersją."""
        await self._request(
            "MOVE",
            version_id,
            url=self.version_url(file_id, version_id),
            headers={"Destination": f"{self._versions}/restore/target"},
        )

    async def space(self) -> Space:
        """Metoda zwraca zajętość i wolną przestrzeń konta według kwoty Nextclouda."""
        response = await self._request(
            "PROPFIND",
            "/",
            headers={"Depth": "0", "Content-Type": "application/xml; charset=utf-8"},
            content=QUOTA_BODY,
        )
        root = ElementTree.fromstring(response.content)
        prop = root.find(f"{DAV}response/{DAV}propstat/{DAV}prop")
        if prop is None:
            raise _unavailable()
        used = int(_text(prop, f"{DAV}quota-used-bytes") or "0")
        available = int(_text(prop, f"{DAV}quota-available-bytes") or str(UNLIMITED))
        return Space(used_bytes=used, available_bytes=None if available < 0 else available)

    def preview_url(self, file_id: int, size: int) -> str:
        """Metoda zwraca adres podglądu Nextclouda w kwadracie ``size`` z zachowaniem proporcji."""
        return f"{self._preview}?fileId={int(file_id)}&x={int(size)}&y={int(size)}&a=1&forceIcon=0"

    async def collection_size(self, kind: Literal["trash", "versions"]) -> int:
        """Metoda zwraca ``oc:size`` kosza albo wersji konta; brak właściwości oznacza 0."""
        url = f"{self._trashbin}/trash" if kind == "trash" else f"{self._versions}/versions"
        response = await self._request(
            "PROPFIND",
            "/",
            url=url,
            headers={"Depth": "0", "Content-Type": "application/xml; charset=utf-8"},
            content=SIZE_BODY,
        )
        prop = ElementTree.fromstring(response.content).find(
            f"{DAV}response/{DAV}propstat/{DAV}prop"
        )
        return int((_text(prop, f"{OC}size") if prop is not None else "") or "0")

    def _upload_url(self, upload_id: str, part: str = "") -> str:
        return f"{self._uploads}/{quote(upload_id, safe='')}" + (f"/{part}" if part else "")

    async def start_upload(self, upload_id: str, target: str) -> None:
        """Metoda zakłada folder kawałków przesyłania (Nextcloud chunking v2)."""
        await self._request(
            "MKCOL",
            target,
            url=self._upload_url(upload_id),
            headers={"Destination": self.url(target)},
        )

    async def put_chunk(
        self, upload_id: str, number: int, content: bytes, target: str, total: int
    ) -> None:
        """Metoda zapisuje kawałek ``number`` (od 1) przesyłania pliku o rozmiarze ``total``."""
        await self._request(
            "PUT",
            target,
            url=self._upload_url(upload_id, str(number)),
            headers={"Destination": self.url(target), "OC-Total-Length": str(total)},
            content=content,
            timeout=TRANSFER_TIMEOUT_SECONDS,
        )

    async def chunks(self, upload_id: str, target: str) -> dict[int, int]:
        """Metoda zwraca przyjęte kawałki przesyłania: numer i rozmiar w bajtach."""
        response = await self._request(
            "PROPFIND",
            target,
            url=self._upload_url(upload_id),
            headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
            content=CHUNKS_BODY,
        )
        found: dict[int, int] = {}
        for item in ElementTree.fromstring(response.content).findall(f"{DAV}response"):
            name = unquote(_text(item, f"{DAV}href")).rstrip("/").rpartition("/")[2]
            prop = item.find(f"{DAV}propstat/{DAV}prop")
            if name.isdigit() and prop is not None:
                found[int(name)] = int(_text(prop, f"{DAV}getcontentlength") or "0")
        return found

    async def finish_upload(
        self, upload_id: str, target: str, size: int, mtime: int | None = None
    ) -> None:
        """Metoda składa plik z kawałków w miejscu ``target`` (nadpisuje istniejący plik)."""
        headers = {"Destination": self.url(target), "OC-Total-Length": str(size)}
        if mtime is not None:
            headers["X-OC-Mtime"] = str(mtime)
        await self._request(
            "MOVE",
            target,
            url=self._upload_url(upload_id, ".file"),
            headers=headers,
            timeout=TRANSFER_TIMEOUT_SECONDS,
        )

    async def cancel_upload(self, upload_id: str) -> None:
        """Metoda usuwa folder kawałków; brak folderu nie jest błędem."""
        try:
            await self._request("DELETE", "/", url=self._upload_url(upload_id))
        except ProblemError as error:
            if error.code != "not-found":
                raise


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
