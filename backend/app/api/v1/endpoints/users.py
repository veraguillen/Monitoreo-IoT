from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.models.user import User
from app.schemas.user import UserOut, UserUpdateRole
from app.core.deps import get_db
from app.core.security import get_current_user_admin, get_user_role

router = APIRouter()

@router.get("/", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db), 
current_user: User = Depends(get_user_role)):

    users = db.query(User).all()
    return users

@router.put("/{username}/role", response_model=UserOut)
def update_user_role(username: str, role_update: UserUpdateRole, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_admin)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.role = role_update.role
    db.commit()
    db.refresh(user)
    return user