# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/support/fake_nextcloud.py
# Responsibility:   Implements fake_nextcloud.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Nextcloud dla testów: ``status.php``, API provisioning OCS i WebDAV plików wielu kont.

Drzewo plików każdego konta leży w pamięci. Serwer odtwarza zachowanie Nextclouda, na którym
polega usługa: ``fileid`` i ``etag`` elementów, ``If-Match`` (412), ``Overwrite: F`` przy
``MOVE`` i ``COPY`` (412), brak folderu nadrzędnego (409), istniejący folder przy ``MKCOL``
(405), zakres bajtów ``Range`` (206), kwota konta (507), kosz po ``DELETE`` (usunięty folder to
jeden element kosza), przesyłanie kawałkami, ulubione (``REPORT``, ``PROPPATCH``) i ``SEARCH``.
"""

import base64
import itertools
import json
import mimetypes
import secrets
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from email.utils import formatdate
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlsplit
from xml.sax.saxutils import escape, unescape

from support.http_servers import LocalServer, Reply

ADMIN_USER = "nc-admin"
ADMIN_PASSWORD = "nc-admin-password"  # noqa: S105 - konto testowe na lokalnym serwerze
FILES_PREFIX = "/remote.php/dav/files/"
UPLOADS_PREFIX = "/remote.php/dav/uploads/"
TRASHBIN_PREFIX = "/remote.php/dav/trashbin/"
VERSIONS_PREFIX = "/remote.php/dav/versions/"
DAV_ROOT = "/remote.php/dav"
#: Nextcloud zwraca tę wartość ``quota-available-bytes`` dla konta bez kwoty.
UNLIMITED = -3
OCS_USERS = "/ocs/v1.php/cloud/users"
SHARES_PREFIX = "/ocs/v2.php/apps/files_sharing/api/v1/shares"
#: Nextcloud ustawia tyle dni ważności linku, gdy żądanie nie podaje daty wygaśnięcia.
DEFAULT_EXPIRE_DAYS = 7
OCS_CORE_ISSUE = "/ocs/v2.php/core/getapppassword"
OCS_CORE_REVOKE = "/ocs/v2.php/core/apppassword"
#: Nextcloud wysyła ten sekret w nagłówku webhooków testowych.
WEBHOOK_SECRET = "sekret-webhookow-testowych"  # noqa: S105 - sekret lokalnego serwera testowego
PREVIEW_PATH = "/index.php/core/preview"
#: Mock Nextclouda zwraca tę treść jako podgląd każdego obrazu.
PREVIEW_PNG = b"\x89PNG\r\n\x1a\nminiatura"


@dataclass
class Share:
    """Klasa przechowuje link publiczny konta."""

    share_id: int
    owner: str
    path: str
    file_id: int
    permissions: int
    token: str
    expiration: str
    password: str | None = None
    label: str = ""


@dataclass
class Node:
    """Element drzewa: ``content`` = ``None`` oznacza folder."""

    file_id: int
    content: bytes | None
    modified: float
    etag: str
    favorite: bool = False


@dataclass
class Trashed:
    """Klasa przechowuje element kosza: pierwotną ścieżkę, węzły względem niej (klucz ``""``
    oznacza sam element) i czas usunięcia."""

    original: str
    nodes: dict[str, Node]
    deleted: int


@dataclass
class Account:
    password: str
    tree: dict[str, Node] = field(default_factory=dict)
    trash: dict[str, Trashed] = field(default_factory=dict)
    quota: int | None = None
    uploads: dict[str, dict[int, bytes]] = field(default_factory=dict)
    versions: dict[int, dict[str, tuple[bytes, float]]] = field(default_factory=dict)
    #: Hasła aplikacji konta z nazwą tokenu (nagłówek ``User-Agent`` przy wydaniu).
    app_passwords: dict[str, str] = field(default_factory=dict)


def _ocs(status: int, http_status: int = 200) -> Reply:
    document = {"ocs": {"meta": {"statuscode": status}, "data": {}}}
    return http_status, {"Content-Type": "application/json"}, json.dumps(document).encode()


def _ocs2(status: int, data: Any = None, message: str = "") -> Reply:
    """Funkcja zwraca odpowiedź OCS w wersji 2: status HTTP równy kodowi OCS."""
    document = {"ocs": {"meta": {"statuscode": status, "message": message}, "data": data or {}}}
    return status, {"Content-Type": "application/json"}, json.dumps(document).encode()


def _mime(path: str) -> str:
    return mimetypes.guess_type(path)[0] or "application/octet-stream"


def _parent(path: str) -> str:
    head = path.rpartition("/")[0]
    return head or "/"


class FakeNextcloud:
    """Klasa udaje instancję Nextcloud; ``files`` i ``accept_writes`` dotyczą konta próby."""

    def __init__(self, user: str, password: str) -> None:
        self.installed = True
        self.maintenance = False
        self.accept_writes = True
        self.accounts: dict[str, Account] = {}
        self.requests: list[tuple[str, str]] = []
        self.shares: dict[int, Share] = {}
        #: Lista zawiera identyfikator pliku i bok kwadratu każdego wydanego podglądu.
        self.previews: list[tuple[int, int]] = []
        self._share_ids = itertools.count(1)
        self._ids = itertools.count(1000)
        self._lock = threading.Lock()
        self._probe_user = user
        self._add_account(user, password)
        self.server = LocalServer(self._handle)

    @property
    def files(self) -> dict[str, bytes]:
        """Właściwość zwraca pliki konta próby: nazwa bez ukośnika i treść."""
        tree = self.accounts[self._probe_user].tree
        return {
            path.lstrip("/"): node.content
            for path, node in tree.items()
            if node.content is not None
        }

    def _add_account(self, user: str, password: str) -> Account:
        account = Account(password)
        account.tree["/"] = self._node(None)
        self.accounts[user] = account
        return account

    def _node(self, content: bytes | None) -> Node:
        return Node(next(self._ids), content, time.time(), f"e{next(self._ids)}")

    def _user(self, headers: dict[str, str]) -> tuple[str, str] | None:
        value = headers.get("authorization", "")
        if not value.startswith("Basic "):
            return None
        user, _, password = base64.b64decode(value[6:]).decode().partition(":")
        return user, password

    def _handle(self, method: str, path: str, headers: dict[str, str], body: bytes) -> Reply:
        with self._lock:
            self.requests.append((method, path))
            if path == "/status.php":
                status = {"installed": self.installed, "maintenance": self.maintenance}
                return 200, {"Content-Type": "application/json"}, json.dumps(status).encode()
            routes = (
                (OCS_USERS, self._provisioning),
                (FILES_PREFIX, self._dav),
                (UPLOADS_PREFIX, self._chunked),
                (TRASHBIN_PREFIX, self._trashbin),
                (VERSIONS_PREFIX, self._versions),
                (SHARES_PREFIX, self._shares),
                (OCS_CORE_ISSUE, self._issue_app_password),
                (OCS_CORE_REVOKE, self._revoke_app_password),
                (PREVIEW_PATH, self._preview),
            )
            for prefix, handler in routes:
                if path.startswith(prefix):
                    return handler(method, path, headers, body)
            if method == "SEARCH" and path.rstrip("/") == DAV_ROOT:
                return self._search(headers, body)
            return 404, {}, b""

    def _preview(self, method: str, raw: str, headers: dict[str, str], _body: bytes) -> Reply:
        """Metoda zwraca podgląd obrazu konta; inne typy nie mają podglądu (404)."""
        credentials = self._user(headers)
        account = self.accounts.get(credentials[0]) if credentials else None
        if credentials is None or account is None or account.password != credentials[1]:
            return 401, {}, b""
        query = {key: values[0] for key, values in parse_qs(urlsplit(raw).query).items()}
        file_id = int(query.get("fileId", "0"))
        path = next((name for name, node in account.tree.items() if node.file_id == file_id), None)
        if method != "GET" or path is None or not _mime(path).startswith("image/"):
            return 404, {}, b""
        self.previews.append((file_id, int(query.get("x", "0"))))
        return 200, {"Content-Type": "image/png"}, PREVIEW_PNG

    def _issue_app_password(
        self, method: str, raw: str, headers: dict[str, str], body: bytes
    ) -> Reply:
        """Metoda wydaje hasło aplikacji; Nextcloud wymaga hasła logowania, nie hasła aplikacji."""
        credentials = self._user(headers)
        account = self.accounts.get(credentials[0]) if credentials else None
        if method != "GET" or "ocs-apirequest" not in headers:
            return _ocs2(400)
        if credentials is None or account is None or account.password != credentials[1]:
            return _ocs2(403)
        app_password = f"app-{next(self._ids)}-{credentials[0][:8]}"
        account.app_passwords[app_password] = headers.get("user-agent", "")
        return _ocs2(200, {"apppassword": app_password})

    def _revoke_app_password(
        self, method: str, raw: str, headers: dict[str, str], body: bytes
    ) -> Reply:
        """Metoda cofa hasło aplikacji, którym uwierzytelniono żądanie."""
        credentials = self._user(headers)
        account = self.accounts.get(credentials[0]) if credentials else None
        if method != "DELETE" or "ocs-apirequest" not in headers:
            return _ocs2(400)
        if credentials is None or account is None or credentials[1] not in account.app_passwords:
            return _ocs2(401)
        del account.app_passwords[credentials[1]]
        return _ocs2(200)

    def _shares(self, method: str, raw: str, headers: dict[str, str], body: bytes) -> Reply:
        """Metoda odtwarza API OCS ``files_sharing`` dla linków publicznych."""
        credentials = self._user(headers)
        account = self.accounts.get(credentials[0]) if credentials else None
        if credentials is None or account is None or account.password != credentials[1]:
            return _ocs2(401)
        if "ocs-apirequest" not in headers:
            return _ocs2(401)
        parts = urlsplit(raw)
        query = {key: values[0] for key, values in parse_qs(parts.query).items()}
        form = {key: values[0] for key, values in parse_qs(body.decode()).items()}
        share_raw = parts.path.removeprefix(SHARES_PREFIX).strip("/")
        if not share_raw and method == "GET":
            wanted = query.get("path")
            listed = [
                self._share_data(share)
                for share in self.shares.values()
                if share.owner == credentials[0] and share.path == wanted
            ]
            return _ocs2(200, listed)
        if not share_raw and method == "POST":
            return self._create_share(credentials[0], account, form)
        share = self.shares.get(int(share_raw)) if share_raw.isdigit() else None
        if share is None or share.owner != credentials[0]:
            return _ocs2(404, message="Wrong share ID, share does not exist")
        if method == "GET":
            return _ocs2(200, [self._share_data(share)])
        if method == "DELETE":
            del self.shares[share.share_id]
            return _ocs2(200)
        if method == "PUT":
            return self._update_share(share, form)
        return _ocs2(405)

    def _expiration(self, raw: str | None) -> str | None:
        if not raw:
            return (datetime.now(UTC).date() + timedelta(days=DEFAULT_EXPIRE_DAYS)).isoformat()
        if date.fromisoformat(raw) <= datetime.now(UTC).date():
            return None
        return raw

    def _create_share(self, user: str, account: Account, form: dict[str, str]) -> Reply:
        node = account.tree.get(form.get("path", ""))
        if node is None or form.get("shareType") != "3":
            return _ocs2(404, message="Wrong path, file/folder does not exist")
        expiration = self._expiration(form.get("expireDate"))
        if expiration is None:
            return _ocs2(400, message="Expiration date is in the past")
        share = Share(
            share_id=next(self._share_ids),
            owner=user,
            path=form["path"],
            file_id=node.file_id,
            permissions=int(form.get("permissions", "1")),
            token=secrets.token_urlsafe(12),
            expiration=expiration,
            password=form.get("password"),
            label=form.get("label", ""),
        )
        self.shares[share.share_id] = share
        return _ocs2(200, self._share_data(share))

    def _update_share(self, share: Share, form: dict[str, str]) -> Reply:
        if len(form) != 1:
            return _ocs2(400, message="Wrong or no update parameter given")
        key, value = next(iter(form.items()))
        if key == "expireDate":
            expiration = self._expiration(value)
            if expiration is None:
                return _ocs2(400, message="Expiration date is in the past")
            share.expiration = expiration
        elif key == "permissions":
            share.permissions = int(value)
        elif key == "password":
            share.password = value or None
        elif key == "label":
            share.label = value
        else:
            return _ocs2(400, message="Wrong or no update parameter given")
        return _ocs2(200, self._share_data(share))

    def _share_data(self, share: Share) -> dict[str, Any]:
        return {
            "id": str(share.share_id),
            "share_type": 3,
            "path": share.path,
            "file_source": share.file_id,
            "permissions": share.permissions,
            "token": share.token,
            "url": f"{self.server.url}/s/{share.token}",
            "expiration": f"{share.expiration} 00:00:00",
            "label": share.label,
            "password": "hash" if share.password else None,
        }

    def _provisioning(self, method: str, path: str, headers: dict[str, str], body: bytes) -> Reply:
        if self._user(headers) != (ADMIN_USER, ADMIN_PASSWORD) or "ocs-apirequest" not in headers:
            return _ocs(997, 401)
        form = {key: values[0] for key, values in parse_qs(body.decode()).items()}
        if method == "POST" and path == OCS_USERS:
            if form["userid"] in self.accounts:
                return _ocs(102)
            self._add_account(form["userid"], form["password"])
            return _ocs(100)
        user = unquote(path.removeprefix(OCS_USERS + "/"))
        if method == "PUT" and user in self.accounts and form.get("key") == "password":
            self.accounts[user].password = form["value"]
            return _ocs(100)
        return _ocs(998, 404)

    def _dav(self, method: str, raw: str, headers: dict[str, str], body: bytes) -> Reply:
        user, _, rest = unquote(urlsplit(raw).path).removeprefix(FILES_PREFIX).partition("/")
        account = self.accounts.get(user)
        if account is None or self._user(headers) != (user, account.password):
            return 401, {}, b""
        path = "/" + rest.rstrip("/") if rest.rstrip("/") else "/"
        handler = getattr(self, f"_dav_{method.lower()}", None)
        if handler is None:
            return 405, {}, b""
        reply: Reply = handler(user, account, path, headers, body)
        return reply

    def _dav_propfind(
        self, user: str, account: Account, path: str, headers: dict[str, str], _body: bytes
    ) -> Reply:
        node = account.tree.get(path)
        if node is None:
            return 404, {}, b""
        selected = [path]
        if headers.get("depth") == "1" and node.content is None:
            prefix = path.rstrip("/") + "/"
            selected += sorted(
                item
                for item in account.tree
                if item.startswith(prefix) and "/" not in item.removeprefix(prefix) and item != "/"
            )
        responses = "".join(self._response(user, item, account.tree[item]) for item in selected)
        document = (
            '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
            f'xmlns:oc="http://owncloud.org/ns">{responses}</d:multistatus>'
        )
        return 207, {"Content-Type": "application/xml; charset=utf-8"}, document.encode()

    def _size(self, account: Account, path: str) -> int:
        node = account.tree[path]
        if node.content is not None:
            return len(node.content)
        prefix = path.rstrip("/") + "/"
        return sum(
            len(item.content or b"")
            for name, item in account.tree.items()
            if name.startswith(prefix) and item.content is not None
        )

    def _response(self, user: str, path: str, node: Node) -> str:
        href = quote(f"{FILES_PREFIX}{user}{path}" + ("/" if node.content is None else ""))
        folder = node.content is None
        account = self.accounts[user]
        props = (
            f"<d:getlastmodified>{formatdate(node.modified, usegmt=True)}</d:getlastmodified>"
            f'<d:getetag>"{node.etag}"</d:getetag>'
            f"<oc:fileid>{node.file_id}</oc:fileid>"
            f"<oc:size>{self._size(account, path)}</oc:size>"
            f"<oc:favorite>{1 if node.favorite else 0}</oc:favorite>"
        )
        if folder:
            used = self._used(account)
            available = UNLIMITED if account.quota is None else max(0, account.quota - used)
            props += (
                "<d:resourcetype><d:collection/></d:resourcetype>"
                f"<d:quota-used-bytes>{used}</d:quota-used-bytes>"
                f"<d:quota-available-bytes>{available}</d:quota-available-bytes>"
            )
        else:
            props += (
                f"<d:resourcetype/><d:getcontenttype>{_mime(path)}</d:getcontenttype>"
                f"<d:getcontentlength>{len(node.content or b'')}</d:getcontentlength>"
            )
        return (
            f"<d:response><d:href>{escape(href)}</d:href><d:propstat><d:prop>{props}</d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )

    def _dav_mkcol(
        self, _user: str, account: Account, path: str, _headers: dict[str, str], _body: bytes
    ) -> Reply:
        if path in account.tree:
            return 405, {}, b""
        parent = account.tree.get(_parent(path))
        if parent is None or parent.content is not None:
            return 409, {}, b""
        account.tree[path] = self._node(None)
        return 201, {}, b""

    def _used(self, account: Account) -> int:
        return sum(len(node.content or b"") for node in account.tree.values())

    def _dav_put(
        self, user: str, account: Account, path: str, headers: dict[str, str], body: bytes
    ) -> Reply:
        parent = account.tree.get(_parent(path))
        if parent is None or parent.content is not None:
            return 409, {}, b""
        current = account.tree.get(path)
        expected = headers.get("if-match")
        if expected is not None and (current is None or expected.strip('"') != current.etag):
            return 412, {}, b""
        previous = len(current.content or b"") if current else 0
        over_quota = (
            account.quota is not None and self._used(account) - previous + len(body) > account.quota
        )
        if (user == self._probe_user and not self.accept_writes) or over_quota:
            return 507, {}, b""
        node = self._node(body)
        if current is not None and current.content is not None:
            node.file_id = current.file_id
            self._keep_version(account, current)
        account.tree[path] = node
        return (204 if current else 201), {"ETag": f'"{node.etag}"'}, b""

    def _keep_version(self, account: Account, node: Node) -> None:
        """Metoda zachowuje treść nadpisywanego pliku jako wersję o identyfikatorze czasu."""
        stored = account.versions.setdefault(node.file_id, {})
        stamp = int(node.modified)
        while str(stamp) in stored:
            stamp += 1
        stored[str(stamp)] = (node.content or b"", node.modified)

    def _versions(self, method: str, raw: str, headers: dict[str, str], _body: bytes) -> Reply:
        """Metoda odtwarza wersje plików Nextcloud (``/remote.php/dav/versions/<uid>``)."""
        user, _, rest = unquote(urlsplit(raw).path).removeprefix(VERSIONS_PREFIX).partition("/")
        account = self.accounts.get(user)
        if account is None or self._user(headers) != (user, account.password):
            return 401, {}, b""
        area, _, rest = rest.strip("/").partition("/")
        file_raw, _, version_id = rest.partition("/")
        if area == "versions" and not file_raw and method == "PROPFIND":
            total = sum(
                len(content)
                for stored in account.versions.values()
                for content, _ in stored.values()
            )
            return self._collection_size(f"{VERSIONS_PREFIX}{user}/versions/", total)
        node_path = next(
            (name for name, node in account.tree.items() if str(node.file_id) == file_raw), None
        )
        if area != "versions" or node_path is None:
            return 404, {}, b""
        stored = account.versions.get(int(file_raw), {})
        if not version_id and method == "PROPFIND":
            return self._version_listing(user, file_raw, stored)
        if version_id not in stored:
            return 404, {}, b""
        content, _ = stored[version_id]
        if method == "GET":
            return 200, {"Content-Type": _mime(node_path)}, content
        target = unquote(urlsplit(headers.get("destination", "")).path)
        if method != "MOVE" or target != f"{VERSIONS_PREFIX}{user}/restore/target":
            return 405, {}, b""
        current = account.tree[node_path]
        del stored[version_id]
        self._keep_version(account, current)
        restored = self._node(content)
        restored.file_id = current.file_id
        account.tree[node_path] = restored
        return 201, {}, b""

    def _version_listing(
        self, user: str, file_raw: str, stored: dict[str, tuple[bytes, float]]
    ) -> Reply:
        base = quote(f"{VERSIONS_PREFIX}{user}/versions/{file_raw}")
        folder = (
            f"<d:response><d:href>{base}/</d:href><d:propstat><d:prop>"
            "<d:resourcetype><d:collection/></d:resourcetype></d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )
        responses = [folder]
        responses += [
            f"<d:response><d:href>{base}/{version_id}</d:href><d:propstat><d:prop>"
            f"<d:getcontentlength>{len(content)}</d:getcontentlength>"
            f"<d:getlastmodified>{formatdate(modified, usegmt=True)}</d:getlastmodified>"
            "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
            for version_id, (content, modified) in stored.items()
        ]
        document = '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">' + "".join(responses)
        return (
            207,
            {"Content-Type": "application/xml; charset=utf-8"},
            (document + "</d:multistatus>").encode(),
        )

    def _dav_get(
        self, _user: str, account: Account, path: str, headers: dict[str, str], _body: bytes
    ) -> Reply:
        node = account.tree.get(path)
        if node is None or node.content is None:
            return 404, {}, b""
        content = node.content
        reply_headers = {
            "Content-Type": _mime(path),
            "ETag": f'"{node.etag}"',
            "Accept-Ranges": "bytes",
        }
        requested = headers.get("range", "")
        if requested.startswith("bytes="):
            first_raw, _, last_raw = requested.removeprefix("bytes=").partition("-")
            first = int(first_raw or 0)
            last = min(int(last_raw) if last_raw else len(content) - 1, len(content) - 1)
            if first >= len(content):
                return 416, {}, b""
            reply_headers["Content-Range"] = f"bytes {first}-{last}/{len(content)}"
            return 206, reply_headers, content[first : last + 1]
        return 200, reply_headers, content

    def _destination(self, user: str, headers: dict[str, str]) -> str:
        target = unquote(urlsplit(headers["destination"]).path).removeprefix(
            f"{FILES_PREFIX}{user}"
        )
        return target.rstrip("/") or "/"

    def _transfer(
        self, user: str, account: Account, path: str, headers: dict[str, str], *, keep: bool
    ) -> Reply:
        if path not in account.tree:
            return 404, {}, b""
        target = self._destination(user, headers)
        parent = account.tree.get(_parent(target))
        if parent is None or parent.content is not None:
            return 409, {}, b""
        existed = target in account.tree
        if existed and headers.get("overwrite", "T") == "F":
            return 412, {}, b""
        moved = {
            name: node
            for name, node in account.tree.items()
            if name == path or name.startswith(path.rstrip("/") + "/")
        }
        for name, node in moved.items():
            new_name = target + name.removeprefix(path)
            if keep:
                account.tree[new_name] = self._node(node.content)
            else:
                del account.tree[name]
                account.tree[new_name] = node
        return (204 if existed else 201), {}, b""

    def _dav_move(
        self, user: str, account: Account, path: str, headers: dict[str, str], _body: bytes
    ) -> Reply:
        return self._transfer(user, account, path, headers, keep=False)

    def _dav_copy(
        self, user: str, account: Account, path: str, headers: dict[str, str], _body: bytes
    ) -> Reply:
        return self._transfer(user, account, path, headers, keep=True)

    def _dav_delete(
        self, _user: str, account: Account, path: str, _headers: dict[str, str], _body: bytes
    ) -> Reply:
        if path == "/" or path not in account.tree:
            return 404, {}, b""
        removed = {
            name.removeprefix(path): account.tree.pop(name)
            for name in list(account.tree)
            if name == path or name.startswith(path + "/")
        }
        deleted = int(time.time())
        base = path.rpartition("/")[2]
        while f"{base}.d{deleted}" in account.trash:
            deleted += 1
        account.trash[f"{base}.d{deleted}"] = Trashed(path, removed, deleted)
        return 204, {}, b""

    def _trashbin(self, method: str, raw: str, headers: dict[str, str], _body: bytes) -> Reply:
        """Metoda odtwarza kosz Nextcloud (``/remote.php/dav/trashbin/<uid>``)."""
        user, _, rest = unquote(urlsplit(raw).path).removeprefix(TRASHBIN_PREFIX).partition("/")
        account = self.accounts.get(user)
        if account is None or self._user(headers) != (user, account.password):
            return 401, {}, b""
        area, _, item_id = rest.strip("/").partition("/")
        if area != "trash":
            return 404, {}, b""
        if not item_id:
            if method == "PROPFIND":
                return self._trash_listing(user, account)
            if method == "DELETE":
                account.trash.clear()
                return 204, {}, b""
            return 405, {}, b""
        return self._trash_item(method, user, account, item_id, headers)

    def _trash_item(
        self, method: str, user: str, account: Account, item_id: str, headers: dict[str, str]
    ) -> Reply:
        item = account.trash.get(item_id)
        if item is None:
            return 404, {}, b""
        if method == "DELETE":
            del account.trash[item_id]
            return 204, {}, b""
        restore = f"{TRASHBIN_PREFIX}{user}/restore/{item_id}"
        if method != "MOVE" or unquote(urlsplit(headers.get("destination", "")).path) != restore:
            return 405, {}, b""
        target = item.original
        if account.tree.get(_parent(target)) is None:
            target = "/" + target.rpartition("/")[2]
        if target in account.tree:
            target += " (restored)"
        for relative, node in item.nodes.items():
            account.tree[target + relative] = node
        del account.trash[item_id]
        return 201, {}, b""

    @staticmethod
    def _collection_size(href: str, total: int) -> Reply:
        document = (
            '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">'
            f"<d:response><d:href>{quote(href)}</d:href><d:propstat><d:prop>"
            f"<d:resourcetype><d:collection/></d:resourcetype><oc:size>{total}</oc:size></d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response></d:multistatus>"
        )
        return 207, {"Content-Type": "application/xml; charset=utf-8"}, document.encode()

    def _trash_listing(self, user: str, account: Account) -> Reply:
        base = f"{TRASHBIN_PREFIX}{user}/trash/"
        total = sum(
            len(node.content or b"")
            for item in account.trash.values()
            for node in item.nodes.values()
        )
        folder = (
            f"<d:response><d:href>{quote(base)}</d:href><d:propstat><d:prop>"
            f"<d:resourcetype><d:collection/></d:resourcetype><oc:size>{total}</oc:size></d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )
        responses = [folder]
        for item_id, item in account.trash.items():
            root = item.nodes[""]
            kind = "<d:collection/>" if root.content is None else ""
            size = sum(len(node.content or b"") for node in item.nodes.values())
            responses.append(
                f"<d:response><d:href>{quote(base + item_id)}</d:href><d:propstat><d:prop>"
                f"<nc:trashbin-filename>{escape(item.original.rpartition('/')[2])}"
                "</nc:trashbin-filename>"
                f"<nc:trashbin-original-location>{escape(item.original.lstrip('/'))}"
                "</nc:trashbin-original-location>"
                f"<nc:trashbin-deletion-time>{item.deleted}</nc:trashbin-deletion-time>"
                f"<d:resourcetype>{kind}</d:resourcetype><oc:size>{size}</oc:size>"
                f"<oc:fileid>{root.file_id}</oc:fileid>"
                "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
            )
        document = (
            '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
            'xmlns:oc="http://owncloud.org/ns" xmlns:nc="http://nextcloud.org/ns">'
            + "".join(responses)
            + "</d:multistatus>"
        )
        return 207, {"Content-Type": "application/xml; charset=utf-8"}, document.encode()

    def _dav_report(
        self, user: str, account: Account, _path: str, _headers: dict[str, str], _body: bytes
    ) -> Reply:
        selected = [name for name, node in account.tree.items() if node.favorite]
        return self._multistatus(user, account, sorted(selected))

    def _dav_proppatch(
        self, _user: str, account: Account, path: str, _headers: dict[str, str], body: bytes
    ) -> Reply:
        node = account.tree.get(path)
        if node is None:
            return 404, {}, b""
        node.favorite = b"<oc:favorite>1</oc:favorite>" in body
        return 207, {"Content-Type": "application/xml; charset=utf-8"}, b"<d:multistatus/>"

    def _multistatus(self, user: str, account: Account, selected: list[str]) -> Reply:
        responses = "".join(self._response(user, item, account.tree[item]) for item in selected)
        document = (
            '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
            f'xmlns:oc="http://owncloud.org/ns">{responses}</d:multistatus>'
        )
        return 207, {"Content-Type": "application/xml; charset=utf-8"}, document.encode()

    def _search(self, headers: dict[str, str], body: bytes) -> Reply:
        """Metoda odtwarza ``SEARCH`` Nextclouda: równość ``oc:fileid`` albo ``like`` nazwy."""
        credentials = self._user(headers)
        account = self.accounts.get(credentials[0]) if credentials else None
        if credentials is None or account is None or account.password != credentials[1]:
            return 401, {}, b""
        text = body.decode()
        where = text.partition("<d:where>")[2]
        literal = unescape(where.partition("<d:literal>")[2].partition("</d:literal>")[0])
        limit = int(text.partition("<d:nresults>")[2].partition("</d:nresults>")[0] or 100)
        if "<oc:fileid/>" in where:
            selected = [name for name, node in account.tree.items() if str(node.file_id) == literal]
        else:
            phrase = literal[1:-1].replace("\\%", "%").replace("\\_", "_").replace("\\\\", "\\")
            selected = [
                name
                for name in account.tree
                if name != "/" and phrase.lower() in name.rpartition("/")[2].lower()
            ]
        selected.sort(key=lambda name: name.rpartition("/")[2].lower())
        return self._multistatus(credentials[0], account, selected[:limit])

    def _chunked(self, method: str, raw: str, headers: dict[str, str], body: bytes) -> Reply:
        """Metoda odtwarza przesyłanie kawałkami Nextcloud (chunking v2)."""
        user, _, rest = unquote(urlsplit(raw).path).removeprefix(UPLOADS_PREFIX).partition("/")
        account = self.accounts.get(user)
        if account is None or self._user(headers) != (user, account.password):
            return 401, {}, b""
        upload_id, _, part = rest.strip("/").partition("/")
        chunks = account.uploads.get(upload_id)
        if method == "MKCOL" and not part:
            if chunks is not None:
                return 405, {}, b""
            account.uploads[upload_id] = {}
            return 201, {}, b""
        if chunks is None:
            return 404, {}, b""
        if method == "PUT" and part.isdigit() and 1 <= int(part) <= 10000:
            chunks[int(part)] = body
            return 201, {}, b""
        if method == "PROPFIND" and not part:
            return self._chunk_listing(user, upload_id, chunks)
        if method == "DELETE" and not part:
            del account.uploads[upload_id]
            return 204, {}, b""
        if method == "MOVE" and part == ".file":
            return self._assemble(user, account, upload_id, headers)
        return 405, {}, b""

    def _chunk_listing(self, user: str, upload_id: str, chunks: dict[int, bytes]) -> Reply:
        base = f"{UPLOADS_PREFIX}{user}/{upload_id}/"
        folder = (
            f"<d:response><d:href>{quote(base)}</d:href><d:propstat><d:prop>"
            "<d:resourcetype><d:collection/></d:resourcetype></d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )
        responses = [folder]
        responses += [
            f"<d:response><d:href>{quote(base + str(number))}</d:href><d:propstat><d:prop>"
            f"<d:resourcetype/><d:getcontentlength>{len(content)}</d:getcontentlength>"
            "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
            for number, content in sorted(chunks.items())
        ]
        document = '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">' + "".join(responses)
        return (
            207,
            {"Content-Type": "application/xml; charset=utf-8"},
            (document + "</d:multistatus>").encode(),
        )

    def _assemble(
        self, user: str, account: Account, upload_id: str, headers: dict[str, str]
    ) -> Reply:
        content = b"".join(part for _, part in sorted(account.uploads[upload_id].items()))
        total = headers.get("oc-total-length")
        if total is not None and int(total) != len(content):
            return 400, {}, b""
        target = self._destination(user, headers)
        parent = account.tree.get(_parent(target))
        if parent is None or parent.content is not None:
            return 409, {}, b""
        current = account.tree.get(target)
        previous = len(current.content or b"") if current else 0
        if account.quota is not None and self._used(account) - previous + len(content) > (
            account.quota
        ):
            return 507, {}, b""
        node = self._node(content)
        if current is not None:
            node.file_id = current.file_id
        account.tree[target] = node
        del account.uploads[upload_id]
        reply_headers = {"ETag": f'"{node.etag}"', "OC-FileId": str(node.file_id)}
        return (204 if current else 201), reply_headers, b""

    def account_files(self, user: str) -> dict[str, Any]:
        """Metoda zwraca drzewo konta: ścieżka i treść (``None`` dla folderu)."""
        return {path: node.content for path, node in self.accounts[user].tree.items()}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
