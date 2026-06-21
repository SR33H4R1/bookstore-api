from fastapi import Request
from fastapi.responses import JSONResponse

from app.schemas.schemas import ErrorResponse

# Exception classes

class BookNotFoundError(Exception):
    def __init__(self, book_id: int):
        self.book_id = book_id


class DuplicateISBNError(Exception):
    def __init__(self, isbn: str):
        self.isbn = isbn


class BookValidationError(Exception):
    def __init__(self, message: str, details: dict):
        self.message = message
        self.details = details


# Exception Handlers


async def book_not_found_handler(request: Request, exc: BookNotFoundError):
    return JSONResponse(
        status_code=404,
        content=ErrorResponse(
            code="BOOK_NOT_FOUND",
            message=f"Book {exc.book_id} not found",
            details={'book_id': exc.book_id}
        ).model_dump()
    )


async def duplicate_isbn_handler(request: Request, exc: DuplicateISBNError):
    return JSONResponse(
        status_code=400,
        content=ErrorResponse(
            code="DUPLICATE_ISBN",
            message="There is a duplicate ISBN in records",
            details={'ISBN': exc.isbn}
        ).model_dump()
    )


async def book_validation_handler(request: Request, exc: BookValidationError):
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            code="VALIDATION_ERROR",
            message=exc.message,
            details=exc.details
        ).model_dump()
    )


def register_exception_handlers(app):

    app.add_exception_handler(
        BookNotFoundError,
        book_not_found_handler
    )

    app.add_exception_handler(
        DuplicateISBNError,
        duplicate_isbn_handler
    )

    app.add_exception_handler(
        BookValidationError,
        book_validation_handler
    )