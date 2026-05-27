from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.book import Page
from app.schemas.ocr import OCRResponse, VariantCharResponse
from app.core.security import get_current_active_user
from app.services.ocr_service import OCRService
from app.services.proofread_service import ProofreadService
from app.services.variant_char_service import VariantCharService

router = APIRouter()
ocr_service = OCRService()
proofread_service = ProofreadService()
variant_service = VariantCharService()


@router.post("/recognize/{page_id}", response_model=OCRResponse)
def recognize_page(
    page_id: int,
    language: str = "chi_sim",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="页面不存在")
    
    if not page.image_path:
        raise HTTPException(status_code=400, detail="页面没有上传图片")
    
    result = ocr_service.recognize_image(page.image_path, language)
    
    if result.success:
        page.ocr_text = result.text
        page.ocr_confidence = {
            "average": result.average_confidence,
            "lines": [
                {
                    "text": line.text,
                    "confidence": line.confidence,
                    "words": [
                        {"text": w.text, "confidence": w.confidence, "bbox": w.bbox}
                        for w in line.words
                    ]
                }
                for line in result.lines
            ]
        }
        page.status = "ocr_done"
        db.commit()
    
    return result


@router.post("/proofread/{page_id}")
def proofread_page(
    page_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="页面不存在")
    
    if not page.ocr_text:
        raise HTTPException(status_code=400, detail="页面没有OCR识别结果")
    
    result = proofread_service.proofread_text(
        page.ocr_text,
        page.corrected_text
    )
    
    return {
        "page_id": page_id,
        **result
    }


@router.post("/proofread/suggest/{page_id}")
def get_proofread_suggestions(
    page_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="页面不存在")
    
    if not page.ocr_text:
        raise HTTPException(status_code=400, detail="页面没有OCR识别结果")
    
    ocr_response = OCRResponse(
        success=True,
        text=page.ocr_text,
        lines=[],
        average_confidence=0.8,
        processing_time=0
    )
    
    if page.ocr_confidence and "lines" in page.ocr_confidence:
        from app.schemas.ocr import OCRLine, OCRWord
        ocr_response.lines = [
            OCRLine(
                text=line["text"],
                confidence=line["confidence"],
                words=[OCRWord(**w) for w in line["words"]]
            )
            for line in page.ocr_confidence["lines"]
        ]
        ocr_response.average_confidence = page.ocr_confidence.get("average", 0.8)
    
    return proofread_service.suggest_corrections(ocr_response)


@router.get("/variant/{char}", response_model=VariantCharResponse)
def get_variant_chars(
    char: str,
    current_user: User = Depends(get_current_active_user)
):
    variants = variant_service.get_variants(char)
    standard = variant_service.get_standard_char(char)
    
    return VariantCharResponse(
        original_char=char,
        variants=variants,
        standard_char=standard if standard != char else None,
        sources=["通用规范汉字表", "异体字表"]
    )


@router.post("/variant/normalize")
def normalize_text(
    text: str,
    current_user: User = Depends(get_current_active_user)
):
    normalized = variant_service.normalize_text(text)
    return {
        "original": text,
        "normalized": normalized
    }


@router.post("/batch/recognize")
def batch_recognize(
    page_ids: list[int],
    language: str = "chi_sim",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    results = []
    for page_id in page_ids:
        try:
            page = db.query(Page).filter(Page.id == page_id).first()
            if page and page.image_path:
                result = ocr_service.recognize_image(page.image_path, language)
                if result.success:
                    page.ocr_text = result.text
                    page.status = "ocr_done"
                    db.commit()
                results.append({"page_id": page_id, "result": result})
        except Exception as e:
            results.append({"page_id": page_id, "error": str(e)})
    
    return {"results": results, "total": len(page_ids), "success": sum(1 for r in results if "result" in r and r["result"].success)}
