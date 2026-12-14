class AppError(Exception):
    def __init__(self, message: str, status: int = 400, code: str = "bad_request", details=None):
        super().__init__(message)
        self.message, self.status, self.code, self.details = message, status, code, details


def not_found(what: str = "Record") -> AppError:
    return AppError(f"{what} not found", 404, "not_found")


def forbidden(message: str = "You do not have permission to do this") -> AppError:
    return AppError(message, 403, "forbidden")


def conflict(message: str) -> AppError:
    return AppError(message, 409, "conflict")
