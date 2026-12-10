from enum import Enum


class Permissions(Enum):
    UserRead = "user:read"
    UserWrite = "user:write"
    UserUpdate = "user:update"
    UserDelete = "user:delete"
    MenuRead = "menu:read"
    MenuWrite = "menu:write"
    MenuUpdate = "menu:update"
    MenuDelete = "menu:delete"
    RoleRead = "role:read"
    RoleWrite = "role:write"
    RoleUpdate = "role:update"
    RoleDelete = "role:delete"
    ProductRead = "product:read"
    ProductWrite = "product:write"
    ProductUpdate = "product:update"
    ProductDelete = "product:delete"
    CartRead = "cart:read"
    CartWrite = "cart:write"
    CartUpdate = "cart:update"
    CartDelete = "cart:delete"
