import time
from typing import List, Dict, Tuple, Optional
from difflib import SequenceMatcher
from diff_match_patch import diff_match_patch
from sqlalchemy.orm import Session
from app.models.book import BookVersion, Page
from app.schemas.comparison import (
    ComparisonRequest, ComparisonResponse, PageDiff, DiffSegment,
    CharComparisonResponse, CharacterDiff
)
from .variant_char_service import VariantCharService


class ComparisonService:
    def __init__(self, db: Session):
        self.db = db
        self.dmp = diff_match_patch()
        self.variant_service = VariantCharService()

    def compare_versions(self, request: ComparisonRequest) -> ComparisonResponse:
        start_time = time.time()

        version1 = self.db.query(BookVersion).filter(BookVersion.id == request.version1_id).first()
        version2 = self.db.query(BookVersion).filter(BookVersion.id == request.version2_id).first()

        if not version1 or not version2:
            return ComparisonResponse(
                success=False,
                version1_name=version1.version_name if version1 else "未知",
                version2_name=version2.version_name if version2 else "未知",
                page_diffs=[],
                overall_similarity=0.0,
                total_differences=0,
                processing_time=time.time() - start_time
            )

        query1 = self.db.query(Page).filter(Page.version_id == version1.id).order_by(Page.page_number)
        query2 = self.db.query(Page).filter(Page.version_id == version2.id).order_by(Page.page_number)

        if request.pages:
            query1 = query1.filter(Page.page_number.in_(request.pages))
            query2 = query2.filter(Page.page_number.in_(request.pages))

        pages1 = query1.all()
        pages2 = query2.all()

        page_map1 = {p.page_number: p for p in pages1}
        page_map2 = {p.page_number: p for p in pages2}

        all_page_numbers = sorted(set(list(page_map1.keys()) + list(page_map2.keys())))

        page_diffs = []
        total_similarity = 0.0
        total_differences = 0
        valid_pages = 0

        for page_num in all_page_numbers:
            page1 = page_map1.get(page_num)
            page2 = page_map2.get(page_num)

            if page1 and page2:
                text1 = page1.corrected_text or page1.ocr_text or ""
                text2 = page2.corrected_text or page2.ocr_text or ""

                if request.compare_type == "char":
                    diff_result = self._compare_characters(text1, text2)
                else:
                    diff_result = self._compare_text(text1, text2)

                page_diffs.append(PageDiff(
                    page_number=page_num,
                    page1_id=page1.id,
                    page2_id=page2.id,
                    diffs=diff_result["segments"],
                    similarity=diff_result["similarity"]
                ))
                total_similarity += diff_result["similarity"]
                total_differences += diff_result["diff_count"]
                valid_pages += 1
            elif page1:
                page_diffs.append(PageDiff(
                    page_number=page_num,
                    page1_id=page1.id,
                    page2_id=-1,
                    diffs=[DiffSegment(type="only_in_v1", content=page1.corrected_text or page1.ocr_text or "")],
                    similarity=0.0
                ))
                total_differences += 1
            else:
                page_diffs.append(PageDiff(
                    page_number=page_num,
                    page1_id=-1,
                    page2_id=page2.id,
                    diffs=[DiffSegment(type="only_in_v2", content=page2.corrected_text or page2.ocr_text or "")],
                    similarity=0.0
                ))
                total_differences += 1

        overall_similarity = total_similarity / valid_pages if valid_pages > 0 else 0.0

        return ComparisonResponse(
            success=True,
            version1_name=version1.version_name,
            version2_name=version2.version_name,
            page_diffs=page_diffs,
            overall_similarity=overall_similarity,
            total_differences=total_differences,
            processing_time=time.time() - start_time
        )

    def _compare_text(self, text1: str, text2: str) -> Dict:
        diffs = self.dmp.diff_main(text1, text2)
        self.dmp.diff_cleanupSemantic(diffs)

        segments = []
        pos1 = 0
        pos2 = 0
        i = 0

        while i < len(diffs):
            op, content = diffs[i]

            if op == 0:
                segments.append(DiffSegment(
                    type="equal",
                    content=content,
                    position1=pos1,
                    position2=pos2
                ))
                pos1 += len(content)
                pos2 += len(content)
                i += 1
            elif op == -1 and i + 1 < len(diffs) and diffs[i + 1][0] == 1:
                delete_content = content
                insert_content = diffs[i + 1][1]

                if len(delete_content) == len(insert_content):
                    variant_segments = self._check_variant_chars(
                        delete_content, insert_content, pos1, pos2
                    )
                    if variant_segments:
                        segments.extend(variant_segments)
                        pos1 += len(delete_content)
                        pos2 += len(insert_content)
                        i += 2
                        continue

                segments.append(DiffSegment(
                    type="delete",
                    content=delete_content,
                    position1=pos1,
                    position2=None
                ))
                pos1 += len(delete_content)

                segments.append(DiffSegment(
                    type="insert",
                    content=insert_content,
                    position1=None,
                    position2=pos2
                ))
                pos2 += len(insert_content)
                i += 2
            elif op == -1:
                segments.append(DiffSegment(
                    type="delete",
                    content=content,
                    position1=pos1,
                    position2=None
                ))
                pos1 += len(content)
                i += 1
            else:
                segments.append(DiffSegment(
                    type="insert",
                    content=content,
                    position1=None,
                    position2=pos2
                ))
                pos2 += len(content)
                i += 1

        normalized1 = self.variant_service.normalize_text(text1)
        normalized2 = self.variant_service.normalize_text(text2)
        similarity = SequenceMatcher(None, normalized1, normalized2).ratio()
        diff_count = sum(1 for s in segments if s.type not in ("equal", "variant"))

        return {
            "segments": segments,
            "similarity": similarity,
            "diff_count": diff_count
        }

    def _check_variant_chars(self, text1: str, text2: str, pos1: int, pos2: int) -> List[DiffSegment]:
        segments = []
        current_equal = []
        current_variant = []
        eq_pos1 = pos1
        eq_pos2 = pos2

        for i, (char1, char2) in enumerate(zip(text1, text2)):
            if char1 == char2:
                if current_variant:
                    segments.append(DiffSegment(
                        type="variant",
                        content="".join(f"{c1}|{c2}" for c1, c2 in current_variant),
                        position1=pos1 + i - len(current_variant),
                        position2=pos2 + i - len(current_variant)
                    ))
                    current_variant = []
                current_equal.append(char1)
            elif self.variant_service.is_variant(char1, char2):
                if current_equal:
                    segments.append(DiffSegment(
                        type="equal",
                        content="".join(current_equal),
                        position1=eq_pos1,
                        position2=eq_pos2
                    ))
                    eq_pos1 += len(current_equal)
                    eq_pos2 += len(current_equal)
                    current_equal = []
                current_variant.append((char1, char2))
            else:
                return None

        if current_equal:
            segments.append(DiffSegment(
                type="equal",
                content="".join(current_equal),
                position1=eq_pos1,
                position2=eq_pos2
            ))
        if current_variant:
            segments.append(DiffSegment(
                type="variant",
                content="".join(f"{c1}|{c2}" for c1, c2 in current_variant),
                position1=pos1 + len(text1) - len(current_variant),
                position2=pos2 + len(text2) - len(current_variant)
            ))

        return segments if any(s.type == "variant" for s in segments) else None

    def _compare_characters(self, text1: str, text2: str) -> Dict:
        segments = []
        current_equal = []
        pos1 = 0
        pos2 = 0

        i = j = 0
        while i < len(text1) and j < len(text2):
            char1 = text1[i]
            char2 = text2[j]

            if char1 == char2:
                current_equal.append(char1)
                i += 1
                j += 1
            elif self.variant_service.is_variant(char1, char2):
                if current_equal:
                    segments.append(DiffSegment(
                        type="equal",
                        content="".join(current_equal),
                        position1=pos1,
                        position2=pos2
                    ))
                    pos1 += len(current_equal)
                    pos2 += len(current_equal)
                    current_equal = []
                segments.append(DiffSegment(
                    type="variant",
                    content=f"{char1}|{char2}",
                    position1=i,
                    position2=j
                ))
                i += 1
                j += 1
            else:
                if current_equal:
                    segments.append(DiffSegment(
                        type="equal",
                        content="".join(current_equal),
                        position1=pos1,
                        position2=pos2
                    ))
                    pos1 += len(current_equal)
                    pos2 += len(current_equal)
                    current_equal = []

                if i + 1 < len(text1) and text1[i + 1] == char2:
                    segments.append(DiffSegment(
                        type="delete",
                        content=char1,
                        position1=i,
                        position2=None
                    ))
                    i += 1
                    pos1 += 1
                elif j + 1 < len(text2) and text2[j + 1] == char1:
                    segments.append(DiffSegment(
                        type="insert",
                        content=char2,
                        position1=None,
                        position2=j
                    ))
                    j += 1
                    pos2 += 1
                else:
                    segments.append(DiffSegment(
                        type="replace",
                        content=f"{char1}→{char2}",
                        position1=i,
                        position2=j
                    ))
                    i += 1
                    j += 1
                    pos1 += 1
                    pos2 += 1

        if current_equal:
            segments.append(DiffSegment(
                type="equal",
                content="".join(current_equal),
                position1=pos1,
                position2=pos2
            ))

        if i < len(text1):
            segments.append(DiffSegment(
                type="delete",
                content=text1[i:],
                position1=i,
                position2=None
            ))

        if j < len(text2):
            segments.append(DiffSegment(
                type="insert",
                content=text2[j:],
                position1=None,
                position2=j
            ))

        similarity = self._calculate_similarity(text1, text2)
        diff_count = sum(1 for s in segments if s.type != "equal")

        return {
            "segments": segments,
            "similarity": similarity,
            "diff_count": diff_count
        }

    def _op_to_type(self, op: int) -> str:
        return {
            -1: "delete",
            0: "equal",
            1: "insert"
        }.get(op, "unknown")

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        if not text1 and not text2:
            return 1.0
        if not text1 or not text2:
            return 0.0

        normalized1 = self.variant_service.normalize_text(text1)
        normalized2 = self.variant_service.normalize_text(text2)

        return SequenceMatcher(None, normalized1, normalized2).ratio()

    def compare_pages_char(self, page1_id: int, page2_id: int) -> CharComparisonResponse:
        page1 = self.db.query(Page).filter(Page.id == page1_id).first()
        page2 = self.db.query(Page).filter(Page.id == page2_id).first()

        if not page1 or not page2:
            return CharComparisonResponse(
                success=False,
                page1_id=page1_id,
                page2_id=page2_id,
                char_diffs=[],
                similarity=0.0,
                variant_count=0
            )

        text1 = page1.corrected_text or page1.ocr_text or ""
        text2 = page2.corrected_text or page2.ocr_text or ""

        char_diffs = []
        variant_count = 0
        pos1 = 0
        pos2 = 0

        while pos1 < len(text1) or pos2 < len(text2):
            if pos1 < len(text1) and pos2 < len(text2):
                char1 = text1[pos1]
                char2 = text2[pos2]

                if char1 == char2:
                    pos1 += 1
                    pos2 += 1
                elif self.variant_service.is_variant(char1, char2):
                    char_diffs.append(CharacterDiff(
                        char1=char1,
                        char2=char2,
                        position1=pos1,
                        position2=pos2,
                        diff_type="variant",
                        is_variant=True,
                        variant_info=self.variant_service.get_variant_info(char1)
                    ))
                    variant_count += 1
                    pos1 += 1
                    pos2 += 1
                else:
                    char_diffs.append(CharacterDiff(
                        char1=char1,
                        char2=char2,
                        position1=pos1,
                        position2=pos2,
                        diff_type="different"
                    ))
                    pos1 += 1
                    pos2 += 1
            elif pos1 < len(text1):
                char_diffs.append(CharacterDiff(
                    char1=text1[pos1],
                    char2=None,
                    position1=pos1,
                    position2=pos2,
                    diff_type="only_in_v1"
                ))
                pos1 += 1
            else:
                char_diffs.append(CharacterDiff(
                    char1=None,
                    char2=text2[pos2],
                    position1=pos1,
                    position2=pos2,
                    diff_type="only_in_v2"
                ))
                pos2 += 1

        similarity = self._calculate_similarity(text1, text2)

        return CharComparisonResponse(
            success=True,
            page1_id=page1_id,
            page2_id=page2_id,
            char_diffs=char_diffs,
            similarity=similarity,
            variant_count=variant_count
        )
