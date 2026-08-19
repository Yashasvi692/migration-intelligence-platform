from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from enum import Enum

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from migration_intelligence.config import settings

security_scheme = HTTPBearer(auto_error=False)

try:
    import jwt as pyjwt

    JWT_AVAILABLE = True
except ImportError:
    pyjwt = None  # type: ignore
    JWT_AVAILABLE = False


SECRET_KEY = getattr(settings, "secret_key", "dev-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


class Role(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    ENGINEER = "engineer"
    VIEWER = "viewer"


class Permission(str, Enum):
    PROJECT_CREATE = "project:create"
    PROJECT_READ = "project:read"
    PROJECT_UPDATE = "project:update"
    PROJECT_DELETE = "project:delete"
    WORKFLOW_EXECUTE = "workflow:execute"
    WORKFLOW_READ = "workflow:read"
    ADMIN_ACCESS = "admin:access"
    FILE_UPLOAD = "file:upload"
    FILE_READ = "file:read"
    FILE_DELETE = "file:delete"
    CONFIG_READ = "config:read"
    CONFIG_WRITE = "config:write"
    METRICS_READ = "metrics:read"
    REPORT_READ = "report:read"
    REPORT_CREATE = "report:create"


ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.ADMIN: {
        Permission.PROJECT_CREATE,
        Permission.PROJECT_READ,
        Permission.PROJECT_UPDATE,
        Permission.PROJECT_DELETE,
        Permission.WORKFLOW_EXECUTE,
        Permission.WORKFLOW_READ,
        Permission.ADMIN_ACCESS,
        Permission.FILE_UPLOAD,
        Permission.FILE_READ,
        Permission.FILE_DELETE,
        Permission.CONFIG_READ,
        Permission.CONFIG_WRITE,
        Permission.METRICS_READ,
        Permission.REPORT_READ,
        Permission.REPORT_CREATE,
    },
    Role.ANALYST: {
        Permission.PROJECT_READ,
        Permission.PROJECT_UPDATE,
        Permission.WORKFLOW_READ,
        Permission.FILE_READ,
        Permission.METRICS_READ,
        Permission.CONFIG_READ,
        Permission.REPORT_READ,
        Permission.REPORT_CREATE,
    },
    Role.ENGINEER: {
        Permission.PROJECT_CREATE,
        Permission.PROJECT_READ,
        Permission.PROJECT_UPDATE,
        Permission.WORKFLOW_EXECUTE,
        Permission.WORKFLOW_READ,
        Permission.FILE_UPLOAD,
        Permission.FILE_READ,
        Permission.CONFIG_READ,
        Permission.REPORT_READ,
        Permission.REPORT_CREATE,
    },
    Role.VIEWER: {
        Permission.PROJECT_READ,
        Permission.WORKFLOW_READ,
        Permission.FILE_READ,
        Permission.METRICS_READ,
    },
}


class User:
    def __init__(
        self,
        id: str,
        username: str,
        role: Role,
        permissions: set[Permission] | None = None,
    ) -> None:
        self.id = id
        self.username = username
        self.role = role
        self.permissions = permissions or ROLE_PERMISSIONS.get(role, set())

    def has_permission(self, permission: Permission) -> bool:
        return permission in self.permissions

    def has_role(self, role: Role) -> bool:
        role_hierarchy = {
            Role.ADMIN: 4,
            Role.ANALYST: 2,
            Role.ENGINEER: 3,
            Role.VIEWER: 1,
        }
        return role_hierarchy.get(self.role, 0) >= role_hierarchy.get(role, 0)


class AuthService:
    def __init__(self) -> None:
        self._users: dict[str, User] = {
            "admin": User(
                id=uuid.uuid4().hex,
                username="admin",
                role=Role.ADMIN,
            ),
        }

    def authenticate(self, username: str, password: str) -> User | None:
        if username == "admin" and password == "admin":
            return self._users["admin"]
        if username == "analyst" and password == "analyst":
            user = self._users.get("analyst")
            if not user:
                user = User(
                    id=uuid.uuid4().hex,
                    username="analyst",
                    role=Role.ANALYST,
                )
                self._users["analyst"] = user
            return user
        if username == "engineer" and password == "engineer":
            user = self._users.get("engineer")
            if not user:
                user = User(
                    id=uuid.uuid4().hex,
                    username="engineer",
                    role=Role.ENGINEER,
                )
                self._users["engineer"] = user
            return user
        if username == "viewer" and password == "viewer":
            user = self._users.get("viewer")
            if not user:
                user = User(
                    id=uuid.uuid4().hex,
                    username="viewer",
                    role=Role.VIEWER,
                )
                self._users["viewer"] = user
            return user
        return None

    def create_token(self, user: User) -> str:
        if not JWT_AVAILABLE:
            return f"mock_token_{user.username}_{user.role.value}"
        payload = {
            "sub": user.id,
            "username": user.username,
            "role": user.role.value,
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        }
        return str(pyjwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM))

    def verify_token(self, token: str) -> User | None:
        if token.startswith("mock_token_"):
            parts = token.split("_")
            if len(parts) >= 3:
                username = parts[2]
                return self._users.get(username)
            return None
        if not JWT_AVAILABLE:
            return None
        try:
            payload = pyjwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            username = payload.get("username", "")
            return self._users.get(username)
        except Exception:
            return None

    def get_user(self, username: str) -> User | None:
        return self._users.get(username)


auth_service = AuthService()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
) -> User | None:
    if credentials is None:
        return None
    return auth_service.verify_token(credentials.credentials)


class RequirePermission:
    def __init__(self, permission: Permission) -> None:
        self.permission = permission

    async def __call__(
        self,
        user: User | None = Depends(get_current_user),
    ) -> User:
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )
        if not user.has_permission(self.permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {self.permission.value}",
            )
        return user


def require_permission(permission: Permission) -> RequirePermission:
    return RequirePermission(permission)
