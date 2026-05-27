from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.book import Annotation
from app.schemas.book import AnnotationCreate, AnnotationResponse
from app.core.security import get_current_active_user

router = APIRouter()


@router.get("", response_model=List[AnnotationResponse])
def get_annotations(
    version_id: Optional[int] = None,
    page_id: Optional[int] = None,
    annotation_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = db.query(Annotation)
    
    if version_id:
        query = query.filter(Annotation.version_id == version_id)
    if page_id:
        query = query.filter(Annotation.page_id == page_id)
    if annotation_type:
        query = query.filter(Annotation.annotation_type == annotation_type)
    
    annotations = query.offset(skip).limit(limit).all()
    return annotations


@router.post("", response_model=AnnotationResponse, status_code=status.HTTP_201_CREATED)
def create_annotation(
    annotation_data: AnnotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    annotation = Annotation(
        **annotation_data.model_dump(),
        created_by=current_user.id
    )
    db.add(annotation)
    db.commit()
    db.refresh(annotation)
    return annotation


@router.get("/{annotation_id}", response_model=AnnotationResponse)
def get_annotation(
    annotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    annotation = db.query(Annotation).filter(Annotation.id == annotation_id).first()
    if not annotation:
        raise HTTPException(status_code=404, detail="注释不存在")
    return annotation


@router.put("/{annotation_id}", response_model=AnnotationResponse)
def update_annotation(
    annotation_id: int,
    annotation_data: AnnotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    annotation = db.query(Annotation).filter(Annotation.id == annotation_id).first()
    if not annotation:
        raise HTTPException(status_code=404, detail="注释不存在")
    
    if annotation.created_by != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="无权限修改此注释")
    
    update_data = annotation_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(annotation, key, value)
    
    db.commit()
    db.refresh(annotation)
    return annotation


@router.delete("/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_annotation(
    annotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    annotation = db.query(Annotation).filter(Annotation.id == annotation_id).first()
    if not annotation:
        raise HTTPException(status_code=404, detail="注释不存在")
    
    if annotation.created_by != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="无权限删除此注释")
    
    db.delete(annotation)
    db.commit()
    return None


@router.get("/types")
def get_annotation_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from sqlalchemy import func
    result = db.query(Annotation.annotation_type, func.count(Annotation.id)).filter(
        Annotation.annotation_type.isnot(None)
    ).group_by(Annotation.annotation_type).all()
    
    return [
        {"type": r[0] or "default", "count": r[1]}
        for r in result
    ]
