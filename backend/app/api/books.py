from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.book import Book, BookVersion, Page, Annotation
from app.schemas.book import (
    BookCreate, BookUpdate, BookResponse, BookVersionCreate, BookVersionResponse,
    PageResponse, PageUpdate, AnnotationCreate, AnnotationResponse
)
from app.core.security import get_current_active_user
from app.services.storage_service import StorageService

router = APIRouter()
storage_service = StorageService()


@router.get("", response_model=List[BookResponse])
def get_books(
    skip: int = 0,
    limit: int = 100,
    keyword: Optional[str] = None,
    dynasty: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Book)
    
    if keyword:
        query = query.filter(Book.title.contains(keyword) | Book.author.contains(keyword))
    if dynasty:
        query = query.filter(Book.dynasty == dynasty)
    if category:
        query = query.filter(Book.category == category)
    
    books = query.offset(skip).limit(limit).all()
    return books


@router.post("", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(
    book_data: BookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    book = Book(
        **book_data.model_dump(),
        created_by=current_user.id
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.get("/{book_id}", response_model=BookResponse)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    return book


@router.put("/{book_id}", response_model=BookResponse)
def update_book(
    book_id: int,
    book_data: BookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    update_data = book_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(book, key, value)
    
    db.commit()
    db.refresh(book)
    return book


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    db.delete(book)
    db.commit()
    return None


@router.post("/{book_id}/versions", response_model=BookVersionResponse, status_code=status.HTTP_201_CREATED)
def create_version(
    book_id: int,
    version_data: BookVersionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    version = BookVersion(
        **version_data.model_dump(),
        book_id=book_id,
        created_by=current_user.id
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


@router.get("/{book_id}/versions", response_model=List[BookVersionResponse])
def get_book_versions(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    return book.versions


@router.get("/versions/{version_id}", response_model=BookVersionResponse)
def get_version(version_id: int, db: Session = Depends(get_db)):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    return version


@router.post("/versions/{version_id}/pages/upload", status_code=status.HTTP_201_CREATED)
async def upload_page_image(
    version_id: int,
    page_number: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    
    relative_path, full_path = await storage_service.save_upload_file(
        file, f"book_pages/{version_id}"
    )
    
    existing_page = db.query(Page).filter(
        Page.version_id == version_id,
        Page.page_number == page_number
    ).first()
    
    if existing_page:
        existing_page.image_path = relative_path
        db.commit()
        db.refresh(existing_page)
        return existing_page
    
    page = Page(
        version_id=version_id,
        page_number=page_number,
        image_path=relative_path
    )
    db.add(page)
    db.commit()
    db.refresh(page)
    
    return page


@router.get("/versions/{version_id}/pages", response_model=List[PageResponse])
def get_version_pages(version_id: int, db: Session = Depends(get_db)):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    
    pages = db.query(Page).filter(Page.version_id == version_id).order_by(Page.page_number).all()
    return pages


@router.get("/pages/{page_id}", response_model=PageResponse)
def get_page(page_id: int, db: Session = Depends(get_db)):
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="页面不存在")
    return page


@router.put("/pages/{page_id}", response_model=PageResponse)
def update_page(
    page_id: int,
    page_data: PageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="页面不存在")
    
    update_data = page_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(page, key, value)
    
    db.commit()
    db.refresh(page)
    return page
