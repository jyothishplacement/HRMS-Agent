"""Password hashing and verification for HireDesk authentication."""
import hashlib
import secrets


def hash_password(password: str) -> str:
    """Hash a password with a random salt using SHA-256. Returns 'salt:hash'."""
    salt = secrets.token_hex(16)
    pw_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{pw_hash}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored 'salt:hash' string."""
    if ":" not in stored_hash:
        return False
    salt, expected_hash = stored_hash.split(":", 1)
    actual_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return secrets.compare_digest(actual_hash, expected_hash)
