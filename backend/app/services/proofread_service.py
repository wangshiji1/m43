from typing import List, Dict, Tuple, Optional
from app.schemas.ocr import OCRResponse
from .variant_char_service import VariantCharService


class ProofreadService:
    def __init__(self):
        self.variant_service = VariantCharService()

    def proofread_text(self, ocr_text: str, corrected_text: Optional[str] = None) -> Dict:
        if corrected_text is None:
            corrected_text = ocr_text

        suggestions = []
        normalized_text = self.variant_service.normalize_text(corrected_text)

        for i, char in enumerate(corrected_text):
            variant_info = self.variant_service.get_variant_info(char)
            if variant_info["is_variant"]:
                suggestions.append({
                    "position": i,
                    "original_char": char,
                    "suggested_char": variant_info["standard"],
                    "type": "variant",
                    "variants": variant_info["variants"],
                    "confidence": 0.9
                })

        diff_positions = []
        min_len = min(len(ocr_text), len(corrected_text))
        for i in range(min_len):
            if ocr_text[i] != corrected_text[i]:
                diff_positions.append({
                    "position": i,
                    "ocr_char": ocr_text[i],
                    "corrected_char": corrected_text[i]
                })

        return {
            "original_text": ocr_text,
            "corrected_text": corrected_text,
            "normalized_text": normalized_text,
            "suggestions": suggestions,
            "diff_count": len(diff_positions),
            "variant_suggestion_count": len(suggestions),
            "differences": diff_positions
        }

    def suggest_corrections(self, ocr_response: OCRResponse) -> Dict:
        if not ocr_response.success:
            return {"suggestions": [], "error": ocr_response.error}

        suggestions = []
        text = ocr_response.text

        for line in ocr_response.lines:
            for word in line.words:
                if word.confidence < 0.7:
                    char_index = text.find(word.text)
                    if char_index >= 0:
                        for i, char in enumerate(word.text):
                            variant_info = self.variant_service.get_variant_info(char)
                            if variant_info["variants"]:
                                suggestions.append({
                                    "position": char_index + i,
                                    "original_char": char,
                                    "suggested_chars": variant_info["variants"] + [variant_info["standard"]] if variant_info["standard"] else variant_info["variants"],
                                    "ocr_confidence": word.confidence,
                                    "type": "low_confidence"
                                })

        return {
            "text": text,
            "suggestions": suggestions,
            "low_confidence_words": [
                {"text": w.text, "confidence": w.confidence}
                for line in ocr_response.lines
                for w in line.words
                if w.confidence < 0.7
            ],
            "average_confidence": ocr_response.average_confidence
        }

    def get_variant_alternatives(self, char: str) -> Dict:
        return self.variant_service.get_variant_info(char)

    def batch_proofread(self, pages: List[Dict]) -> List[Dict]:
        results = []
        for page in pages:
            result = self.proofread_text(
                page.get("ocr_text", ""),
                page.get("corrected_text")
            )
            result["page_id"] = page.get("page_id")
            results.append(result)
        return results
