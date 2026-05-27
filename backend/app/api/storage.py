from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.core.security import get_current_active_user
from app.services.storage_service import StorageService
from app.models.book import BookVersion, Page, Annotation, Book
from app.models.graph import Entity
import os

router = APIRouter()
storage_service = StorageService()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    folder: str = "",
    current_user: User = Depends(get_current_active_user)
):
    try:
        relative_path, full_path = await storage_service.save_upload_file(file, folder)
        return {
            "success": True,
            "filename": file.filename,
            "path": relative_path,
            "full_path": full_path,
            "size": os.path.getsize(full_path),
            "url": storage_service.get_file_url(relative_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload/batch")
async def upload_files(
    files: List[UploadFile] = File(...),
    folder: str = "",
    current_user: User = Depends(get_current_active_user)
):
    results = []
    for file in files:
        try:
            relative_path, full_path = await storage_service.save_upload_file(file, folder)
            results.append({
                "success": True,
                "filename": file.filename,
                "path": relative_path,
                "size": os.path.getsize(full_path)
            })
        except Exception as e:
            results.append({
                "success": False,
                "filename": file.filename,
                "error": str(e)
            })

    return {
        "total": len(files),
        "success": sum(1 for r in results if r["success"]),
        "results": results
    }


@router.get("/download/{path:path}")
def download_file(
    path: str,
    current_user: User = Depends(get_current_active_user)
):
    full_path = storage_service.get_file_path(path, is_upload=True)
    if not full_path:
        full_path = storage_service.get_file_path(path, is_upload=False)

    if not full_path:
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(full_path, filename=os.path.basename(path))


@router.get("/list")
def list_files(
    folder: str = "",
    is_upload: bool = True,
    current_user: User = Depends(get_current_active_user)
):
    return storage_service.list_files(folder, is_upload)


@router.delete("/{path:path}")
def delete_file(
    path: str,
    is_upload: bool = True,
    current_user: User = Depends(get_current_active_user)
):
    if not storage_service.delete_file(path, is_upload):
        raise HTTPException(status_code=404, detail="文件不存在")
    return {"success": True, "message": "删除成功"}


@router.post("/export/text/{version_id}")
def export_version_text(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")

    pages = db.query(Page).filter(Page.version_id == version_id).order_by(Page.page_number).all()

    full_text = f"# {version.book.title}\n"
    full_text += f"## 版本: {version.version_name}\n"
    if version.description:
        full_text += f"{version.description}\n\n"

    for page in pages:
        full_text += f"\n--- 第 {page.page_number} 页 ---\n\n"
        text = page.corrected_text or page.ocr_text or ""
        full_text += text + "\n"

    filename = f"{version.book.title}_{version.version_name}.txt"
    export_path = storage_service.export_text(full_text, filename, version_id)

    return {
        "success": True,
        "filename": filename,
        "path": export_path,
        "url": storage_service.get_file_url(export_path, is_upload=False)
    }


@router.post("/export/standard/{version_id}")
def export_standard(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")

    book = version.book
    pages = db.query(Page).filter(Page.version_id == version_id).order_by(Page.page_number).all()
    annotations = db.query(Annotation).filter(Annotation.version_id == version_id).all()

    pages_data = [
        {
            "page_number": p.page_number,
            "ocr_text": p.ocr_text,
            "corrected_text": p.corrected_text,
            "image_path": p.image_path
        }
        for p in pages
    ]

    annotations_data = [
        {
            "text": a.text,
            "comment": a.comment,
            "annotation_type": a.annotation_type
        }
        for a in annotations
    ]

    try:
        export_path = storage_service.export_standard_text(
            book_title=book.title,
            version_name=version.version_name,
            pages=pages_data,
            author=book.author or "",
            dynasty=book.dynasty or "",
            description=book.description or "",
            annotations=annotations_data
        )

        return {
            "success": True,
            "format": "standard_text",
            "filename": os.path.basename(export_path),
            "path": export_path,
            "url": storage_service.get_file_url(export_path, is_upload=False)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/tei/{version_id}")
def export_tei(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")

    book = version.book
    pages = db.query(Page).filter(Page.version_id == version_id).order_by(Page.page_number).all()
    annotations = db.query(Annotation).filter(Annotation.version_id == version_id).all()
    entities = db.query(Entity).filter(Entity.entity_type.in_(["person", "place"])).limit(100).all()

    pages_data = [
        {
            "page_number": p.page_number,
            "ocr_text": p.ocr_text,
            "corrected_text": p.corrected_text
        }
        for p in pages
    ]

    annotations_data = [
        {"text": a.text, "comment": a.comment, "annotation_type": a.annotation_type}
        for a in annotations
    ]

    entities_data = [
        {"id": e.id, "name": e.name, "entity_type": e.entity_type, "description": e.description}
        for e in entities
    ]

    try:
        export_path = storage_service.export_tei_xml(
            book_title=book.title,
            version_name=version.version_name,
            pages=pages_data,
            author=book.author or "",
            dynasty=book.dynasty or "",
            description=book.description or "",
            annotations=annotations_data,
            entities=entities_data
        )

        return {
            "success": True,
            "format": "tei_xml",
            "filename": os.path.basename(export_path),
            "path": export_path,
            "url": storage_service.get_file_url(export_path, is_upload=False)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/json/{version_id}")
def export_json(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")

    book = version.book
    pages = db.query(Page).filter(Page.version_id == version_id).order_by(Page.page_number).all()
    annotations = db.query(Annotation).filter(Annotation.version_id == version_id).all()
    entities = db.query(Entity).limit(100).all()

    pages_data = [
        {
            "page_number": p.page_number,
            "image_path": p.image_path,
            "ocr_text": p.ocr_text,
            "corrected_text": p.corrected_text
        }
        for p in pages
    ]

    annotations_data = [
        {
            "id": a.id,
            "page_id": a.page_id,
            "text": a.text,
            "comment": a.comment,
            "annotation_type": a.annotation_type
        }
        for a in annotations
    ]

    entities_data = [
        {
            "id": e.id,
            "name": e.name,
            "entity_type": e.entity_type,
            "description": e.description
        }
        for e in entities
    ]

    try:
        export_path = storage_service.export_json(
            book_title=book.title,
            version_name=version.version_name,
            pages=pages_data,
            author=book.author or "",
            dynasty=book.dynasty or "",
            description=book.description or "",
            annotations=annotations_data,
            entities=entities_data
        )

        return {
            "success": True,
            "format": "json",
            "filename": os.path.basename(export_path),
            "path": export_path,
            "url": storage_service.get_file_url(export_path, is_upload=False)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/package/{version_id}")
def export_package(
    version_id: int,
    include_images: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")

    book = version.book
    pages = db.query(Page).filter(Page.version_id == version_id).order_by(Page.page_number).all()
    annotations = db.query(Annotation).filter(Annotation.version_id == version_id).all()
    entities = db.query(Entity).limit(100).all()

    pages_data = [
        {
            "page_number": p.page_number,
            "image_path": p.image_path,
            "ocr_text": p.ocr_text,
            "corrected_text": p.corrected_text
        }
        for p in pages
    ]

    annotations_data = [
        {
            "id": a.id,
            "page_id": a.page_id,
            "text": a.text,
            "comment": a.comment,
            "annotation_type": a.annotation_type
        }
        for a in annotations
    ]

    entities_data = [
        {
            "id": e.id,
            "name": e.name,
            "entity_type": e.entity_type,
            "description": e.description
        }
        for e in entities
    ]

    image_paths = None
    if include_images:
        image_paths = {}
        for p in pages:
            if p.image_path:
                image_paths[p.page_number] = p.image_path

    try:
        export_path = storage_service.export_package(
            book_title=book.title,
            version_name=version.version_name,
            pages=pages_data,
            author=book.author or "",
            dynasty=book.dynasty or "",
            description=book.description or "",
            annotations=annotations_data,
            entities=entities_data,
            image_paths=image_paths
        )

        return {
            "success": True,
            "format": "zip_package",
            "filename": os.path.basename(export_path),
            "path": export_path,
            "url": storage_service.get_file_url(export_path, is_upload=False),
            "includes": {
                "standard_text": True,
                "tei_xml": True,
                "json": True,
                "images": include_images
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export/formats")
def get_export_formats(current_user: User = Depends(get_current_active_user)):
    return {
        "formats": [
            {
                "id": "standard_text",
                "name": "规范古籍文本",
                "extension": ".txt",
                "description": "带首行缩进、页码标记的规范排版文本，适合阅读和打印"
            },
            {
                "id": "tei_xml",
                "name": "TEI/XML 格式",
                "extension": ".xml",
                "description": "文本编码倡议标准格式，包含实体标注，适合学术交流和数字化保存"
            },
            {
                "id": "json",
                "name": "JSON 结构化数据",
                "extension": ".json",
                "description": "包含元数据、全文、注释和实体的完整结构化数据"
            },
            {
                "id": "package",
                "name": "完整整理包",
                "extension": ".zip",
                "description": "包含上述三种格式文件、README说明及原图的完整数据包"
            }
        ]
    }
