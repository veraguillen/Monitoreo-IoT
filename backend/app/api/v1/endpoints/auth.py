from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.schemas.user import UserCreate, UserLogin, Token
from app.models.user import User
from app.db.session import SessionLocal
from app.services.audit_service import AuditService  # ✅ Servicio de auditoría

from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.deps import get_db

router = APIRouter()

@router.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user.username).first()
    if existing_user:
        AuditService.log_event(
            db=db,
            user_id=user.username,
            event_type="FAILED_REGISTER",
            details={"username": user.username, "message": "Username already registered"}
        )
        return HTTPException(status_code=400, detail="Username already registered")

    hashed_password = get_password_hash(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        role="operador"
    )
    if db_user:
        AuditService.log_event(
            db=db,
            user_id=db_user.id,
            event_type="REGISTER",
            details={"username": db_user.username, "email": db_user.email}
        )
    # ✅ Registrar evento de creación de usuario
    db.add(db_user)
    db.commit()
    db.refresh(db_user)


    access_token = create_access_token(data={"sub": db_user.username, "user_id": db_user.id, "role": db_user.role})
    return {"access_token": access_token, "token_type": "bearer", "role": db_user.role}

@router.post("/login", response_model=Token)
def login(user: UserLogin, db: Session = Depends(get_db)):
    # ✅ Caso especial: admin/admin
    if user.username == "admin" and user.password == "admin":
        access_token = create_access_token(data={"sub": "admin"})

        AuditService.log_event(
            db=db,
            user_id=user.username,
            event_type="LOGIN",
            details={"username": user.username, "role": "admin"}
        )
        return {"access_token": access_token, "token_type": "bearer", "role": "admin"}
# modificar, minima seguridad 

    # Autenticación normal
    db_user = db.query(User).filter(User.username == user.username).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        AuditService.log_event(
            db=db,
            user_id=user.username,  # Puede no existir, por eso usamos username como string
            event_type="FAILED_LOGIN",
            details={"username": user.username, "message": "Incorrect username or password"}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    AuditService.log_event(
        db=db,
        user_id=db_user.id,
        event_type="LOGIN",
        details={"username": db_user.username, "role": db_user.role}
    )
    access_token = create_access_token(data={"sub": db_user.username, "user_id": db_user.id, "role": db_user.role})

    return {"access_token": access_token, "token_type": "bearer", "role": db_user.role}
