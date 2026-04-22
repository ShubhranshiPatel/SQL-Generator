from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.db.models import User
from backend.db.session import get_db
from backend.schemas.auth import TokenResponse, UserCreate, UserLogin, UserRead
from backend.services.auth import AuthService


router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=TokenResponse)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> TokenResponse:
    user = AuthService.register_user(db, payload)
    return AuthService.issue_token(user)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    user = AuthService.authenticate(db, payload.email, payload.password)
    return AuthService.issue_token(user)


@router.get("/auth/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(current_user)
