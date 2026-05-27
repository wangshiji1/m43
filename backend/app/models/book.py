from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    author = Column(String(100), index=True)
    dynasty = Column(String(50), index=True)
    description = Column(Text)
    category = Column(String(100), index=True)
    is_public = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    versions = relationship("BookVersion", back_populates="book", cascade="all, delete-orphan")


class BookVersion(Base):
    __tablename__ = "book_versions"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    version_name = Column(String(100), nullable=False)
    dynasty = Column(String(50), index=True)
    source = Column(String(255))
    description = Column(Text)
    language = Column(String(50), default="zh-CN")
    is_original = Column(Boolean, default=False)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    book = relationship("Book", back_populates="versions")
    pages = relationship("Page", back_populates="version", cascade="all, delete-orphan")
    annotations = relationship("Annotation", back_populates="version", cascade="all, delete-orphan")


class Page(Base):
    __tablename__ = "pages"

    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("book_versions.id"), nullable=False)
    page_number = Column(Integer, nullable=False)
    image_path = Column(String(255))
    ocr_text = Column(Text)
    corrected_text = Column(Text)
    ocr_confidence = Column(JSON)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    version = relationship("BookVersion", back_populates="pages")


class Annotation(Base):
    __tablename__ = "annotations"

    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("book_versions.id"), nullable=False)
    page_id = Column(Integer, ForeignKey("pages.id"))
    start_position = Column(Integer)
    end_position = Column(Integer)
    text = Column(Text, nullable=False)
    annotation_type = Column(String(50))
    comment = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    version = relationship("BookVersion", back_populates="annotations")
