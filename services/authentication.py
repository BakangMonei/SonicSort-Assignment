"""Fixed academic login and enforced temporary lockout."""

import hashlib
import hmac
import time


class AuthenticationManager:
    """Authenticate the assignment account with a three-failure lockout."""
    USERNAME = "user123"
    _PASSWORD_DIGEST = hashlib.sha256(b"Givemetheykey123").digest()
    MAX_ATTEMPTS = 3
    LOCKOUT_SECONDS = 300

    def __init__(self, clock=time.monotonic):
        """Initialize counters and inject a clock for deterministic tests."""
        self._clock = clock
        self._failed_attempts = 0
        self._locked_until = 0.0
        self._authenticated = False

    @property
    def authenticated(self) -> bool:
        """Whether the current session has an authenticated user."""
        return self._authenticated

    @property
    def remaining_lockout(self) -> int:
        """Seconds remaining in the active lockout, rounded upward."""
        return max(0, int(self._locked_until - self._clock() + 0.999))

    @property
    def failed_attempts(self) -> int:
        """Number of failed attempts since last successful login."""
        return self._failed_attempts

    def login(self, username: str, password: str) -> tuple[bool, str]:
        """Check credentials and return success plus a user-facing message."""
        if self.remaining_lockout:
            return False, f"Login locked. Try again in {self.remaining_lockout} seconds."
        if self._locked_until and self._clock() >= self._locked_until:
            self._locked_until = 0.0
            self._failed_attempts = 0
        valid_user = isinstance(username, str) and hmac.compare_digest(username, self.USERNAME)
        supplied = hashlib.sha256((password or "").encode("utf-8")).digest()
        valid_password = hmac.compare_digest(supplied, self._PASSWORD_DIGEST)
        if valid_user and valid_password:
            self._failed_attempts = 0
            self._authenticated = True
            return True, "Login successful."
        self._failed_attempts += 1
        if self._failed_attempts >= self.MAX_ATTEMPTS:
            self._locked_until = self._clock() + self.LOCKOUT_SECONDS
            return False, "Three failed attempts. Login locked for five minutes."
        return False, f"Incorrect username or password ({self.MAX_ATTEMPTS - self._failed_attempts} attempts remaining)."

    def logout(self) -> None:
        """End the authenticated session."""
        self._authenticated = False
