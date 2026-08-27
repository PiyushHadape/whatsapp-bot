from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session
from typing import Optional

from ..database import get_db
from ..schemas.auth import UserCreate, UserLogin, UserResponse
from ..services.auth_service import get_auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Simple session storage (will be replaced with JWT later)
# In production, use Redis or database-backed sessions
_sessions = {}

def get_current_user_id(request: Request) -> Optional[int]:
    """Get current user ID from session"""
    session_id = request.cookies.get("session_id")
    if session_id and session_id in _sessions:
        return _sessions[session_id]
    return None

def require_auth(request: Request) -> int:
    """Require authentication"""
    user_id = get_current_user_id(request)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    return user_id


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    auth_service = get_auth_service()
    
    user, error = auth_service.create_user(db, user_data)
    
    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )
    
    return user


@router.post("/login")
def login(login_data: UserLogin, response: Response, db: Session = Depends(get_db)):
    """Login user"""
    auth_service = get_auth_service()
    
    user, error = auth_service.authenticate_user(db, login_data)
    
    if error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error
        )
    
    # Create simple session (will be replaced with JWT)
    import uuid
    session_id = str(uuid.uuid4())
    _sessions[session_id] = user.id
    
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="lax",
        max_age=86400 * 7  # 7 days
    )
    
    return {
        "success": True,
        "message": "Login successful",
        "user": UserResponse.model_validate(user)
    }


@router.post("/logout")
def logout(request: Request, response: Response):
    """Logout user"""
    session_id = request.cookies.get("session_id")
    
    if session_id and session_id in _sessions:
        del _sessions[session_id]
    
    response.delete_cookie("session_id")
    
    return {"success": True, "message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Get current authenticated user"""
    user_id = require_auth(request)
    
    auth_service = get_auth_service()
    user = auth_service.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.get("/check")
def check_auth(request: Request):
    """Check if user is authenticated"""
    user_id = get_current_user_id(request)
    return {"authenticated": user_id is not None, "user_id": user_id}
