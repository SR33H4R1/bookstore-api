from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import DATABASE_URL, DB_ECHO

engine = create_async_engine(
    url=DATABASE_URL,
    echo=DB_ECHO,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    connect_args={
        "server_settings": {
            "statement_timeout": "5000"
        }
    },
)

SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    async with SessionLocal() as session:
        yield session
