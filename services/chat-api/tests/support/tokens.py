# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/tokens.py
# Responsibility:   Implements tokens.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klucz ES256, dokument JWKS i tokeny dostępu w formacie `nexus-identity`."""

import json
import time
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import ec

ISSUER = "https://identity.test.invalid"
AUDIENCE = "nexus-chat"
KEY_ID = "test-key"
_KEY = ec.generate_private_key(ec.SECP256R1())
JWKS = {
    "keys": [
        {
            **json.loads(jwt.algorithms.ECAlgorithm.to_jwk(_KEY.public_key())),
            "kid": KEY_ID,
            "alg": "ES256",
        }
    ]
}


def access_token(
    scope: str = "nexus.chat.read nexus.chat.write",
    sub: str = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
    **claims: Any,
) -> str:
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": sub,
        "iat": now,
        "exp": now + 300,
        "scope": scope,
        "client_id": "nexus-chat-web",
        **claims,
    }
    return jwt.encode(payload, _KEY, algorithm="ES256", headers={"kid": KEY_ID, "typ": "at+jwt"})


def bearer(**kwargs: Any) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token(**kwargs)}"}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
