import logging

import pymysql
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from interfaces.api import router

app = FastAPI(title="Ogurtsov API")
app.include_router(router)
logger = logging.getLogger(__name__)


@app.exception_handler(ValueError)
def invalid_operation(request: Request, exc: ValueError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(pymysql.IntegrityError)
def integrity_error(request: Request, exc: pymysql.IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Операция нарушает связи или уникальность данных"})


@app.exception_handler(pymysql.DataError)
def invalid_data(request: Request, exc: pymysql.DataError):
    return JSONResponse(status_code=422, content={"detail": "Недопустимое значение поля"})


@app.exception_handler(pymysql.OperationalError)
def database_unavailable(request: Request, exc: pymysql.OperationalError):
    logger.error("Database operation failed: code=%s", exc.args[0] if exc.args else 'unknown')
    return JSONResponse(status_code=503, content={"detail": "База данных временно недоступна"})
