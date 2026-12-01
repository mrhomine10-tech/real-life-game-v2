import time
from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(
        BigInteger, unique=True, index=True, nullable=False
    )
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    balance: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    energy: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    job_key: Mapped[str] = mapped_column(
        String(32), default="unemployed", nullable=False
    )
    last_work_at: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
