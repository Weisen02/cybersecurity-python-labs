import os
import hashlib
import re
import hmac
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
from typing import List

PBKDF2_ITERATIONS = 100_000
SESSION_TIMEOUT_SEC = 900


class User:
    def __init__(self, username: str, email: str, role: str, active: bool = True):
        self.username = username
        self.email = email
        self.role = role
        self.active = active
        self.__password_hash = None
        self.__password_salt = None

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        pattern = r"^[a-zA-Z][a-zA-Z0-9_]{2,63}@[^\s@]+\.[^\s@]+$"
        if not re.match(pattern, value):
            raise ValueError("Не правильний формат пошти")
        self._email = value

    def set_password(self, password: str):
        self.__password_salt = os.urandom(32)
        self.__password_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), self.__password_salt, PBKDF2_ITERATIONS
        )

    def check_password(self, password: str) -> bool:
        if not self.__password_hash or not self.__password_salt:
            return False

        password_hash_attempt = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), self.__password_salt, PBKDF2_ITERATIONS
        )
        return hmac.compare_digest(self.__password_hash, password_hash_attempt)

    def deactivate(self):
        self.active = False

    def __str__(self):
        status = "Active" if self.active else "Inactive"
        return (
            f"User({self.username}, {self.email}, Role: {self.role}, Status: {status})"
        )


class Admin(User):
    def __init__(
        self,
        username: str,
        email: str,
        role: str = "admin",
        active: bool = True,
        permissions=None,
    ):
        super().__init__(username, email, role, active)
        if permissions is None:
            self.permissions = set()
        else:
            self.permissions = set(permissions)

    def grant_permission(self, permission: str):
        self.permissions.add(permission)

    def revoke_permission(self, permission: str):
        self.permissions.discard(permission)

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def __str__(self):
        status = "Active" if self.active else "Inactive"
        perms = ", ".join(sorted(self.permissions)) if self.permissions else "Немає"

        return f"Admin({self.username}, {self.email}, Role: {self.role}, Status: {status}, Permissions: [{perms}])"


class Session:
    def __init__(self, ip: str):
        self.ip = ip
        current_time = datetime.now(timezone.utc)
        self.login_time = current_time
        self.last_activity = current_time

    def touch(self):
        self.last_activity = datetime.now(timezone.utc)

    def is_active(self, timeout_sec: int) -> bool:
        if timeout_sec <= 0:
            raise ValueError("Таймаут повинен бути більшим за нуль.")

        current_time = datetime.now(timezone.utc)
        time_difference = current_time - self.last_activity
        return time_difference <= timedelta(seconds=timeout_sec)

    def __str__(self) -> str:
        return (
            f"Session(ip='{self.ip}', "
            f"login_time={self.login_time.strftime('%H:%M:%S')}, "
            f"last_activity={self.last_activity.strftime('%H:%M:%S')})"
        )


@dataclass
class LogEntry:
    timestamp: datetime
    username: str
    action: str


class AuditLog:
    def __init__(self):
        self.entries: List[LogEntry] = []

    def add_log(self, username: str, action: str):
        entry = LogEntry(
            timestamp=datetime.now(timezone.utc), username=username, action=action
        )
        self.entries.append(entry)

    def show_all(self):
        if not self.entries:
            print("Журнал аудиту порожній.")
            return

        print("Журнал аудиту")
        for entry in self.entries:
            time_str = entry.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
            print(
                f"[{time_str}] Користувач: {entry.username:<15} | Дія: {entry.action}"
            )


class UserAccount:
    def __init__(self, user, audit_log=None, session=None):
        self._user = user
        self._audit_log = audit_log if audit_log is not None else AuditLog()
        self._session = session

    def login(self, username: str, password: str, ip: str):
        if not self._user.active or self._user.username != username:
            self._audit_log.add_log(username, "login_failure")
            return False

        if self._user.check_password(password):
            self._session = Session(ip)
            self._session.touch()
            self._audit_log.add_log(username, "login_success")
            return True
        else:
            self._audit_log.add_log(username, "login_failure")
            return False

    def is_authenticated(self) -> bool:
        if self._session is not None:
            return self._session.is_active(SESSION_TIMEOUT_SEC)
        return False

    def logout(self):
        if self._session:
            self._audit_log.add_log(self._user.username, "logout")
            self._session = None

    def __getitem__(self, key: str):
        if key == "user":
            return self._user
        elif key == "session":
            return self._session
        elif key == "audit_log":
            return self._audit_log
        else:
            raise KeyError(f"Невідомий ключ: {key}")

    def __setitem__(self, key: str, value):
        if key == "user":
            if type(value).__name__ not in ("User", "Admin"):
                raise TypeError("Значення має бути об'єктом класу User або Admin.")
            self._user = value
        elif key == "session":
            if value is not None and type(value).__name__ != "Session":
                raise TypeError("Значення має бути об'єктом класу Session або None.")
            self._session = value
        elif key == "audit_log":
            if type(value).__name__ != "AuditLog":
                raise TypeError("Значення має бути об'єктом класу AuditLog.")
            self._audit_log = value
        else:
            raise KeyError(f"Невідомий або заборонений ключ: {key}")
