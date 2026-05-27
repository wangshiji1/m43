from fastapi import APIRouter
from .auth import router as auth_router
from .books import router as books_router
from .ocr import router as ocr_router
from .comparison import router as comparison_router
from .graph import router as graph_router
from .storage import router as storage_router
from .annotations import router as annotations_router
from .search import router as search_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["认证"])
api_router.include_router(books_router, prefix="/books", tags=["古籍管理"])
api_router.include_router(ocr_router, prefix="/ocr", tags=["OCR识别"])
api_router.include_router(comparison_router, prefix="/comparison", tags=["版本比对"])
api_router.include_router(graph_router, prefix="/graph", tags=["知识图谱"])
api_router.include_router(storage_router, prefix="/storage", tags=["文件存储"])
api_router.include_router(annotations_router, prefix="/annotations", tags=["注释管理"])
api_router.include_router(search_router, prefix="/search", tags=["语义检索"])
