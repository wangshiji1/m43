from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.services.search_service import SearchService

router = APIRouter()


@router.get("/books")
def search_books(
    q: str,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = SearchService(db)
    return service.search_books(q, limit)


@router.get("/pages")
def search_pages(
    q: str,
    version_id: Optional[int] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = SearchService(db)
    return service.search_pages(q, version_id, limit)


@router.get("/entities")
def search_entities(
    q: str,
    entity_type: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = SearchService(db)
    return service.search_entities(q, entity_type, limit)


@router.get("/annotations")
def search_annotations(
    q: str,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = SearchService(db)
    return service.search_annotations(q, limit)


@router.get("/all")
def search_all(
    q: str,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    service = SearchService(db)
    return service.search_all(q, limit)
