from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt,
    get_current_user,
    hash_password,
    verify_password,
)
from app.data.data import blacklisted_tokens
from app.db.database import get_db
from app.db.models import User
from app.schemas.schemas import (
    ApiResponse,
    LoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)

router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)


@router.post('/register', status_code=status.HTTP_201_CREATED, response_model=ApiResponse[MessageResponse])
async def register(
        body: RegisterRequest,
        db: AsyncSession = Depends(get_db)
):
    username = body.username
    password = body.password

    query = select(User).where(
        User.username == username
    )

    try:
        result = await db.execute(query)
        existing_user = result.scalar_one_or_none()

        if existing_user is not None:
            raise HTTPException(
                status_code=409,
                detail='Username already exists'
            )

        hashed = hash_password(password)

        new_user = User(
            username=username,
            hashed_password=hashed,
            role='user'
        )

        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

    except IntegrityError:

        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail='Username already exists'
        )

    except OperationalError:

        await db.rollback()

        raise HTTPException(
            status_code=503,
            detail='Database unavailable'
        )

    return ApiResponse(data=MessageResponse(message=f'Registered user :{username}'))


@router.post('/login', status_code=status.HTTP_200_OK, response_model=ApiResponse[TokenResponse])
async def login(
        body: LoginRequest,
        db: AsyncSession = Depends(get_db)
):
    username = body.username
    password = body.password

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
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token(username, user.role)
    refresh_token = create_refresh_token(username, user.role)

    return ApiResponse(data=TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type='bearer'
    ))


@router.post('/refresh', status_code=status.HTTP_200_OK, response_model=ApiResponse[TokenResponse])
async def refresh(
        body: RefreshTokenRequest,
        db: AsyncSession = Depends(get_db)
):
    refresh_token = body.refresh_token

    if refresh_token in blacklisted_tokens:
        raise HTTPException(status_code=401, detail='Token blacklisted')

    pay = decode_jwt(refresh_token)
    username = pay.get('sub')
    typ = pay.get('type')

    if username is None or typ is None:
        raise HTTPException(status_code=401, detail='Invalid token claims')

    if typ != 'refresh':
        raise HTTPException(status_code=401, detail='This is not a refresh token')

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
        raise HTTPException(
            status_code=401,
            detail='User not found'
        )

    access_token = create_access_token(
        user.username,
        user.role)

    return ApiResponse(data=TokenResponse(
        access_token=access_token,
        token_type='bearer'
    ))


@router.post('/logout', status_code=status.HTTP_200_OK, response_model=ApiResponse[MessageResponse])
async def logout(body: RefreshTokenRequest):
    refresh_token = body.refresh_token
    payload = decode_jwt(refresh_token)
    if payload.get('type') != 'refresh':
        raise HTTPException(status_code=401, detail='This is not a refresh token')
    blacklisted_tokens.add(refresh_token)

    return ApiResponse(data=MessageResponse(message='Logged out successfully'))


@router.get('/me', response_model=ApiResponse[MessageResponse])
async def me(user: dict = Depends(get_current_user)):
    return ApiResponse(
        data=MessageResponse(
            message=f"Authenticated as {user.username}"
        )
    )
