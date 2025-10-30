from enum import Enum


class AvailableRoles(str, Enum):
    IS_ADMIN = "is_admin"
    IS_SUPER_ADMIN = "is_super_admin"
