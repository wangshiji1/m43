import api from './index'

export const getAnnotationsApi = (params = {}) => {
  return api.get('/annotations', { params })
}

export const createAnnotationApi = (annotationData) => {
  return api.post('/annotations', annotationData)
}

export const getAnnotationApi = (annotationId) => {
  return api.get(`/annotations/${annotationId}`)
}

export const updateAnnotationApi = (annotationId, annotationData) => {
  return api.put(`/annotations/${annotationId}`, annotationData)
}

export const deleteAnnotationApi = (annotationId) => {
  return api.delete(`/annotations/${annotationId}`)
}

export const getAnnotationTypesApi = () => {
  return api.get('/annotations/types')
}
