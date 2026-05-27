from pydantic import BaseModel
from typing import Optional, Dict, List
from datetime import datetime


class EntityBase(BaseModel):
    name: str
    entity_type: str
    description: Optional[str] = None
    properties: Optional[Dict] = None


class EntityCreate(EntityBase):
    pass


class EntityResponse(EntityBase):
    id: int
    neo4j_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RelationshipBase(BaseModel):
    source_entity_id: int
    target_entity_id: int
    relation_type: str
    description: Optional[str] = None
    properties: Optional[Dict] = None


class RelationshipCreate(RelationshipBase):
    pass


class RelationshipResponse(RelationshipBase):
    id: int
    neo4j_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class GraphQuery(BaseModel):
    query: str
    parameters: Optional[Dict] = None


class GraphNode(BaseModel):
    id: str
    labels: List[str]
    properties: Dict


class GraphEdge(BaseModel):
    id: str
    type: str
    source: str
    target: str
    properties: Dict


class GraphResponse(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]
