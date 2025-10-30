from sqlalchemy import String, ForeignKey, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String, nullable=False)
    last_name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=False)
    confirm_password: Mapped[str] = mapped_column(String, nullable=True)

    role = relationship("Role", back_populates="user",
                        uselist=False, cascade="all, delete-orphan")


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey(
        "users.id", ondelete="CASCADE"), unique=True, nullable=False)

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default='true', nullable=False)
    is_user: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default='true', nullable=False)
    is_admin: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default='false', nullable=False)
    is_super_admin: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default='false', nullable=False)

    user = relationship("User", back_populates="role", uselist=False)
