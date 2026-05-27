from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from difflib import SequenceMatcher
from app.models.book import Book, BookVersion, Page, Annotation
from app.models.graph import Entity
from app.schemas.book import BookResponse, PageResponse


CHINESE_SYNONYM_MAP = {
    "说": ["曰", "云", "道", "言", "语"],
    "看": ["观", "望", "视", "览", "察"],
    "去": ["往", "之", "赴", "适", "诣"],
    "来": ["至", "到", "达", "临", "抵"],
    "死": ["亡", "薨", "崩", "卒", "殁", "没"],
    "大": ["巨", "宏", "硕", "庞", "浩"],
    "小": ["微", "细", "纤", "渺", "琐"],
    "好": ["善", "佳", "美", "良", "优"],
    "坏": ["恶", "劣", "糟", "陋", "差"],
    "多": ["众", "繁", "盛", "丰", "伙"],
    "少": ["寡", "稀", "鲜", "罕", "薄"],
    "高": ["崇", "峻", "巍", "隆", "耸"],
    "低": ["卑", "矮", "微", "下", "浅"],
    "快": ["迅", "疾", "速", "捷", "骤"],
    "慢": ["缓", "迟", "徐", "悠", "舒"],
    "书": ["籍", "典", "册", "卷", "编"],
    "写": ["书", "录", "撰", "著", "述"],
    "读": ["诵", "览", "阅", "吟", "讽"],
    "学": ["习", "修", "研", "治", "攻"],
    "王": ["帝", "皇", "君", "主", "公"],
    "官": ["臣", "吏", "僚", "宦", "宰"],
    "民": ["众", "庶", "黎", "黔", "苍"],
    "兵": ["军", "卒", "士", "勇", "卫"],
    "将": ["帅", "领", "督", "统", "率"],
    "山": ["岳", "峰", "峦", "岭", "岗"],
    "水": ["河", "江", "川", "流", "溪"],
    "城": ["都", "邑", "市", "镇", "堡"],
    "国": ["邦", "朝", "代", "廷", "社"],
    "家": ["户", "族", "宗", "门", "房"],
    "天": ["穹", "苍", "昊", "空", "乾"],
    "地": ["土", "壤", "陆", "坤", "舆"],
    "年": ["岁", "载", "祀", "稔", "秋"],
    "月": ["期", "轮", "魄", "蟾", "兔"],
    "日": ["阳", "乌", "曦", "曜", "旭"],
    "夜": ["宵", "暮", "晚", "阑", "夤"],
}


class SearchService:
    def __init__(self, db: Session):
        self.db = db

    def _expand_query_terms(self, query: str) -> List[str]:
        terms = [query]
        for char in query:
            if char in CHINESE_SYNONYM_MAP:
                for synonym in CHINESE_SYNONYM_MAP[char]:
                    expanded = query.replace(char, synonym)
                    if expanded not in terms:
                        terms.append(expanded)
        return terms

    def _calculate_relevance(self, text: str, query_terms: List[str]) -> float:
        if not text:
            return 0.0

        score = 0.0
        text_lower = text.lower()

        for term in query_terms:
            if not term:
                continue
            count = text_lower.count(term.lower())
            if count > 0:
                score += count * (1.0 if term == query_terms[0] else 0.5)

            similarity = SequenceMatcher(None, term, text_lower[:len(term)]).ratio()
            score += similarity * 0.2

        if len(text) > 0:
            score = score / (len(text) / 100 + 1)

        return min(score, 1.0)

    def search_books(self, query: str, limit: int = 50) -> List[Dict]:
        if not query.strip():
            return []

        query_terms = self._expand_query_terms(query)

        results = []

        book_query = self.db.query(Book)

        or_conditions = []
        for term in query_terms:
            or_conditions.append(Book.title.contains(term))
            or_conditions.append(Book.author.contains(term))
            or_conditions.append(Book.description.contains(term))

        books = book_query.filter(or_(*or_conditions)).limit(limit).all()

        for book in books:
            searchable_text = f"{book.title} {book.author} {book.description or ''}"
            relevance = self._calculate_relevance(searchable_text, query_terms)
            results.append({
                "type": "book",
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "dynasty": book.dynasty,
                "description": book.description,
                "relevance": relevance,
                "matched_terms": [t for t in query_terms if t in searchable_text]
            })

        results.sort(key=lambda x: x["relevance"], reverse=True)
        return results[:limit]

    def search_pages(self, query: str, version_id: Optional[int] = None, limit: int = 100) -> List[Dict]:
        if not query.strip():
            return []

        query_terms = self._expand_query_terms(query)

        page_query = self.db.query(Page)

        if version_id:
            page_query = page_query.filter(Page.version_id == version_id)

        or_conditions = []
        for term in query_terms:
            or_conditions.append(Page.ocr_text.contains(term))
            or_conditions.append(Page.corrected_text.contains(term))

        pages = page_query.filter(or_(*or_conditions)).limit(limit).all()

        results = []
        for page in pages:
            searchable_text = f"{page.ocr_text or ''} {page.corrected_text or ''}"
            relevance = self._calculate_relevance(searchable_text, query_terms)

            snippet = self._extract_snippet(searchable_text, query_terms)

            results.append({
                "type": "page",
                "id": page.id,
                "version_id": page.version_id,
                "page_number": page.page_number,
                "text": page.corrected_text or page.ocr_text or "",
                "snippet": snippet,
                "relevance": relevance,
                "matched_terms": [t for t in query_terms if t in searchable_text]
            })

        results.sort(key=lambda x: x["relevance"], reverse=True)
        return results[:limit]

    def search_entities(self, query: str, entity_type: Optional[str] = None, limit: int = 50) -> List[Dict]:
        if not query.strip():
            return []

        query_terms = self._expand_query_terms(query)

        entity_query = self.db.query(Entity)

        if entity_type:
            entity_query = entity_query.filter(Entity.entity_type == entity_type)

        or_conditions = []
        for term in query_terms:
            or_conditions.append(Entity.name.contains(term))
            or_conditions.append(Entity.description.contains(term))

        entities = entity_query.filter(or_(*or_conditions)).limit(limit).all()

        results = []
        for entity in entities:
            searchable_text = f"{entity.name} {entity.description or ''}"
            relevance = self._calculate_relevance(searchable_text, query_terms)

            results.append({
                "type": "entity",
                "id": entity.id,
                "name": entity.name,
                "entity_type": entity.entity_type,
                "description": entity.description,
                "relevance": relevance,
                "matched_terms": [t for t in query_terms if t in searchable_text]
            })

        results.sort(key=lambda x: x["relevance"], reverse=True)
        return results[:limit]

    def search_annotations(self, query: str, limit: int = 50) -> List[Dict]:
        if not query.strip():
            return []

        query_terms = self._expand_query_terms(query)

        ann_query = self.db.query(Annotation)

        or_conditions = []
        for term in query_terms:
            or_conditions.append(Annotation.text.contains(term))
            or_conditions.append(Annotation.comment.contains(term))

        annotations = ann_query.filter(or_(*or_conditions)).limit(limit).all()

        results = []
        for ann in annotations:
            searchable_text = f"{ann.text} {ann.comment or ''}"
            relevance = self._calculate_relevance(searchable_text, query_terms)

            results.append({
                "type": "annotation",
                "id": ann.id,
                "version_id": ann.version_id,
                "page_id": ann.page_id,
                "annotation_type": ann.annotation_type,
                "text": ann.text,
                "comment": ann.comment,
                "relevance": relevance,
                "matched_terms": [t for t in query_terms if t in searchable_text]
            })

        results.sort(key=lambda x: x["relevance"], reverse=True)
        return results[:limit]

    def search_all(self, query: str, limit: int = 50) -> Dict:
        return {
            "books": self.search_books(query, limit),
            "pages": self.search_pages(query, limit=limit),
            "entities": self.search_entities(query, limit=limit),
            "annotations": self.search_annotations(query, limit)
        }

    def _extract_snippet(self, text: str, query_terms: List[str], window: int = 50) -> str:
        if not text:
            return ""

        for term in query_terms:
            idx = text.find(term)
            if idx >= 0:
                start = max(0, idx - window)
                end = min(len(text), idx + len(term) + window)
                snippet = text[start:end]
                if start > 0:
                    snippet = "..." + snippet
                if end < len(text):
                    snippet = snippet + "..."
                return snippet

        return text[:window * 2] + "..." if len(text) > window * 2 else text
