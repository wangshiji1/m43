from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession
from app.db.session import get_db, get_neo4j_db
from app.models.user import User
from app.schemas.graph import (
    EntityCreate, EntityResponse, RelationshipCreate, RelationshipResponse,
    GraphResponse, GraphQuery
)
from app.core.security import get_current_active_user
from app.services.graph_service import GraphService

router = APIRouter()


@router.post("/entities", response_model=EntityResponse, status_code=status.HTTP_201_CREATED)
def create_entity(
    entity_data: EntityCreate,
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    graph_service = GraphService(neo4j_db, db)
    try:
        return graph_service.create_entity(entity_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/entities/{entity_id}", response_model=EntityResponse)
def get_entity(
    entity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.graph import Entity
    entity = db.query(Entity).filter(Entity.id == entity_id).first()
    if not entity:
        raise HTTPException(status_code=404, detail="实体不存在")
    return EntityResponse.model_validate(entity)


@router.get("/entities", response_model=List[EntityResponse])
def search_entities(
    keyword: str = "",
    entity_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.graph import Entity
    query = db.query(Entity)
    
    if keyword:
        query = query.filter(Entity.name.contains(keyword))
    if entity_type:
        query = query.filter(Entity.entity_type == entity_type)
    
    entities = query.offset(skip).limit(limit).all()
    return [EntityResponse.model_validate(e) for e in entities]


@router.delete("/entities/{entity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entity(
    entity_id: int,
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    graph_service = GraphService(neo4j_db, db)
    if not graph_service.delete_entity(entity_id):
        raise HTTPException(status_code=404, detail="实体不存在")
    return None


@router.post("/relationships", response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
def create_relationship(
    rel_data: RelationshipCreate,
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    graph_service = GraphService(neo4j_db, db)
    try:
        return graph_service.create_relationship(rel_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/entity/{entity_id}/graph", response_model=GraphResponse)
def get_entity_graph(
    entity_id: int,
    depth: int = 2,
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    graph_service = GraphService(neo4j_db, db)
    return graph_service.get_entity_graph(entity_id, depth)


@router.post("/build/{version_id}")
def build_knowledge_graph(
    version_id: int,
    extract_relations: bool = True,
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    graph_service = GraphService(neo4j_db, db)
    result = graph_service.build_knowledge_graph(version_id, extract_relations)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "构建失败"))
    return result


@router.get("/person-place-graph", response_model=GraphResponse)
def get_person_place_graph(
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    graph_service = GraphService(neo4j_db, db)
    return graph_service.get_person_place_graph()


@router.post("/extract/{version_id}")
def extract_entities_from_version(
    version_id: int,
    entity_types: str = "person,place",
    db: Session = Depends(get_db),
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.book import BookVersion, Page
    version = db.query(BookVersion).filter(BookVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")

    pages = db.query(Page).filter(Page.version_id == version_id).all()
    all_text = ""
    for page in pages:
        all_text += page.corrected_text or page.ocr_text or ""
        all_text += "\n"

    graph_service = GraphService(neo4j_db, db)
    all_entities = graph_service.extract_entities_from_text(all_text, version_id)

    type_filter = set(entity_types.split(","))
    filtered = [e for e in all_entities if e["entity_type"] in type_filter]

    return {
        "version_id": version_id,
        "total_extracted": len(filtered),
        "by_type": {
            t: [e for e in filtered if e["entity_type"] == t]
            for t in type_filter
        },
        "entities": filtered
    }


@router.post("/query")
def execute_cypher_query(
    query: GraphQuery,
    neo4j_db: Neo4jSession = Depends(get_neo4j_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        result = neo4j_db.run(query.query, query.parameters or {})
        return [dict(record.items()) for record in result]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/types")
def get_entity_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    from app.models.graph import Entity
    from sqlalchemy import func
    result = db.query(Entity.entity_type, func.count(Entity.id)).group_by(Entity.entity_type).all()
    return [{"type": r[0], "count": r[1]} for r in result]
