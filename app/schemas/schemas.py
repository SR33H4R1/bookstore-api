from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field

# constants
T = TypeVar('T')


# Request Models

class AuthorCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    first_name: str = Field(min_length=2)
    last_name: str = Field(min_length=2)
    email: EmailStr

    @computed_field
    @property
    def display_name(self) -> str:
        return f'{self.first_name} {self.last_name}'


class PublisherCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(min_length=2)
    website: str = Field(min_length=2)


class BookCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str = Field(min_length=2)
    author: AuthorCreate
    publisher: PublisherCreate
    price: float = Field(ge=1)
    isbn: str = Field(min_length=13, max_length=13)
    # genre: list[str]
    #
    # @field_validator('genre', mode='after')
    # @classmethod
    # def check_genre(cls, value: list[str]) -> list[str]:
    #
    #     if len(value) > 5:
    #         raise ValueError('Max 5 genre only')
    #
    #     return value
    #
    # @model_validator(mode='after')
    # def genre_price(self):
    #
    #     if any(t.lower() == 'textbook' for t in self.genre) and self.price <= 500:
    #         raise ValueError('Textbooks must be priced above 500.')
    #     return self


class BookUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str | None = Field(default=None, min_length=2)
    price: float | None = Field(default=None, ge=1)

    isbn: str | None = Field(
        default=None,
        min_length=13,
        max_length=13
    )


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    username: str
    password: str = Field(min_length=8)


class RegisterRequest(BaseModel):
    username: str
    password: str = Field(min_length=8)


# Generic wrapper

class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T


# Response Models

class AuthorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    first_name: str
    last_name: str

    @computed_field
    @property
    def display_name(self) -> str:
        return f'{self.first_name} {self.last_name}'


class PublisherResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    website: str


class BookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: AuthorResponse
    price: float


class BookDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: AuthorResponse
    publisher: PublisherResponse
    price: float
    isbn: str
    # genre: list[str]


class BookListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_count: int
    results: list[BookResponse]


class PaginatedBookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_count: int
    has_next: bool
    next_cursor: int | None = None
    results: list[BookResponse]


class TokenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    refresh_token: str | None = None
    token_type: str


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message: str


class ErrorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    message: str
    details: dict | None = None


class HealthResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message: str
    status: str
