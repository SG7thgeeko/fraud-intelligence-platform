"""
gateway/auth/rbac.py
Role-Based Access Control (RBAC) FastAPI dependencies.
"""
from __future__ import annotations

import logging
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.auth.jwt_handler import decode_access_token
from app.gateway.auth.models import User
from app.platform.database.session import get_db_dependency
from app.shared.exceptions import AuthenticationError, AuthorizationError

logger = logging.getLogger(__name__)


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db_dependency),
) -> User:
    """Dependency: extract and validate current user from JWT token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise AuthenticationError("Authorization header missing or malformed.")

    token = authorization.split(" ", 1)[1]
    payload = decode_access_token(token)

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Token payload missing 'sub' claim.")

    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))
    user = result.scalar_one_or_none()

    if not user:
        raise AuthenticationError("User not found or account deactivated.")

    return user


def require_role(*roles: str):
    """Dependency factory: require one of the specified roles."""
    async def _check_role(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise AuthorizationError(
                f"Role '{current_user.role}' is not authorised for this action. "
                f"Required: {roles}"
            )
        return current_user
    return _check_role


# Convenience aliases
require_analyst = require_role("fraud_analyst", "compliance", "admin")
require_compliance = require_role("compliance", "admin")
require_admin = require_role("admin")

CurrentUser = Annotated[User, Depends(get_current_user)]
AnalystUser = Annotated[User, Depends(require_analyst)]
