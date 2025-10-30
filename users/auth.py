from jose import jwt
from pydantic import EmailStr
from passlib.context import CryptContext
from datetime import timedelta, timezone, datetime

from users.dao import UsersDAO
from config import get_auth_data


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=30)
    to_encode.update({"exp": expire})
    auth_data = get_auth_data()
    encode_jwt = jwt.encode(
        to_encode, auth_data['secret_key'], algorithm=auth_data['algorithm'])
    return encode_jwt


def authenticate_user(email: EmailStr, password: str):
    user = UsersDAO.find_one(email=email)
    if not user:
        return None

    role = user.role

    if not role or not role.is_active:
        return None

    if not verify_password(password, user.password):
        return None
    return user
