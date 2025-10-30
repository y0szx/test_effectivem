from jose import jwt, JWTError
from datetime import datetime, timezone
from fastapi import Request, HTTPException, status, Depends

from users.dao import UsersDAO, User
from users.auth import get_auth_data


def get_token(request: Request):
    token = request.cookies.get('users_access_token')
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail='Токен не найден')
    return token


def get_current_user(token: str = Depends(get_token)):
    try:
        auth_data = get_auth_data()
        payload = jwt.decode(token, auth_data['secret_key'], algorithms=[
                             auth_data['algorithm']])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail='Токен не валидный!')

    expire = payload.get('exp')
    expire_time = datetime.fromtimestamp(int(expire), tz=timezone.utc)
    if (not expire) or (expire_time < datetime.now(timezone.utc)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail='Токен истек')

    user_id = payload.get('sub')
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail='Не найден ID пользователя')

    user = UsersDAO.find_one(id=int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail='Пользователь не найден')

    return user


def get_current_admin_user(current_user: User = Depends(get_current_user)):
    role = current_user.role
    if role and role.is_admin and role.is_active:
        return current_user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                        detail='Недостаточно прав!')


def get_current_super_admin_user(current_user: User = Depends(get_current_user)):
    role = current_user.role
    if role and role.is_super_admin and role.is_active:
        return current_user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                        detail='Недостаточно прав!')
