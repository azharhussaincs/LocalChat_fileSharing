from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import logging
from ..db.session import get_db
from ..db.models import User, UserRole, Team
from ..core.security import get_current_user, check_role, get_password_hash

router = APIRouter()
logger = logging.getLogger(__name__)

class UserCreate(BaseModel):
    username: str
    password: str
    role: UserRole
    team_id: Optional[str] = None

class UserOut(BaseModel):
    id: str
    username: str
    role: UserRole
    team_id: Optional[str] = None
    class Config:
        from_attributes = True

@router.post("/", response_model=UserOut)
async def create_user(user_in: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(check_role([UserRole.ADMIN, UserRole.TEAM_LEAD]))):
    logger.warning(
        "Create user request received: username=%s role=%s team_id=%r requested_by=%s(%s)",
        user_in.username,
        user_in.role,
        user_in.team_id,
        current_user.username,
        current_user.role,
    )

    existing_user = db.query(User).filter(User.username == user_in.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    role = user_in.role
    team_id = user_in.team_id

    # Team Lead restrictions
    if current_user.role == UserRole.TEAM_LEAD:
        if role not in [UserRole.TEAM_MANAGER, UserRole.TEAM_MEMBER]:
            raise HTTPException(status_code=403, detail="Team Lead can only create Team Manager or Team Member")
        team_id = current_user.team_id

    new_user = User(
        username=user_in.username,
        password_hash=get_password_hash(user_in.password),
        role=role,
        team_id=team_id
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role.value,
        "team_id": current_user.team_id
    }

@router.get("/", response_model=List[UserOut])
async def list_users(db: Session = Depends(get_db), current_user: User = Depends(check_role([UserRole.ADMIN, UserRole.SUPER_USER, UserRole.TEAM_LEAD]))):
    if current_user.role == UserRole.ADMIN or current_user.role == UserRole.SUPER_USER:
        return db.query(User).all()
    
    # Team Lead can only see their team members
    return db.query(User).filter(User.team_id == current_user.team_id).all()

@router.delete("/{user_id}")
async def delete_user(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(check_role([UserRole.ADMIN]))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return {"detail": "User deleted"}
