from fastapi import APIRouter

from .cart_router import router as cart_router
from .menu_router import router as menu_router
from .product_router import router as product_router
from .role_router import router as role_router
from .user_router import router as user_router

router = APIRouter(prefix="/api", tags=["api"])

router.include_router(user_router, tags=["user"])
router.include_router(menu_router, tags=["menu"])
router.include_router(role_router, tags=["role"])
router.include_router(product_router, tags=["product"])
router.include_router(cart_router, tags=["cart"])
