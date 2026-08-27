from typing import Optional, Tuple
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from datetime import datetime

from ..models.user import User
from ..schemas.auth import UserCreate, UserLogin

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self):
        self.pwd_context = pwd_context
    
    def hash_password(self, password: str) -> str:
        """Hash a password"""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def get_user_by_username(self, db: Session, username: str) -> Optional[User]:
        """Get user by username"""
        return db.query(User).filter(User.username == username.lower()).first()
    
    def get_user_by_email(self, db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return db.query(User).filter(User.email == email.lower()).first()
    
    def get_user_by_id(self, db: Session, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return db.query(User).filter(User.id == user_id).first()
    
    def create_user(self, db: Session, user_data: UserCreate) -> Tuple[Optional[User], Optional[str]]:
        """Create a new user"""
        # Check if username exists
        if self.get_user_by_username(db, user_data.username):
            return None, "Username already exists"
        
        # Check if email exists
        if self.get_user_by_email(db, user_data.email):
            return None, "Email already registered"
        
        # Create user
        hashed_password = self.hash_password(user_data.password)
        
        user = User(
            username=user_data.username.lower(),
            email=user_data.email.lower(),
            password_hash=hashed_password,
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        return user, None
    
    def authenticate_user(self, db: Session, login_data: UserLogin) -> Tuple[Optional[User], Optional[str]]:
        """Authenticate a user by username/email and password"""
        username_or_email = login_data.username_or_email.lower().strip()
        
        # Try to find user by username or email
        user = self.get_user_by_username(db, username_or_email)
        if not user:
            user = self.get_user_by_email(db, username_or_email)
        
        if not user:
            return None, "Invalid username or email"
        
        if not self.verify_password(login_data.password, user.password_hash):
            return None, "Invalid password"
        
        if not user.is_active:
            return None, "Account is deactivated"
        
        return user, None
    
    def update_user_activity(self, db: Session, user: User):
        """Update user's last activity"""
        user.updated_at = datetime.utcnow()
        db.commit()


# Singleton
_auth_service = None

def get_auth_service() -> AuthService:
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service
