from fastapi import APIRouter

from .cart_router import router as cart_router
from .car_router import router as car_router
from .group_router import router as group_router
from .file_router import router as file_router
from .chat_router import router as chat_router
from .menu_router import router as menu_router
from .product_router import router as product_router
from .product_form_router import router as product_form_router
from .role_router import router as role_router
from .user_router import router as user_router
from .user_form_router import router as user_form_router
from .vacancy_router import router as vacancy_router
from .resume_router import router as resume_router

router = APIRouter(prefix="/api")

router.include_router(user_router)
router.include_router(user_form_router)
router.include_router(menu_router)
router.include_router(role_router)
router.include_router(product_router)
router.include_router(product_form_router)
router.include_router(cart_router)
router.include_router(chat_router)
router.include_router(vacancy_router)
router.include_router(resume_router)

router.include_router(group_router)

router.include_router(file_router)
router.include_router(car_router)
