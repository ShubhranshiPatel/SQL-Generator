from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.core.security import hash_password, token_manager, verify_password
from backend.db.models import User
from backend.schemas.auth import TokenResponse, UserCreate, UserRead


class AuthService:
    @staticmethod
    def register_user(db: Session, payload: UserCreate) -> User:
        existing = db.query(User).filter(User.email == payload.email.lower()).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email already exists.",
            )

        is_first_user = db.query(User).count() == 0
        user = User(
            email=payload.email.lower(),
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role="admin" if is_first_user else "user",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def authenticate(db: Session, email: str, password: str) -> User:
        user = db.query(User).filter(User.email == email.lower(), User.is_active.is_(True)).first()
        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        return user

    @staticmethod
    def issue_token(user: User) -> TokenResponse:
        token = token_manager.create_token(user.id, user.role)
        return TokenResponse(access_token=token, user=UserRead.model_validate(user))
