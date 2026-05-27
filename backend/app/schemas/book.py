from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class BookBase(BaseModel):
    title: str
    author: Optional[str] = None
    dynasty: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    is_public: bool = True


class BookCreate(BookBase):
    pass


class BookUpdate(BookBase):
    title: Optional[str] = None


class BookResponse(BookBase):
    id: int
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    versions: List["BookVersionResponse"] = []

    class Config:
        from_attributes = True


class BookVersionBase(BaseModel):
    version_name: str
    dynasty: Optional[str] = None
    source: Optional[str] = None
    description: Optional[str] = None
    language: str = "zh-CN"
    is_original: bool = False


class BookVersionCreate(BookVersionBase):
    book_id: int


class BookVersionResponse(BookVersionBase):
    id: int
    book_id: int
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    pages: List["PageResponse"] = []

    class Config:
        from_attributes = True


class PageBase(BaseModel):
    page_number: int
    image_path: Optional[str] = None
    ocr_text: Optional[str] = None
    corrected_text: Optional[str] = None
    status: str = "pending"


class PageUpdate(BaseModel):
    corrected_text: Optional[str] = None
    status: Optional[str] = None


class PageResponse(PageBase):
    id: int
    version_id: int
    ocr_confidence: Optional[dict] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AnnotationBase(BaseModel):
    text: str
    annotation_type: Optional[str] = None
    comment: Optional[str] = None
    start_position: Optional[int] = None
    end_position: Optional[int] = None


class AnnotationCreate(AnnotationBase):
    version_id: int
    page_id: Optional[int] = None


class AnnotationResponse(AnnotationBase):
    id: int
    version_id: int
    page_id: Optional[int] = None
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
