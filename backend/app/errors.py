from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message


def error_body(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, error: AppError) -> JSONResponse:
        return JSONResponse(error_body(error.code, error.message), status_code=error.status_code)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        first_error = error.errors()[0] if error.errors() else {}
        message = validation_message(first_error)
        return JSONResponse(error_body("validation_error", message), status_code=422)

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, error: HTTPException) -> JSONResponse:
        message = (
            error.detail
            if isinstance(error.detail, str)
            else "The request could not be completed."
        )
        code = "not_found" if error.status_code == 404 else "http_error"
        return JSONResponse(error_body(code, message), status_code=error.status_code)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(
            error_body("internal_error", "Something went wrong. Please try again."),
            status_code=500,
        )


def validation_message(error: dict[str, Any]) -> str:
    location = error.get("loc", ())
    field = str(location[-1]).replace("_", " ") if location else "request"
    message = str(error.get("msg", "is invalid"))
    return f"{field.capitalize()} {message}."
