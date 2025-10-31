from fastapi import APIRouter, HTTPException, status, Response, Depends

from users.dao import UsersDAO, User
from users.roles import AvailableRoles
from users.jsons import comments, rules
from users.schemas import RegisterUser, LoginUser, UpdateUser, UpdateRole
from users.deps import get_current_user, get_current_admin_user, get_current_super_admin_user
from users.auth import get_password_hash, authenticate_user, create_access_token, verify_password


router = APIRouter(prefix='/auth', tags=['Auth'])


@router.post("/register/")
def register_user(user_data: RegisterUser) -> dict:
    """
    Регистрация пользователя.

    - first_name (str): имя
    - last_name (str): фамилия
    - email (str): почта
    - password (str): пароль
    - confirm_password (str): подтверждение пароля
    """
    user = UsersDAO.find_one(email=user_data.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Пользователь уже существует'
        )
    user_dict = user_data.model_dump()
    user_dict.pop('confirm_password', None)
    user_dict['password'] = get_password_hash(user_data.password)
    UsersDAO.add(**user_dict)
    return {'message': 'Вы успешно зарегистрированы!'}


@router.post("/login/")
def auth_user(response: Response, user_data: LoginUser):
    """
    Аутентификация пользователя.

    - email (str): почта
    - password (str): пароль
    """
    user = UsersDAO.find_one(email=user_data.email)
    if user and not user.role.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Аккаунт деактивирован'
        )

    check = authenticate_user(email=user_data.email,
                              password=user_data.password)
    if check is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Неверная почта или пароль'
        )

    access_token = create_access_token({"sub": str(check.id)})
    response.set_cookie(key="users_access_token",
                        value=access_token, httponly=True)
    return {'access_token': access_token, 'refresh_token': None}


@router.post("/logout/")
def logout_user(response: Response):
    """
    Выход из аккаунта.
    """
    response.delete_cookie(key="users_access_token")
    return {'message': 'Пользователь успешно вышел из системы'}


@router.get("/me/")
def get_me(user_data: User = Depends(get_current_user)):
    """
    Получить информацию о себе.
    """
    return user_data


@router.get("/all_users/")
def get_all_users(user_data: User = Depends(get_current_admin_user)):
    """
    Получить список всех пользователей (доступно только админам и супер админам).
    """
    return UsersDAO.find_all()


@router.post("/delete/")
def delete_user(response: Response, user: User = Depends(get_current_user)):
    """
    "Мягкое" удаление аккаунта.
    """
    if UsersDAO.soft_delete(user.id):
        response.delete_cookie(key="users_access_token")
        return {"message": "Аккаунт успешно деактивирован"}
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Пользователь не найден"
    )


@router.patch("/update")
def update_user(
    user_data: UpdateUser,
    current_user: User = Depends(get_current_user)
):
    """
    Обновление информации пользователя (профиль и/или пароль).

    - first_name (str): новое имя
    - last_name (str): новая фамилия
    - email (str): новая почта
    - old_password (str): старый пароль
    - new_password (str): новый пароль
    - confirm_password (str): подтверждение нового пароля
    """
    update_data = {}

    basic_fields = ['first_name', 'last_name', 'email']
    for field in basic_fields:
        value = getattr(user_data, field)
        if value is not None:
            if field == 'email':
                existing_user = UsersDAO.find_one(email=value)
                if existing_user and existing_user.id != current_user.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Данная почта уже используется другим пользователем"
                    )
            update_data[field] = value

    if user_data.old_password:
        if not verify_password(user_data.old_password, current_user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Неверный текущий пароль"
            )
        update_data['password'] = get_password_hash(user_data.new_password)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нет данных для обновления"
        )

    updated_user = UsersDAO.update_user(current_user.id, **update_data)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    return {"message": "Информация успешно обновлена"}


@router.get("/roles/")
def list_roles(current_user: User = Depends(get_current_super_admin_user)):
    """
    Получение списка всех возможных ролей (доступно только супер-админам).
    """
    return [
        {"role": role.value} for role in AvailableRoles
    ]


@router.patch("/update_role/")
def update_user_role(
        data: UpdateRole,
        current_user: User = Depends(get_current_super_admin_user)):
    """
    Обновление значений существующих полей у пользователя (доступно только супер-админам).

    - user_id (int): id пользователя для обновления роли
    - role_name (str): название роли
    - value (int): новое значение (0 или 1)
    """
    print(current_user.id)
    print(data.user_id)
    if current_user.id == data.user_id and (data.role_name == "is_super_admin" or data.role_name == 'is_admin'):
        raise HTTPException(
            status_code=400,
            detail="Нельзя изменять статус админа или супер-админа для самого себя"
        )

    updated = UsersDAO.update_role(
        user_id=data.user_id,
        role_name=data.role_name,
        value=bool(data.value)
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Пользователь или роль не найдены"
        )

    return {"message": "Роль успешно обновлена"}


@router.get("/comments/")
def get_comments():
    """
    Секция комментариев (доступна всем, даже пользователям, не вошедшим в аккаунт).
    """
    return comments


@router.get("/rules/")
def get_comments():
    """
    Правило регистрации (доступна всем, даже пользователям, не вошедшим в аккаунт).
    """
    return rules
