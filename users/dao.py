from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from database import Session
from users.models import User, Role


class UsersDAO:
    model = User

    @classmethod
    def add(cls, **values):
        with Session() as session:
            with session.begin():
                new_user = cls.model(**values)
                session.add(new_user)
                session.flush()

                role = Role(user_id=new_user.id)
                session.add(role)

                session.commit()
                return new_user

    @classmethod
    def find_one(cls, **filter_by):
        with Session() as session:
            query = select(cls.model).options(
                selectinload(cls.model.role)).filter_by(**filter_by)
            result = session.execute(query)
            return result.scalar_one_or_none()

    @classmethod
    def find_all(cls):
        with Session() as session:
            query = select(cls.model).options(selectinload(cls.model.role))
            result = session.execute(query)
            return result.scalars().all()

    @classmethod
    def soft_delete(cls, user_id: int):
        with Session() as session:
            user = session.get(cls.model, user_id)

            if not user:
                return False

            role = user.role

            if not role.is_active:
                return True

            role.is_active = False

            try:
                session.commit()
                return True
            except SQLAlchemyError as e:
                session.rollback()
                raise e

    @classmethod
    def update_user(cls, user_id: int, **values):
        with Session() as session:
            with session.begin():
                user = session.get(cls.model, user_id)
                if user:
                    for key, value in values.items():
                        setattr(user, key, value)
                    try:
                        session.commit()
                        return user
                    except SQLAlchemyError as e:
                        session.rollback()
                        raise e
                return None

    @classmethod
    def update_role(cls, user_id: int, role_name: str, value: bool) -> bool:
        with Session() as session:
            user = session.get(cls.model, user_id)
            if not user or not user.role:
                return False

            role = user.role

            if role_name == "is_super_admin" and value:
                role.is_admin = True

            setattr(user.role, role_name, value)

            try:
                session.commit()
                return True
            except SQLAlchemyError:
                session.rollback()
                raise
