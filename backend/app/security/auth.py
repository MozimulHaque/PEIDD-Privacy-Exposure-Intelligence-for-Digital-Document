import time, uuid
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError

_ph = PasswordHasher()  # Argon2id by default


def hash_password(pw: str) -> str:
    return _ph.hash(pw)


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, pw)
    except (VerifyMismatchError, InvalidHashError):
        return False


def validate_password_strength(pw: str):
    if len(pw) < 10 or pw.lower() == pw or pw.upper() == pw or not any(c.isdigit() for c in pw):
        raise ValueError("Password needs >=10 chars with upper, lower and a digit.")


def create_token(secret: str, user_id: int, role: str, minutes: int) -> tuple[str, str]:
    jti = uuid.uuid4().hex
    now = int(time.time())
    return jwt.encode({"sub": str(user_id), "role": role, "jti": jti, "iat": now, "exp": now + minutes * 60},
                      secret, algorithm="HS256"), jti


def decode_token(secret: str, token: str) -> dict:
    return jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub", "jti"]})


class LoginThrottle:
    """In-memory brute-force protection (per email). Use Redis for multi-process deployments."""
    def __init__(self, max_fail=5, window=300):
        self.max_fail, self.window, self.fails = max_fail, window, {}

    def blocked(self, key: str) -> bool:
        now = time.time()
        self.fails[key] = [t for t in self.fails.get(key, []) if now - t < self.window]
        return len(self.fails[key]) >= self.max_fail

    def record_failure(self, key: str):
        self.fails.setdefault(key, []).append(time.time())

    def reset(self, key: str):
        self.fails.pop(key, None)
