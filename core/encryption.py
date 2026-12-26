import base64
import hashlib

try:
    from cryptography.fernet import Fernet, InvalidToken
except ImportError:
    Fernet = InvalidToken = None

MISSING = "cryptography"


def _cipher(password: str):
    if Fernet is None:
        raise ValueError(MISSING)
    digest = hashlib.sha256(password.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt(text: str, password: str) -> str:
    return _cipher(password).encrypt(text.encode()).decode()


def decrypt(token: str, password: str) -> str:
    cipher = _cipher(password)
    try:
        return cipher.decrypt(token.strip().encode()).decode()
    except (InvalidToken, ValueError, TypeError) as errore:
        raise ValueError("invalid") from errore
