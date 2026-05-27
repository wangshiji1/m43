from pydantic import BaseModel
from typing import Optional, List, Dict, Tuple


class ComparisonRequest(BaseModel):
    version1_id: int
    version2_id: int
    pages: Optional[List[int]] = None
    compare_type: str = "char"


class DiffSegment(BaseModel):
    type: str
    content: str
    position1: Optional[int] = None
    position2: Optional[int] = None


class PageDiff(BaseModel):
    page_number: int
    page1_id: int
    page2_id: int
    diffs: List[DiffSegment]
    similarity: float


class ComparisonResponse(BaseModel):
    success: bool
    version1_name: str
    version2_name: str
    page_diffs: List[PageDiff]
    overall_similarity: float
    total_differences: int
    processing_time: float


class CharacterDiff(BaseModel):
    char1: Optional[str]
    char2: Optional[str]
    position1: int
    position2: int
    diff_type: str
    is_variant: bool = False
    variant_info: Optional[Dict] = None


class CharComparisonResponse(BaseModel):
    success: bool
    page1_id: int
    page2_id: int
    char_diffs: List[CharacterDiff]
    similarity: float
    variant_count: int
