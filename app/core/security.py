import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, SECRET_KEY
from app.db.database import get_db
from app.db.models import User

# Security objects
security = HTTPBearer()


# JWT Functions

def create_jwt(payload: dict) -> str:
    header = {'alg': 'HS256', 'typ': 'JWT'}

    def b64encode(data: dict) -> str:
        json_bytes = json.dumps(data, separators=(',', ':')).encode()
        return base64.urlsafe_b64encode(json_bytes).rstrip(b'=').decode()

    header_enc = b64encode(header)
    payload_enc = b64encode(payload)

    message = f'{header_enc}.{payload_enc}'

    signature = hmac.new(
        SECRET_KEY.encode(),
        message.encode(),
        hashlib.sha256
    ).digest()

    signature_enc = base64.urlsafe_b64encode(signature).rstrip(b'=').decode()

    return f'{header_enc}.{payload_enc}.{signature_enc}'


def decode_jwt(token: str) -> dict:
    parts = token.split('.')
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail='Incorrect token structure')

    header_enc, payload_enc, signature_enc = parts

    try:
        padded = payload_enc + '=' * ((4 - len(payload_enc) % 4) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode())
    except (ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=401, detail='Invalid token payload')

    message = f'{header_enc}.{payload_enc}'
    signature = hmac.new(
        SECRET_KEY.encode(),
        message.encode(),
        hashlib.sha256
    ).digest()

    expected_signature = base64.urlsafe_b64encode(signature).rstrip(b'=').decode()

    if not hmac.compare_digest(expected_signature, signature_enc):
        raise HTTPException(status_code=401, detail='Invalid signature. Token has been tampered with')

    exp = payload.get('exp')
    if not isinstance(exp, (int, float)):
        raise HTTPException(status_code=401, detail='Invalid token claims')

    if exp < datetime.now(timezone.utc).timestamp():
        raise HTTPException(status_code=401, detail='Token expired')

    return payload


def create_access_token(username: str, role: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        'sub': username,
        'role': role,
        'type': 'bearer',
        'iat': int(now.timestamp()),
        'exp': int((now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp())
    }

    return create_jwt(payload)


def create_refresh_token(username: str, role: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        'sub': username,
        'role': role,
        'type': 'refresh',
        'iat': int(now.timestamp()),
        'exp': int((now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)).timestamp())
    }

    return create_jwt(payload)


# Dependencies

async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: AsyncSession = Depends(get_db)
):
    token = credentials.credentials
    payload = decode_jwt(token)

    token_type = payload.get('type')
    username = payload.get('sub')

    if token_type is None or username is None:
        raise HTTPException(status_code=401, detail='Invalid token claims')

    if token_type != 'bearer':
        raise HTTPException(status_code=401, detail='Only bearer token can be used for authentication.')

    query = select(User).where(
        User.username == username
    )

    try:
        result = await db.execute(query)
        user = result.scalar_one_or_none()

    except OperationalError:
        raise HTTPException(
            status_code=503,
            detail='Database unavailable'
        )


    if user is None:
        raise HTTPException(status_code=401, detail='User not found.')

    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role == 'admin':
        return user

    raise HTTPException(status_code=403, detail="You don't have access for this operation.")


def hash_password(password: str) ->  str:
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    return hashed.decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())
