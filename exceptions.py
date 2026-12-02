"""Domain errors.

Services raise these instead of returning ``None`` / ``False`` so the API can
answer with a meaningful HTTP status and message. ``main.py`` maps every
``AppError`` to a JSON response of the form ``{"detail": "..."}``.
"""


class AppError(Exception):
    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class BadRequestError(AppError):
    status_code = 400


class AuthenticationError(AppError):
    status_code = 401


class PermissionDeniedError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class PaymentRequiredError(AppError):
    status_code = 402
