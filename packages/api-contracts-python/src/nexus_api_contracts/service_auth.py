# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/service_auth.py
# Responsibility:   Implements service_auth.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Token usługi `client_credentials` z `private_key_jwt` (RFC 7523), overview.md, załącznik „Uwierzytelnianie między usługami”."""

import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jwt

from nexus_api_contracts.http_transport import post_form
from nexus_api_contracts.scopes import audience_for, internal_scope

ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
ASSERTION_LIFETIME_SECONDS = 60
CACHE_MARGIN_SECONDS = 60

Transport = Callable[[str, Mapping[str, str]], Mapping[str, Any]]


class ServiceTokenError(RuntimeError):
    pass


@dataclass
class _CachedToken:
    value: str
    expires_at: float


class ServiceTokenClient:
    """Pobiera i pamięta tokeny usługi: jeden na odbiorcę, do 60 s przed wygaśnięciem."""

    def __init__(
        self,
        *,
        client_id: str,
        private_key_pem: bytes,
        key_id: str,
        token_url: str,
        transport: Transport = post_form,
        clock: Callable[[], float] = time.time,
    ):
        self._client_id = client_id
        self._private_key = private_key_pem
        self._key_id = key_id
        self._token_url = token_url
        self._transport = transport
        self._clock = clock
        self._cache: dict[str, _CachedToken] = {}

    @classmethod
    def from_key_file(cls, key_path: Path, **kwargs: Any) -> "ServiceTokenClient":
        return cls(private_key_pem=key_path.read_bytes(), **kwargs)

    def build_assertion(self) -> str:
        now = int(self._clock())
        claims = {
            "iss": self._client_id,
            "sub": self._client_id,
            "aud": self._token_url,
            "iat": now,
            "exp": now + ASSERTION_LIFETIME_SECONDS,
            "jti": str(uuid.uuid4()),
        }
        return jwt.encode(
            claims, self._private_key, algorithm="ES256", headers={"kid": self._key_id}
        )

    def token_for(self, service_id: str) -> str:
        cached = self._cache.get(service_id)
        if cached and self._clock() < cached.expires_at - CACHE_MARGIN_SECONDS:
            return cached.value
        response = self._transport(
            self._token_url,
            {
                "grant_type": "client_credentials",
                "client_assertion_type": ASSERTION_TYPE,
                "client_assertion": self.build_assertion(),
                "scope": internal_scope(service_id),
                "resource": audience_for(service_id),
            },
        )
        token = response.get("access_token")
        lifetime = response.get("expires_in")
        if not isinstance(token, str) or not isinstance(lifetime, int):
            raise ServiceTokenError("odpowiedź punktu tokenów bez access_token albo expires_in")
        self._cache[service_id] = _CachedToken(token, self._clock() + lifetime)
        return token

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
