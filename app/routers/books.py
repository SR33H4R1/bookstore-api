from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette import status

from app.core.security import get_current_user, require_admin
from app.db.database import get_db
from app.db.models import Author, Book, Publisher
from app.dependencies.dependencies import get_pagination, get_sorting
from app.exceptions.exceptions import BookNotFoundError, DuplicateISBNError
from app.schemas.schemas import (
    ApiResponse,
    BookCreate,
    BookDetailResponse,
    BookListResponse,
    BookUpdate,
    PaginatedBookResponse,
)

router = APIRouter(
    prefix="/books",
    tags=["Books"]
)


@router.get('', status_code=status.HTTP_200_OK, response_model=ApiResponse[BookListResponse | PaginatedBookResponse],
            response_model_exclude_none=True)
async def get_books(
        author: str = Query(default=None, min_length=2),
        min_price: float = Query(default=None, ge=1),

        __: dict = Depends(get_current_user),

        sort: dict = Depends(get_sorting),
        pagination: dict = Depends(get_pagination),

        db: AsyncSession = Depends(get_db)
):
    query = select(Book).options(
        selectinload(Book.author),
        selectinload(Book.publisher))

    cursor = pagination.get('cursor')
    limit = pagination.get('limit')

    sort_by = sort.get('sort_by')
    desc = sort.get('desc')

    if cursor is not None and sort_by not in (None, "id"):
        raise HTTPException(
            status_code=400,
            detail="Cursor pagination currently supports only id sorting."
        )

    if author is not None:
        query = query.join(Book.author).where(
            or_(
                Author.first_name.ilike(f"%{author}%"),
                Author.last_name.ilike(f"%{author}%")
            )
        )

    if min_price is not None:
        query = query.where(
            Book.price >= min_price
        )

    if sort_by is not None:

        sort_fields = {
            'id': Book.id,
            'title': Book.title,
            'price': Book.price
        }

        sort_column = sort_fields[sort_by]

        if desc:

            query = query.order_by(
                sort_column.desc()
            )

        else:

            query = query.order_by(
                sort_column.asc()
            )

    if cursor is not None:

        if desc:

            query = query.where(
                Book.id < cursor
            )

        else:

            query = query.where(
                Book.id > cursor
            )

    if cursor is not None:
        query = query.limit(limit + 1)

    else:
        query = query.limit(limit)


    try:

        result = await db.execute(query)

    except OperationalError:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    books = result.scalars().all()

    if cursor is not None:
        has_next = len(books) > limit

        items = books[:limit]

        next_cursor = (
            items[-1].id if has_next and items else None
        )

        return ApiResponse(
            data=PaginatedBookResponse(
                total_count=len(items),
                has_next=has_next,
                next_cursor=next_cursor,
                results=items
            )
        )

    return ApiResponse(
        data=BookListResponse(
            total_count=len(books[:limit]),
            results=books[:limit]
        )
    )


@router.patch('/{book_id}', status_code=status.HTTP_200_OK, response_model=ApiResponse[BookDetailResponse])
async def update_book(
        payload: BookUpdate,
        _: dict = Depends(require_admin),
        db: AsyncSession = Depends(get_db),
        book_id: int = Path(ge=1)
):
    query = select(Book).options(
        selectinload(Book.author),
        selectinload(Book.publisher)
    ).where(
        Book.id == book_id
    )

    try:

        result = await db.execute(query)

    except OperationalError:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    book = result.scalar_one_or_none()

    if book is None:
        raise BookNotFoundError(book_id)

    if payload.title is not None:
        book.title = payload.title

    if payload.price is not None:
        book.price = payload.price

    if payload.isbn is not None:
        book.isbn = payload.isbn

    try:
        await db.commit()
        await db.refresh(book)

    except IntegrityError:
        await db.rollback()
        raise DuplicateISBNError(payload.isbn)

    except OperationalError:
        await db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return ApiResponse(data=book)


@router.post('', status_code=status.HTTP_201_CREATED, response_model=ApiResponse[BookDetailResponse])
async def add_book(
        detail: BookCreate,
        _: dict = Depends(require_admin),
        db: AsyncSession = Depends(get_db)
):
    author = Author(
        first_name=detail.author.first_name,
        last_name=detail.author.last_name,
        email=detail.author.email
    )

    publisher = Publisher(
        name=detail.publisher.name,
        website=detail.publisher.website
    )

    new_book = Book(
        title=detail.title,
        price=detail.price,
        isbn=detail.isbn,

        author=author,
        publisher=publisher
    )

    try:
        db.add(new_book)
        await db.commit()
        await db.refresh(new_book)

    except IntegrityError:
        await db.rollback()
        raise DuplicateISBNError(detail.isbn)

    except OperationalError:

        await db.rollback()

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return ApiResponse(data=new_book)


@router.delete('/{book_id}', status_code=status.HTTP_200_OK, response_model=ApiResponse[BookDetailResponse])
async def delete_book(
        book_id: int = Path(ge=1),
        _: dict = Depends(require_admin),
        db: AsyncSession = Depends(get_db)
):
    query = select(Book).options(
        selectinload(Book.author),
        selectinload(Book.publisher)
    ).where(Book.id == book_id)

    try:

        result = await db.execute(query)

    except OperationalError:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    book = result.scalar_one_or_none()

    if book is None:
        raise BookNotFoundError(book_id)

    try:

        await db.delete(book)
        await db.commit()

    except IntegrityError:

        await db.rollback()
        raise HTTPException(

            status_code=409,
            detail="Book cannot be deleted because related records exist."

        )


    except OperationalError:

        await db.rollback()
        raise HTTPException(

            status_code=503,
            detail="Database unavailable"

        )

    return ApiResponse(data=book)


@router.get('/{book_id}', status_code=status.HTTP_200_OK, response_model=ApiResponse[BookDetailResponse])
async def get_book_by_id(
        __: dict = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        book_id: int = Path(ge=1),
):
    query = select(Book).options(
        selectinload(Book.author),
        selectinload(Book.publisher)
    ).where(
        Book.id == book_id
    )

    try:

        result = await db.execute(query)

    except OperationalError:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    book = result.scalar_one_or_none()

    if book is None:
        raise BookNotFoundError(book_id)

    return ApiResponse(data=book)
