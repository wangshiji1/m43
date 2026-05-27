import api from './index'

export const searchBooksApi = (q, limit = 50) => {
  return api.get('/search/books', { params: { q, limit } })
}

export const searchPagesApi = (q, versionId = null, limit = 100) => {
  return api.get('/search/pages', { params: { q, version_id: versionId, limit } })
}

export const searchEntitiesApi = (q, entityType = null, limit = 50) => {
  return api.get('/search/entities', { params: { q, entity_type: entityType, limit } })
}

export const searchAnnotationsApi = (q, limit = 50) => {
  return api.get('/search/annotations', { params: { q, limit } })
}

export const searchAllApi = (q, limit = 50) => {
  return api.get('/search/all', { params: { q, limit } })
}
