from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.security import get_current_user
from app.db.models import User
from app.schemas.User import UserCreate, UserResponse, UserLogin
from app.core.security import hash_password, verify_password, create_access_token
from sqlalchemy import select

router = APIRouter(prefix="/auth")


@router.post("/register/user", response_model=UserResponse)
async def register_student(data: UserCreate, session: AsyncSession = Depends(get_db)):
    existing = await session.execute(
        select(User).where(User.email == data.email)
    )
    user = existing.scalar_one_or_none()
    if user:
        raise HTTPException(status_code=400, detail="Email already exists")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role,
        is_active=True
    )
    session.add(user)

    try:
        await session.commit()
        await session.refresh(user)

        return UserResponse(
            id=user.id,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at
        )

    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.post("/login")
async def login(
    data: UserLogin,
    response: Response,
    session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(User).where(User.email == data.email)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token({"user_id": user.id})

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
    )

    return {
        "message": "Logged in",
        "user": UserResponse.from_orm(user),
    }


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "Logged out"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
