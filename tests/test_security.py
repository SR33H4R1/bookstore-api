from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from app.core import security


def test_password_hash_roundtrip() -> None:
    hashed = security.hash_password("s3cret-pass")
    assert hashed != "s3cret-pass"
    assert security.verify_password("s3cret-pass", hashed)
    assert not security.verify_password("wrong-pass", hashed)


def test_access_token_roundtrip() -> None:
    token = security.create_access_token("alice", "user")
    payload = security.decode_jwt(token)
    assert payload["sub"] == "alice"
    assert payload["role"] == "user"
    assert payload["type"] == "bearer"


def test_refresh_token_has_refresh_type() -> None:
    token = security.create_refresh_token("alice", "admin")
    payload = security.decode_jwt(token)
    assert payload["type"] == "refresh"


def test_tampered_signature_rejected() -> None:
    token = security.create_access_token("alice", "user")
    head, body, sig = token.split(".")
    tampered = f"{head}.{body}.{sig[:-2]}AA" if len(sig) > 2 else token + "AA"
    with pytest.raises(HTTPException):
        security.decode_jwt(tampered)


def test_malformed_token_rejected() -> None:
    with pytest.raises(HTTPException):
        security.decode_jwt("not-a-valid-jwt")


def test_expired_token_rejected() -> None:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "alice",
        "role": "user",
        "type": "bearer",
        "iat": int((now - timedelta(hours=2)).timestamp()),
        "exp": int((now - timedelta(hours=1)).timestamp()),
    }
    expired = security.create_jwt(payload)
    with pytest.raises(HTTPException):
        security.decode_jwt(expired)
