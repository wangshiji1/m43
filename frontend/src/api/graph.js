import api from './index'

export const createEntityApi = (entityData) => {
  return api.post('/graph/entities', entityData)
}

export const getEntityApi = (entityId) => {
  return api.get(`/graph/entities/${entityId}`)
}

export const searchEntitiesApi = (params = {}) => {
  return api.get('/graph/entities', { params })
}

export const deleteEntityApi = (entityId) => {
  return api.delete(`/graph/entities/${entityId}`)
}

export const createRelationshipApi = (relData) => {
  return api.post('/graph/relationships', relData)
}

export const getEntityGraphApi = (entityId, depth = 2) => {
  return api.get(`/graph/entity/${entityId}/graph?depth=${depth}`)
}

export const buildKnowledgeGraphApi = (versionId, extractRelations = true) => {
  return api.post(`/graph/build/${versionId}`, null, { params: { extract_relations: extractRelations } })
}

export const getPersonPlaceGraphApi = () => {
  return api.get('/graph/person-place-graph')
}

export const extractEntitiesApi = (versionId, entityTypes = 'person,place') => {
  return api.post(`/graph/extract/${versionId}`, null, { params: { entity_types: entityTypes } })
}

export const executeCypherQueryApi = (query, parameters = {}) => {
  return api.post('/graph/query', { query, parameters })
}

export const getEntityTypesApi = () => {
  return api.get('/graph/types')
}
