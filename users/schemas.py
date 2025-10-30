from pydantic import BaseModel, ConfigDict, model_validator, Field, EmailStr, field_validator


class RegisterUser(BaseModel):
    """
    Запрос на регистрацию.

    - first_name (str): имя
    - last_name (str): фамилия
    - email (str): почта
    - password (str): пароль
    - confirm_password (str): подтверждение пароля
    """
    first_name: str = Field(..., min_length=2,
                            max_length=50, description="имя")
    last_name: str = Field(..., min_length=2,
                           max_length=50, description="фамилия")
    email: EmailStr = Field(..., description="электронная почта")
    password: str = Field(..., min_length=8,
                          max_length=50, description="пароль")
    confirm_password: str = Field(..., min_length=8,
                                  max_length=50, description="подтверждение пароля")

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode='after')
    def password_match(self):
        if self.password != self.confirm_password:
            raise ValueError('Пароли не совпадают')
        return self


class LoginUser(BaseModel):
    """
    Запрос на вход в аккаунт.

    - email (str): почта
    - password (str): пароль
    """
    email: EmailStr = Field(..., description='электронная почта')
    password: str = Field(..., min_length=8,
                          max_length=50, description='пароль')


class UpdateUser(BaseModel):
    """
    Запрос на обновление информации о пользователе.

    - first_name (str): новое имя
    - last_name (str): новая фамилия
    - email (str): новая почта
    - old_password (str): старый пароль
    - new_password (str): новый пароль
    - confirm_password (str): подтверждение нового пароля
    """
    first_name: str | None = Field(
        None, min_length=2, max_length=50, description="имя")
    last_name: str | None = Field(
        None, min_length=2, max_length=50, description="фамилия")
    email: EmailStr | None = Field(None, description="электронная почта")
    old_password: str | None = Field(
        None, min_length=8, max_length=50, description="текущий пароль")
    new_password: str | None = Field(
        None, min_length=8, max_length=50, description="новый пароль")
    confirm_password: str | None = Field(
        None, min_length=8, max_length=50, description="подтверждение нового пароля")

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode='after')
    def validate_passwords(self):
        if any([self.old_password, self.new_password, self.confirm_password]):
            if not all([self.old_password, self.new_password, self.confirm_password]):
                raise ValueError(
                    'Для смены пароля необходимо указать все поля: старый пароль, новый пароль и подтверждение'
                )
            if self.new_password != self.confirm_password:
                raise ValueError('Новый пароль и подтверждение не совпадают')
        return self


class UpdateRole(BaseModel):
    """
    Запрос на обновление значений существующих полей у пользователя.

    - user_id (int): id пользователя для обновления роли
    - role_name (str): название роли
    - value (int): новое значение (0 или 1)
    """
    user_id: int
    role_name: str
    value: int

    @field_validator("role_name")
    def validate_role_name(cls, v):
        allowed = {"is_admin", "is_super_admin"}
        if v not in allowed:
            raise ValueError("Недопустимое название роли")
        return v

    @field_validator("value")
    def validate_value(cls, v):
        if v not in (0, 1):
            raise ValueError("Новое значение должно быть 0 или 1")
        return v
