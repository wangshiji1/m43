from typing import List, Dict, Optional, Any, Tuple
from neo4j import Session as Neo4jSession
from sqlalchemy.orm import Session
from app.models.graph import Entity, Relationship
from app.models.book import Book, BookVersion, Page, Annotation
from app.schemas.graph import (
    EntityCreate, EntityResponse, RelationshipCreate, RelationshipResponse,
    GraphResponse, GraphNode, GraphEdge
)
import re


CHINESE_SURNAMES = [
    "赵", "钱", "孙", "李", "周", "吴", "郑", "王", "冯", "陈",
    "褚", "卫", "蒋", "沈", "韩", "杨", "朱", "秦", "尤", "许",
    "何", "吕", "施", "张", "孔", "曹", "严", "华", "金", "魏",
    "陶", "姜", "戚", "谢", "邹", "喻", "柏", "水", "窦", "章",
    "云", "苏", "潘", "葛", "奚", "范", "彭", "郎", "鲁", "韦",
    "昌", "马", "苗", "凤", "花", "方", "俞", "任", "袁", "柳",
    "唐", "罗", "薛", "伍", "余", "米", "贝", "明", "臧", "计",
    "成", "戴", "宋", "茅", "庞", "熊", "纪", "舒", "屈", "项",
    "祝", "董", "梁", "杜", "阮", "蓝", "闵", "席", "季", "麻"
]

PLACE_SUFFIXES = [
    "州", "府", "县", "郡", "省", "路", "道", "军", "城", "京",
    "都", "邑", "山", "水", "河", "江", "湖", "海", "关", "陵",
    "亭", "台", "观", "寺", "庙", "院", "宫", "殿", "阁", "堂",
    "庄", "村", "镇", "乡", "里", "坊", "巷", "街"
]

PERSON_TITLES = [
    "子", "父", "公", "侯", "王", "帝", "皇", "君", "卿", "相",
    "将", "帅", "臣", "官", "史", "郎", "守", "令", "尹", "尉",
    "先生", "夫子", "大人", "居士", "道人", "禅师", "真人"
]

FAMOUS_PERSONS = [
    "孔子", "孟子", "老子", "庄子", "墨子", "荀子", "韩非子", "司马迁",
    "李白", "杜甫", "白居易", "苏轼", "辛弃疾", "李清照", "王安石",
    "欧阳修", "范仲淹", "韩愈", "柳宗元", "屈原", "宋玉", "司马相如",
    "扬雄", "班固", "曹植", "陶渊明", "谢灵运", "王维", "孟浩然",
    "王昌龄", "高适", "岑参", "韩愈", "孟郊", "贾岛", "李贺",
    "李商隐", "杜牧", "温庭筠", "李煜", "柳永", "晏殊", "晏几道",
    "欧阳修", "王安石", "曾巩", "三苏", "苏洵", "苏轼", "苏辙",
    "黄庭坚", "秦观", "周邦彦", "李清照", "陆游", "杨万里", "范成大",
    "尤袤", "辛弃疾", "姜夔", "吴文英", "文天祥", "元好问",
    "关汉卿", "白朴", "马致远", "郑光祖", "王实甫", "纪君祥",
    "罗贯中", "施耐庵", "吴承恩", "兰陵笑笑生", "汤显祖", "洪升",
    "孔尚任", "曹雪芹", "高鹗", "吴敬梓", "蒲松龄", "龚自珍",
    "诸葛亮", "曹操", "刘备", "孙权", "关羽", "张飞", "赵云",
    "司马懿", "周瑜", "鲁肃", "吕蒙", "陆逊", "司马懿",
    "秦始皇", "汉武帝", "唐太宗", "宋太祖", "明太祖", "康熙",
    "商鞅", "李斯", "萧何", "张良", "陈平", "贾谊", "晁错",
    "董仲舒", "司马谈", "班彪", "刘向", "刘歆", "桓谭", "王充",
    "张衡", "蔡伦", "华佗", "张仲景", "祖冲之", "郦道元", "贾思勰",
    "僧一行", "毕昇", "沈括", "郭守敬", "李时珍", "宋应星", "徐光启"
]

ANCIENT_PLACES = [
    "长安", "洛阳", "开封", "北京", "南京", "杭州", "成都", "西安",
    "咸阳", "临淄", "邯郸", "郢都", "蓟", "晋阳", "平城", "邺城",
    "建康", "金陵", "临安", "汴梁", "燕京", "大都", "应天", "顺天",
    "泰山", "华山", "衡山", "恒山", "嵩山", "黄山", "庐山", "峨眉山",
    "长江", "黄河", "淮河", "渭水", "汉水", "湘江", "赣江", "珠江",
    "东海", "南海", "北海", "西海", "渤海", "黄海",
    "雁门关", "玉门关", "嘉峪关", "山海关", "函谷关", "潼关",
    "阳关", "武关", "萧关", "居庸关", "娘子关", "平型关",
    "未央宫", "长乐宫", "建章宫", "大明宫", "太极宫", "兴庆宫",
    "紫禁城", "颐和园", "圆明园", "避暑山庄",
    "白马寺", "少林寺", "灵隐寺", "寒山寺", "相国寺", "大慈恩寺",
    "岳麓书院", "白鹿洞书院", "嵩阳书院", "应天书院",
    "岳阳楼", "滕王阁", "黄鹤楼", "鹳雀楼", "蓬莱阁", "醉翁亭",
    "兰亭", "醉翁亭", "陶然亭", "爱晚亭"
]


class GraphService:
    def __init__(self, neo4j_session: Neo4jSession, db_session: Session):
        self.neo4j = neo4j_session
        self.db = db_session

    def create_entity(self, entity_data: EntityCreate) -> EntityResponse:
        entity = Entity(
            name=entity_data.name,
            entity_type=entity_data.entity_type,
            description=entity_data.description,
            properties=entity_data.properties or {}
        )
        self.db.add(entity)
        self.db.flush()

        query = """
        CREATE (e:Entity {name: $name, type: $type, description: $description, sql_id: $sql_id})
        SET e += $properties
        RETURN id(e) as neo4j_id
        """
        result = self.neo4j.run(query, {
            "name": entity.name,
            "type": entity.entity_type,
            "description": entity.description or "",
            "sql_id": entity.id,
            "properties": entity.properties or {}
        })
        neo4j_id = str(result.single()["neo4j_id"])
        entity.neo4j_id = neo4j_id
        self.db.commit()
        self.db.refresh(entity)

        return EntityResponse.model_validate(entity)

    def create_relationship(self, rel_data: RelationshipCreate) -> RelationshipResponse:
        relationship = Relationship(
            source_entity_id=rel_data.source_entity_id,
            target_entity_id=rel_data.target_entity_id,
            relation_type=rel_data.relation_type,
            description=rel_data.description,
            properties=rel_data.properties or {}
        )
        self.db.add(relationship)
        self.db.flush()

        source = self.db.query(Entity).filter(Entity.id == rel_data.source_entity_id).first()
        target = self.db.query(Entity).filter(Entity.id == rel_data.target_entity_id).first()

        if not source or not target or not source.neo4j_id or not target.neo4j_id:
            self.db.rollback()
            raise ValueError("实体不存在或未同步到图数据库")

        safe_rel_type = re.sub(r'[^a-zA-Z]', '_', rel_data.relation_type.upper())
        if not safe_rel_type:
            safe_rel_type = 'RELATED_TO'

        query = f"""
        MATCH (a:Entity), (b:Entity)
        WHERE id(a) = {source.neo4j_id} AND id(b) = {target.neo4j_id}
        CREATE (a)-[r:{safe_rel_type} {{description: $description, sql_id: $sql_id}}]->(b)
        SET r += $properties
        RETURN id(r) as neo4j_id
        """
        result = self.neo4j.run(query, {
            "description": relationship.description or "",
            "sql_id": relationship.id,
            "properties": relationship.properties or {}
        })
        neo4j_id = str(result.single()["neo4j_id"])
        relationship.neo4j_id = neo4j_id
        self.db.commit()
        self.db.refresh(relationship)

        return RelationshipResponse.model_validate(relationship)

    def get_entity(self, entity_id: int) -> Optional[EntityResponse]:
        entity = self.db.query(Entity).filter(Entity.id == entity_id).first()
        if entity:
            return EntityResponse.model_validate(entity)
        return None

    def search_entities(self, keyword: str, entity_type: Optional[str] = None) -> List[EntityResponse]:
        query = self.db.query(Entity).filter(Entity.name.contains(keyword))
        if entity_type:
            query = query.filter(Entity.entity_type == entity_type)
        entities = query.all()
        return [EntityResponse.model_validate(e) for e in entities]

    def get_entity_graph(self, entity_id: int, depth: int = 2) -> GraphResponse:
        entity = self.db.query(Entity).filter(Entity.id == entity_id).first()
        if not entity or not entity.neo4j_id:
            return GraphResponse(nodes=[], edges=[])

        query = f"""
        MATCH path = (e:Entity)-[*1..{depth}]-(related)
        WHERE id(e) = {entity.neo4j_id}
        UNWIND nodes(path) as n
        UNWIND relationships(path) as r
        WITH collect(DISTINCT n) as nodes, collect(DISTINCT r) as rels
        RETURN nodes, rels
        """
        result = self.neo4j.run(query)
        record = result.single()

        nodes = []
        edges = []

        if record:
            for node in record["nodes"]:
                nodes.append(GraphNode(
                    id=str(node.id),
                    labels=list(node.labels),
                    properties=dict(node.items())
                ))

            for rel in record["rels"]:
                edges.append(GraphEdge(
                    id=str(rel.id),
                    type=rel.type,
                    source=str(rel.start_node.id),
                    target=str(rel.end_node.id),
                    properties=dict(rel.items())
                ))

        return GraphResponse(nodes=nodes, edges=edges)

    def extract_persons(self, text: str) -> List[Dict]:
        persons = []
        seen = set()

        for name in FAMOUS_PERSONS:
            if name in text and name not in seen:
                positions = [m.start() for m in re.finditer(re.escape(name), text)]
                for pos in positions[:3]:
                    persons.append({
                        "name": name,
                        "entity_type": "person",
                        "position": pos,
                        "confidence": 0.98,
                        "source": "dictionary"
                    })
                    seen.add(name)

        for surname in CHINESE_SURNAMES:
            pattern = re.escape(surname) + r'[\u4e00-\u9fa5]{1,3}'
            for match in re.finditer(pattern, text):
                candidate = match.group()
                if len(candidate) >= 2 and candidate not in seen and not any(t in candidate for t in PLACE_SUFFIXES):
                    is_valid = True
                    if len(candidate) == 2 and candidate[1] in PLACE_SUFFIXES:
                        is_valid = False
                    if any(title in candidate for title in PERSON_TITLES) and len(candidate) <= 4:
                        is_valid = False
                    if is_valid:
                        persons.append({
                            "name": candidate,
                            "entity_type": "person",
                            "position": match.start(),
                            "confidence": 0.75,
                            "source": "pattern"
                        })
                        seen.add(candidate)

        return persons

    def extract_places(self, text: str) -> List[Dict]:
        places = []
        seen = set()

        for name in ANCIENT_PLACES:
            if name in text and name not in seen:
                positions = [m.start() for m in re.finditer(re.escape(name), text)]
                for pos in positions[:3]:
                    places.append({
                        "name": name,
                        "entity_type": "place",
                        "position": pos,
                        "confidence": 0.95,
                        "source": "dictionary"
                    })
                    seen.add(name)

        for suffix in PLACE_SUFFIXES:
            pattern = r'[\u4e00-\u9fa5]{1,4}' + re.escape(suffix)
            for match in re.finditer(pattern, text):
                candidate = match.group()
                if candidate not in seen and candidate not in PERSON_TITLES:
                    if 2 <= len(candidate) <= 5:
                        if not any(candidate.startswith(s) for s in CHINESE_SURNAMES + ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]):
                            places.append({
                                "name": candidate,
                                "entity_type": "place",
                                "position": match.start(),
                                "confidence": 0.70,
                                "source": "pattern"
                            })
                            seen.add(candidate)

        return places

    def extract_entities_from_text(self, text: str, version_id: Optional[int] = None) -> List[Dict]:
        persons = self.extract_persons(text)
        places = self.extract_places(text)

        book_patterns = [u"论语", u"孟子", u"大学", u"中庸", u"诗经", u"尚书", u"礼记", u"周易",
                        u"春秋", u"道德经", u"庄子", u"墨子", u"荀子", u"韩非子", u"史记"]
        books = []
        for name in book_patterns:
            if name in text:
                books.append({
                    "name": name,
                    "entity_type": "book",
                    "position": text.find(name),
                    "confidence": 0.95,
                    "source": "dictionary"
                })

        dynasty_patterns = [u"夏", u"商", u"周", u"秦", u"汉", u"三国", u"晋", u"南北朝", u"隋",
                            u"唐", u"五代", u"宋", u"元", u"明", u"清"]
        dynasties = []
        for name in dynasty_patterns:
            if name in text:
                dynasties.append({
                    "name": name,
                    "entity_type": "dynasty",
                    "position": text.find(name),
                    "confidence": 0.95,
                    "source": "dictionary"
                })

        return persons + places + books + dynasties

    def extract_entity_relations(self, text: str, entities: List[Dict]) -> List[Dict]:
        relations = []
        person_entities = [e for e in entities if e["entity_type"] == "person"]
        place_entities = [e for e in entities if e["entity_type"] == "place"]
        book_entities = [e for e in entities if e["entity_type"] == "book"]

        person_positions = {p["name"]: p["position"] for p in person_entities}
        place_positions = {p["name"]: p["position"] for p in place_entities}

        for p in person_entities:
            for place in place_entities:
                distance = abs(p["position"] - place["position"])
                if distance < 200:
                    relations.append({
                        "source": p["name"],
                        "target": place["name"],
                        "source_type": "person",
                        "target_type": "place",
                        "relation_type": "ASSOCIATED_WITH",
                        "description": f"{p['name']}与{place['name']}相关联",
                        "confidence": max(0.5, 1.0 - distance / 500),
                        "position": min(p["position"], place["position"])
                    })

        for i, p1 in enumerate(person_entities):
            for p2 in person_entities[i+1:]:
                distance = abs(p1["position"] - p2["position"])
                if distance < 150:
                    relations.append({
                        "source": p1["name"],
                        "target": p2["name"],
                        "source_type": "person",
                        "target_type": "person",
                        "relation_type": "RELATED_TO",
                        "description": f"{p1['name']}与{p2['name']}可能有关联",
                        "confidence": max(0.4, 1.0 - distance / 400),
                        "position": min(p1["position"], p2["position"])
                    })

        for person in person_entities:
            for book in book_entities:
                distance = abs(person["position"] - book["position"])
                if distance < 100:
                    relations.append({
                        "source": person["name"],
                        "target": book["name"],
                        "source_type": "person",
                        "target_type": "book",
                        "relation_type": "MENTIONED_IN",
                        "description": f"{person['name']}在《{book['name']}》中被提及",
                        "confidence": max(0.6, 1.0 - distance / 300),
                        "position": min(person["position"], book["position"])
                    })

        return relations

    def build_knowledge_graph(self, version_id: int, extract_relations: bool = True) -> Dict:
        version = self.db.query(BookVersion).filter(BookVersion.id == version_id).first()
        if not version:
            return {"success": False, "error": "版本不存在"}

        pages = self.db.query(Page).filter(Page.version_id == version_id).all()

        all_text = ""
        for page in pages:
            all_text += page.corrected_text or page.ocr_text or ""
            all_text += "\n"

        entities = self.extract_entities_from_text(all_text, version_id)

        created_entities = []
        entity_map = {}

        for ent in entities:
            if ent["name"] not in entity_map:
                existing = self.db.query(Entity).filter(Entity.name == ent["name"], Entity.entity_type == ent["entity_type"]).first()
                if existing:
                    entity_map[ent["name"]] = existing.id
                    created_entities.append(EntityResponse.model_validate(existing))
                else:
                    try:
                        entity_create = EntityCreate(
                            name=ent["name"],
                            entity_type=ent["entity_type"],
                            description=f"从《{version.book.title}》{version.version_name}中提取的{ent['entity_type']}",
                            properties={"source_version": version_id, "confidence": ent["confidence"], "source": ent.get("source", "extract")}
                        )
                        created = self.create_entity(entity_create)
                        entity_map[ent["name"]] = created.id
                        created_entities.append(created)
                    except Exception as e:
                        print(f"创建实体失败: {e}")

        relations_created = 0
        if extract_relations:
            relations = self.extract_entity_relations(all_text, entities)
            for rel in relations:
                if rel["source"] in entity_map and rel["target"] in entity_map:
                    try:
                        rel_create = RelationshipCreate(
                            source_entity_id=entity_map[rel["source"]],
                            target_entity_id=entity_map[rel["target"]],
                            relation_type=rel["relation_type"],
                            description=rel["description"],
                            properties={"confidence": rel["confidence"], "position": rel["position"]}
                        )
                        self.create_relationship(rel_create)
                        relations_created += 1
                    except Exception as e:
                        print(f"创建关系失败: {e}")

        book_entity = None
        try:
            existing_book = self.db.query(Entity).filter(Entity.name == version.book.title, Entity.entity_type == "book").first()
            if existing_book:
                book_entity = EntityResponse.model_validate(existing_book)
            else:
                book_entity_create = EntityCreate(
                    name=version.book.title,
                    entity_type="book",
                    description=version.book.description or "",
                    properties={"book_id": version.book_id, "version_id": version_id}
                )
                book_entity = self.create_entity(book_entity_create)

            for ent_name, ent_id in entity_map.items():
                if book_entity and ent_id != book_entity.id:
                    try:
                        rel_create = RelationshipCreate(
                            source_entity_id=book_entity.id,
                            target_entity_id=ent_id,
                            relation_type="CONTAINS",
                            description="包含",
                            properties={"source": "auto_extract"}
                        )
                        self.create_relationship(rel_create)
                    except Exception as e:
                        print(f"创建书籍关系失败: {e}")
        except Exception as e:
            print(f"创建书籍实体失败: {e}")

        return {
            "success": True,
            "version_id": version_id,
            "entities_extracted": len(entities),
            "entities_created": len(created_entities),
            "relations_created": relations_created,
            "persons_count": len([e for e in entities if e["entity_type"] == "person"]),
            "places_count": len([e for e in entities if e["entity_type"] == "place"]),
            "entities": created_entities,
            "book_entity": book_entity
        }

    def get_person_place_graph(self, version_id: Optional[int] = None, max_depth: int = 2) -> GraphResponse:
        query = """
        MATCH (p:Entity {type: 'person'})-[r*1..2]-(l:Entity {type: 'place'})
        UNWIND relationships(r) as rel
        UNWIND nodes(r) as node
        WITH collect(DISTINCT node) as nodes, collect(DISTINCT rel) as rels
        RETURN nodes, rels
        """
        try:
            result = self.neo4j.run(query)
            record = result.single()

            nodes = []
            edges = []

            if record:
                for node in record["nodes"]:
                    nodes.append(GraphNode(
                        id=str(node.id),
                        labels=list(node.labels),
                        properties=dict(node.items())
                    ))

                for rel in record["rels"]:
                    edges.append(GraphEdge(
                        id=str(rel.id),
                        type=rel.type,
                        source=str(rel.start_node.id),
                        target=str(rel.end_node.id),
                        properties=dict(rel.items())
                    ))

            return GraphResponse(nodes=nodes, edges=edges)
        except Exception as e:
            print(f"获取人物地域图谱失败: {e}")
            return GraphResponse(nodes=[], edges=[])

    def query_graph(self, cypher_query: str, params: Optional[Dict] = None) -> List[Dict]:
        result = self.neo4j.run(cypher_query, params or {})
        return [dict(record.items()) for record in result]

    def delete_entity(self, entity_id: int) -> bool:
        entity = self.db.query(Entity).filter(Entity.id == entity_id).first()
        if not entity:
            return False

        if entity.neo4j_id:
            try:
                self.neo4j.run(f"MATCH (e) WHERE id(e) = {entity.neo4j_id} DETACH DELETE e")
            except Exception as e:
                print(f"删除图数据库实体失败: {e}")

        self.db.query(Relationship).filter(
            (Relationship.source_entity_id == entity_id) |
            (Relationship.target_entity_id == entity_id)
        ).delete()

        self.db.delete(entity)
        self.db.commit()
        return True
