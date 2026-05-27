from pydantic import BaseModel
from typing import Optional, List, Dict


class OCRRequest(BaseModel):
    image_path: str
    language: str = "chi_sim"
    psm: int = 6


class OCRWord(BaseModel):
    text: str
    confidence: float
    bbox: List[int]


class OCRLine(BaseModel):
    text: str
    confidence: float
    words: List[OCRWord]


class OCRResponse(BaseModel):
    success: bool
    text: str
    lines: List[OCRLine]
    average_confidence: float
    processing_time: float
    error: Optional[str] = None


class VariantCharRequest(BaseModel):
    char: str


class VariantCharResponse(BaseModel):
    original_char: str
    variants: List[str]
    standard_char: Optional[str] = None
    sources: List[str]
