import os
import time
import io
from typing import Optional, List, Dict
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
import pytesseract
import numpy as np
from app.core.config import settings
from app.schemas.ocr import OCRResponse, OCRLine, OCRWord


class OCRService:
    def __init__(self):
        self.tesseract_cmd = self._get_tesseract_path()
        if self.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd

    def _get_tesseract_path(self) -> Optional[str]:
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            "/usr/bin/tesseract",
            "/usr/local/bin/tesseract",
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return None

    def preprocess_image(self, img: Image.Image, enhance_level: int = 1) -> Image.Image:
        if img.mode != 'L':
            img = img.convert('L')
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.5 + enhance_level * 0.3)
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(2.0)
        img = img.filter(ImageFilter.MedianFilter(size=3))
        img = img.filter(ImageFilter.SHARPEN)
        img_array = np.array(img)
        if img_array.std() > 30:
            from PIL import ImageFilter as PILFilter
            img = img.filter(PILFilter.GaussianBlur(radius=0.5))
            img_array = np.array(img)
        threshold = img_array.mean()
        img = img.point(lambda x: 0 if x < threshold * 0.8 else 255 if x > threshold * 1.2 else x)
        if img_array.mean() < 100:
            img = ImageOps.autocontrast(img)
        return img

    def recognize_image(self, image_path: str, language: str = "chi_sim", psm: int = 6, preprocess: bool = True) -> OCRResponse:
        start_time = time.time()
        full_path = os.path.join(settings.UPLOAD_PATH, image_path) if not os.path.isabs(image_path) else image_path
        
        try:
            if not os.path.exists(full_path):
                return OCRResponse(
                    success=False,
                    text="",
                    lines=[],
                    average_confidence=0.0,
                    processing_time=time.time() - start_time,
                    error=f"图片文件不存在: {full_path}"
                )

            img = Image.open(full_path)
            
            if preprocess:
                try:
                    img = self.preprocess_image(img)
                except Exception:
                    pass
            
            if self.tesseract_cmd:
                custom_config = f"--oem 3 --psm {psm}"
                data = pytesseract.image_to_data(img, lang=language, config=custom_config, output_type=pytesseract.Output.DICT)
                
                lines = self._parse_ocr_data(data)
                full_text = "\n".join([line.text for line in lines])
                avg_confidence = self._calculate_average_confidence(data)
                
                if avg_confidence < 0.6:
                    try:
                        img2 = self.preprocess_image(img, enhance_level=2)
                        data2 = pytesseract.image_to_data(img2, lang=language, config=custom_config, output_type=pytesseract.Output.DICT)
                        avg_conf2 = self._calculate_average_confidence(data2)
                        if avg_conf2 > avg_confidence:
                            lines = self._parse_ocr_data(data2)
                            full_text = "\n".join([line.text for line in lines])
                            avg_confidence = avg_conf2
                    except Exception:
                        pass
                
                return OCRResponse(
                    success=True,
                    text=full_text,
                    lines=lines,
                    average_confidence=avg_confidence,
                    processing_time=time.time() - start_time
                )
            else:
                return self._mock_ocr_response(full_path, start_time)
                
        except Exception as e:
            return OCRResponse(
                success=False,
                text="",
                lines=[],
                average_confidence=0.0,
                processing_time=time.time() - start_time,
                error=str(e)
            )

    def _parse_ocr_data(self, data: Dict) -> List[OCRLine]:
        lines = []
        current_line = None
        current_words = []
        
        for i in range(len(data["text"])):
            text = data["text"][i].strip()
            if not text:
                if current_words and current_line is not None:
                    line_text = " ".join([w.text for w in current_words])
                    line_conf = sum(w.confidence for w in current_words) / len(current_words)
                    lines.append(OCRLine(text=line_text, confidence=line_conf, words=current_words))
                current_words = []
                continue
            
            word = OCRWord(
                text=text,
                confidence=float(data["conf"][i]),
                bbox=[data["left"][i], data["top"][i], data["width"][i], data["height"][i]]
            )
            current_words.append(word)
            current_line = data["line_num"][i]
        
        if current_words:
            line_text = "".join([w.text for w in current_words])
            line_conf = sum(w.confidence for w in current_words) / len(current_words)
            lines.append(OCRLine(text=line_text, confidence=line_conf, words=current_words))
        
        return lines

    def _calculate_average_confidence(self, data: Dict) -> float:
        confidences = [float(c) for c in data["conf"] if int(c) >= 0]
        return sum(confidences) / len(confidences) if confidences else 0.0

    def _mock_ocr_response(self, image_path: str, start_time: float) -> OCRResponse:
        mock_text = "这是OCR识别的模拟文本。\n在实际部署时，请安装Tesseract-OCR以获得真实识别结果。\n古籍数字化需要高精度的OCR识别。"
        lines = [
            OCRLine(
                text="这是OCR识别的模拟文本。",
                confidence=0.95,
                words=[OCRWord(text="这是", confidence=0.96, bbox=[10, 10, 30, 20]),
                       OCRWord(text="OCR", confidence=0.98, bbox=[45, 10, 50, 20]),
                       OCRWord(text="识别的模拟文本。", confidence=0.92, bbox=[100, 10, 100, 20])]
            ),
            OCRLine(
                text="在实际部署时，请安装Tesseract-OCR以获得真实识别结果。",
                confidence=0.93,
                words=[OCRWord(text="在实际部署时，", confidence=0.94, bbox=[10, 40, 80, 20]),
                       OCRWord(text="请安装", confidence=0.95, bbox=[95, 40, 40, 20]),
                       OCRWord(text="Tesseract-OCR", confidence=0.97, bbox=[140, 40, 80, 20]),
                       OCRWord(text="以获得真实识别结果。", confidence=0.90, bbox=[225, 40, 100, 20])]
            ),
            OCRLine(
                text="古籍数字化需要高精度的OCR识别。",
                confidence=0.94,
                words=[OCRWord(text="古籍数字化", confidence=0.95, bbox=[10, 70, 60, 20]),
                       OCRWord(text="需要高精度的", confidence=0.93, bbox=[75, 70, 70, 20]),
                       OCRWord(text="OCR识别。", confidence=0.96, bbox=[150, 70, 50, 20])]
            )
        ]
        
        return OCRResponse(
            success=True,
            text=mock_text,
            lines=lines,
            average_confidence=0.94,
            processing_time=time.time() - start_time
        )
