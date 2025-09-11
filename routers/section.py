# FILE: routers/section.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from database import get_db
from models.section import Section
from utils.auth_utils import decode_access_token

router = APIRouter(prefix="/sections", tags=["Sections"])


# --- Schemas ---
class SectionCreate(BaseModel):
    name: str

class SectionResponse(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True


# --- Routes ---
@router.post("/", response_model=SectionResponse)
def create_section(request: SectionCreate, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can create sections")

    section = Section(name=request.name)
    db.add(section)
    db.commit()
    db.refresh(section)
    return section


@router.get("/", response_model=List[SectionResponse])
def get_sections(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    return db.query(Section).all()
