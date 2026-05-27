from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.schemas.comparison import ComparisonRequest, ComparisonResponse, CharComparisonResponse
from app.core.security import get_current_active_user
from app.services.comparison_service import ComparisonService

router = APIRouter()


@router.post("/versions", response_model=ComparisonResponse)
def compare_versions(
    request: ComparisonRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    comparison_service = ComparisonService(db)
    return comparison_service.compare_versions(request)


@router.post("/pages/{page1_id}/{page2_id}", response_model=CharComparisonResponse)
def compare_pages(
    page1_id: int,
    page2_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    comparison_service = ComparisonService(db)
    return comparison_service.compare_pages_char(page1_id, page2_id)


@router.get("/statistics/{version1_id}/{version2_id}")
def get_comparison_statistics(
    version1_id: int,
    version2_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.book import BookVersion, Page
    
    v1 = db.query(BookVersion).filter(BookVersion.id == version1_id).first()
    v2 = db.query(BookVersion).filter(BookVersion.id == version2_id).first()
    
    if not v1 or not v2:
        raise HTTPException(status_code=404, detail="版本不存在")
    
    pages1 = db.query(Page).filter(Page.version_id == version1_id).all()
    pages2 = db.query(Page).filter(Page.version_id == version2_id).all()
    
    page_map1 = {p.page_number: p for p in pages1}
    page_map2 = {p.page_number: p for p in pages2}
    
    common_pages = set(page_map1.keys()) & set(page_map2.keys())
    only_v1 = set(page_map1.keys()) - set(page_map2.keys())
    only_v2 = set(page_map2.keys()) - set(page_map1.keys())
    
    return {
        "version1": {"id": v1.id, "name": v1.version_name, "pages_count": len(pages1)},
        "version2": {"id": v2.id, "name": v2.version_name, "pages_count": len(pages2)},
        "common_pages_count": len(common_pages),
        "only_in_v1_count": len(only_v1),
        "only_in_v2_count": len(only_v2),
        "only_in_v1_pages": list(only_v1),
        "only_in_v2_pages": list(only_v2)
    }
