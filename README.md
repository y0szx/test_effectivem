# Система аутентификации и авторизации

## Быстрый запуска

```bash
# Клонировать репозиторий
git clone https://github.com/y0szx/test_effectivem.git
cd test_effectivem

# Запустить проект
docker-compose up --build

# API доступно на http://localhost:8000
# Документация и тестирование с помощью Swagger UI: http://localhost:8000/docs
```

## База данных

База данных состоит из двух таблиц: `users` и `roles`, которые связаны между собой.

Таблица `users`:

```
id: int
first_name: str
last_name: str
email: str
password: str
confirm_password: str
```

Таблица `roles`:

```
id: int
user_id: int, ForeignKey(users.id)

is_active: bool
is_user: bool
is_admin: bool
is_super_admin: bool
```

## Доступные эндпоинты

- `/auth/register/` - регистрация пользователя;
- `/auth/login/` - вход в аккаунт, создание jwt-токена и помещение его в cookies;
- `/auth/logout/` - выход из аккаунта **(доступно всем пользователям, вошедшим в аккаунт)**;
- `/auth/me/` - получение информации о пользователе **(доступно всем пользователям, вошедшим в аккаунт)**;
- `/auth/all_users/` - получение информации о всех пользователях, зарегистрированных в системе **(доступно только админам и супер-админам)**;
- `/auth/delete/` - "мягкое" удаление аккаунта. Происходит logout, пользователь больше не может залогиниться, но при этом в базе учетная запись остается со статусом is_active=False **(доступно всем пользователям, вошедшим в аккаунт)**;
- `/auth/update/` - обновление информации о пользователе **(доступно всем пользователям, вошедшим в аккаунт)**;
- `/auth/roles/` - получение списка всех возможных ролей **(доступно только супер-админам)**;
- `/auth/update_role/` - обновление значений существующих полей у пользователя **(доступно только супер-админам)**;
- `/auth/comments/` - секция комментариев **(доступна всем, даже пользователям, не вошедшим в аккаунт)**;
- `/auth/rules/` - правила регистрации **(доступна всем, даже пользователям, не вошедшим в аккаунт)**;

## Разграничение прав доступа

Если пользователь имеет доступ к ресурсу по вышеописанным прави-лам, ему выдается запрашиваемый ресурс. Если по входящему запросу не удается определить залогиненного пользователя, выдается ошибка 401. Если пользователь определен, но запрашиваемый ресурс ему не доступен 403 ошибка — Forbidden. 

Разграничения прав доступа реализованы с помощью `зависимостей` FastAPI  `(Depends = ...)` и таблица `roles`.

- Пользователям, не вошедшим в свой аккаунт, доступна только секция комментариев (`/auth/comments/`).

- Доступ к страницам для пользователей, вошедших в аккаунт, предоставляется в случае валидного jwt-токена (присваивается при логине):

```Python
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
```

- Доступ к страницам для админов предоставляется в случае валидного jwt-токена (присваивается при логине) и значения true (1) поля `is_admin` таблицы `roles`:

```Python
def get_current_admin_user(current_user: User = Depends(get_current_user)):
    role = current_user.role
    if role and role.is_admin and role.is_active:
        return current_user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                        detail='Недостаточно прав!')
```

- Доступ к страницам для супер-админов предоставляется в случае валидного jwt-токена (присваивается при логине) и значения true (1) поля `is_super_admin` таблицы `roles`:

```Python
def get_current_super_admin_user(current_user: User = Depends(get_current_user)):
    role = current_user.role
    if role and role.is_super_admin and role.is_active:
        return current_user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                        detail='Недостаточно прав!')
```

Таким образом:

- у **не аутентифицированного пользователя** есть доступ только к секции комментариев и правилам регистрации (`/auth/comments/` , `/auth/rules/`), при попытке запроса к другим эндпоинта возникнет ошибка 401 - Unauthorized;

- у **аутентифицированного пользователя** есть доступ ко всем эндпоинтам, кроме `/auth/all_users/`, `/auth/roles/`, `/auth/update_role/` - при попытке запроса к этим эндпоинтам возникнет ошибка 403 - Forbidden;

- у **аутентифицированного пользователя, который является админом** есть доступ ко всем эндпоинтам, кроме `/auth/roles/`, `/auth/update_role/` - при попытке запроса к этим эндпоинтам возникнет ошибка 403 - Forbidden;

- у **аутентифицированного пользователя, который является супер-админом** есть доступ ко всем эндпоинтам.

## Тестирование

API можно протестировать с помощью Swagger UI по адресу `http://localhost:8000/docs`.

Данные для входа в аккаунты:

Обычный пользователь:
```json
{
    "email": "user@example.com",
    "password": "user1234"
}
```

Админ:
```json
{
    "email": "admin@example.com",
    "password": "admin123"
}
```

Супер-админ:
```json
{
    "email": "superadmin@example.com",
    "password": "superadmin"
}
```
