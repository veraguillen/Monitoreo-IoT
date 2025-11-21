from datetime import datetime, timedelta
import logging
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.deps import get_db
from app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user


async def get_current_user_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough privileges"
        )
    return current_user




oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

async def get_user_id(token: str = Depends(oauth2_scheme)) -> int:
    """Extrae el ID del usuario desde el token JWT, verificando si contiene username."""
    
    credentials_exception = HTTPException(
        status_code=401,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        logging.info(f"Token recibido: {token}")  
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        username: str = payload.get("sub")  

        user_id: int = payload.get("user_id")   

        if username is None:
            raise credentials_exception  

        if user_id is None:
            logging.warning(f"El token del usuario '{username}' no contiene un ID.")
            raise HTTPException(status_code=400, detail="El token no contiene un ID válido.")

        logging.info(f"Usuario autenticado: {username} (ID: {user_id})")
        return user_id

    except JWTError:
        logging.error("Error al decodificar el token JWT.")
        raise credentials_exception


async def get_user_role(token: str = Depends(oauth2_scheme)) -> dict:
    """Verifica si el usuario es administrador y devuelve su ID y rol."""
    
    credentials_exception = HTTPException(
        status_code=401,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    forbidden_exception = HTTPException(
        status_code=403,
        detail="Acceso denegado: Se requiere rol de administrador",
    )

    try:
        logging.info(f"Token recibido: {token}")  
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        user_id: int = payload.get("user_id")  
        user_role: str = payload.get("role")

        if user_id is None or user_role is None:
            raise credentials_exception

        logging.info(f"Usuario autenticado: ID={user_id}, Rol={user_role}")

        if user_role.lower() != "administrador":
            logging.warning(f"Acceso denegado para el usuario con ID={user_id} y rol '{user_role}'")
            raise forbidden_exception

        return {"user_id": user_id, "role": user_role} 

    except JWTError:
        logging.error("Error al decodificar el token JWT.")
        raise credentials_exception


# async def get_current_user_admin(
#     current_user: User = Depends(get_current_user)
# ) -> User:
#     if not getattr(current_user, "is_admin", False):
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="The user doesn't have enough privileges"
#         )
#     return current_user



#         )
#     return current_user



