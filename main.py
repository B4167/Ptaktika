from fastapi import FastAPI

from interfaces.api import router

app = FastAPI(title="Ogurtsov API")

app.include_router(router)
