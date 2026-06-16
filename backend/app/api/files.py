import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional
from ..db.session import get_db
from ..db.models import User, UserRole, FileMetadata
from ..core.security import get_current_user, check_role, log_action
from ..core.config import settings

router = APIRouter()

@router.post("/init")
async def init_upload(filename: str, size: int, iv: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    file_record = FileMetadata(
        filename=filename, # Encrypted filename
        size=size,
        iv=iv, # Initialization vector for encryption
        uploader_id=current_user.id,
        team_id=current_user.team_id,
        file_path=os.path.join(settings.STORAGE_PATH, f"{current_user.id}_{filename[:16]}")
    )
    db.add(file_record)
    db.commit()
    db.refresh(file_record)
    return {"file_id": file_record.id}

@router.post("/upload/{file_id}/{chunk_index}")
async def upload_chunk(file_id: str, chunk_index: int, file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    file_record = db.query(FileMetadata).filter(FileMetadata.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Simple chunking: append to file
    os.makedirs(settings.STORAGE_PATH, exist_ok=True)
    mode = "ab" if chunk_index > 0 else "wb"
    with open(file_record.file_path, mode) as f:
        shutil.copyfileobj(file.file, f)
    
    return {"detail": f"Chunk {chunk_index} uploaded"}

@router.post("/complete/{file_id}")
async def complete_upload(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    file_record = db.query(FileMetadata).filter(FileMetadata.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    file_record.is_complete = True
    db.commit()
    return {"detail": "Upload complete"}

@router.get("/download/{file_id}")
async def download_file(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    file_record = db.query(FileMetadata).filter(FileMetadata.id == file_id).first()
    if not file_record or not file_record.is_complete:
        raise HTTPException(status_code=404, detail="File not found or incomplete")
    
    # RBAC: Team members can only download their team's files
    if current_user.role == UserRole.TEAM_MEMBER and file_record.team_id != current_user.team_id:
         raise HTTPException(status_code=403, detail="Not authorized to access this file")
    
    return FileResponse(file_record.file_path, filename=file_record.filename)
