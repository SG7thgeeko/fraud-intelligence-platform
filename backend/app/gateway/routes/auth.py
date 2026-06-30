"""gateway/routes/auth.py — Authentication endpoints."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.auth.jwt_handler import create_access_token, hash_password, verify_password
from app.gateway.auth.models import User
from app.gateway.auth.rbac import CurrentUser
from app.platform.database.session import get_db_dependency
from app.shared.exceptions import AuthenticationError, NotFoundError

router = APIRouter()
logger = logging.getLogger(__name__)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    role: str
    full_name: str


class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "fraud_analyst"


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db_dependency)):
    """Authenticate and receive a JWT access token."""
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(request.password, user.hashed_password):
        raise AuthenticationError("Invalid email or password.")

    if not user.is_active:
        raise AuthenticationError("Account is deactivated.")

    token = create_access_token({"sub": user.id, "role": user.role})
    logger.info("User login", extra={"email": user.email, "role": user.role})

    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        role=user.role,
        full_name=user.full_name,
    )


@router.get("/me", response_model=dict)
async def get_me(current_user: CurrentUser):
    """Get the authenticated user's profile."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
    }


@router.post("/register", response_model=dict, status_code=201)
async def register_user(
    request: CreateUserRequest,
    db: AsyncSession = Depends(get_db_dependency),
):
    """
    Register a new user account.
    In production, restrict this endpoint to admin role.
    """
    user = User(
        email=request.email,
        hashed_password=hash_password(request.password),
        full_name=request.full_name,
        role=request.role,
    )
    db.add(user)
    return {"message": "User created successfully.", "email": user.email}
