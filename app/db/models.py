from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Table
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


book_tags = Table(
    'book_tags',
    Base.metadata,

    Column(
        'book_id',
        ForeignKey('books.id'),
        primary_key=True
    ),

    Column(
        'tag_id',
        ForeignKey('tags.id'),
        primary_key=True
    )
)


class Author(Base):
    __tablename__ = 'authors'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    books: Mapped[list["Book"]] = relationship(
        back_populates='author'
    )


class Publisher(Base):
    __tablename__ = 'publishers'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    website: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    books: Mapped[list["Book"]] = relationship(
        back_populates='publisher'
    )


class Book(Base):
    __tablename__ = 'books'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    price: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    isbn: Mapped[str] = mapped_column(
        String(13),
        unique=True,
        nullable=False
    )

    page_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0'
    )

    author_id: Mapped[int] = mapped_column(
        ForeignKey('authors.id'),
        nullable=False
    )

    publisher_id: Mapped[int] = mapped_column(
        ForeignKey('publishers.id'),
        nullable=False
    )

    author: Mapped["Author"] = relationship(
        back_populates='books'
    )

    publisher: Mapped["Publisher"] = relationship(
        back_populates='books'
    )

    tags: Mapped[list["Tag"]] = relationship(
        secondary=book_tags,
        back_populates='books'
    )

    reviews: Mapped[list["Review"]] = relationship(
        back_populates="book",
        cascade="all, delete-orphan"
    )

    extra_metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        server_default='{}'
    )


class Tag(Base):
    __tablename__ = 'tags'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    books: Mapped[list["Book"]] = relationship(
        secondary=book_tags,
        back_populates='tags'
    )


class Review(Base):
    __tablename__ = 'reviews'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    rating: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    comment: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    book_id: Mapped[int] = mapped_column(
        ForeignKey('books.id'),
        nullable=False
    )

    book: Mapped["Book"] = relationship(
        back_populates="reviews"
    )


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    username: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(50),
        default='user',
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
