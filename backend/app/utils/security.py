import hashlib
import hmac
import secrets

from app.config import get_settings

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I


def hash_secret(value: str) -> str:
    return hmac.new(get_settings().invitation_pepper.encode(), value.encode(), hashlib.sha256).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


def new_code() -> str:
    raw = "".join(secrets.choice(CODE_ALPHABET) for _ in range(12))
    return f"RDW-{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def normalise_code(value: str) -> str:
    raw = "".join(c for c in value.upper() if c.isalnum()).removeprefix("RDW")
    return f"RDW-{raw[:4]}-{raw[4:8]}-{raw[8:]}"
