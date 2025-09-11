# FILE: routers/auth.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from database import get_db
from models.teacher import Teacher
from models.student import Student

router = APIRouter(prefix="/auth", tags=["Auth"])

# Secret key (move to config/env)
SECRET_KEY = "supersecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- Schemas (defined directly here) ---
class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    role: str

# --- Utility Functions ---
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# --- Routes ---
@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticate a user (teacher, student, or admin) and return a JWT token.
    """

    user = None
    role = None

    # Try Teacher
    user = db.query(Teacher).filter(Teacher.email == request.email).first()
    if user and verify_password(request.password, user.hashed_password):
        role = "teacher"

    # Try Student
    if not role:
        user = db.query(Student).filter(Student.email == request.email).first()
        if user and verify_password(request.password, user.hashed_password):
            role = "student"

    # Fake Admin login (temporary, can replace with real Admin model)
    if not role and request.email == "admin@college.com" and request.password == "admin123":
        role = "admin"
        user = {"id": 0, "email": "admin@college.com"}

    if not role:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = create_access_token(data={"sub": str(user["id"] if role=="admin" else user.id), "role": role})
    return {"access_token": access_token, "token_type": "bearer", "role": role}
