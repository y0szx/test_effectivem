from database import Session
from users.models import User, Role
from users.auth import get_password_hash
from sqlalchemy.exc import SQLAlchemyError


def create_users():
    users_data = [
        {
            "email": "user@example.com",
            "first_name": "user",
            "last_name": "user",
            "password": "user1234",
            "role": {"is_user": True, "is_active": True}
        },
        {
            "email": "admin@example.com",
            "first_name": "admin",
            "last_name": "admin",
            "password": "admin123",
            "role": {"is_user": True, "is_active": True, "is_admin": True}
        },
        {
            "email": "superadmin@example.com",
            "first_name": "superadmin",
            "last_name": "superadmin",
            "password": "superadmin",
            "role": {
                "is_user": True,
                "is_active": True,
                "is_admin": True,
                "is_super_admin": True
            }
        }
    ]

    with Session() as session:
        try:
            session.query(Role).delete()
            session.query(User).delete()
            session.commit()

            for data in users_data:
                user = User(
                    email=data["email"],
                    first_name=data["first_name"],
                    last_name=data["last_name"],
                    password=get_password_hash(data["password"])
                )
                session.add(user)
                session.flush()

                role = Role(
                    user_id=user.id,
                    **data["role"]
                )
                session.add(role)

            session.commit()
            print("Пользователи успешно добавлены")

        except SQLAlchemyError as e:
            session.rollback()
            print("Ошибка при добавлении пользователей:", e)
            raise


if __name__ == "__main__":
    create_users()
