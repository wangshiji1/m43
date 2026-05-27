import api from './index'

export const getBooksApi = (params = {}) => {
  return api.get('/books', { params })
}

export const createBookApi = (bookData) => {
  return api.post('/books', bookData)
}

export const getBookApi = (id) => {
  return api.get(`/books/${id}`)
}

export const updateBookApi = (id, bookData) => {
  return api.put(`/books/${id}`, bookData)
}

export const deleteBookApi = (id) => {
  return api.delete(`/books/${id}`)
}

export const createVersionApi = (bookId, versionData) => {
  return api.post(`/books/${bookId}/versions`, versionData)
}

export const getBookVersionsApi = (bookId) => {
  return api.get(`/books/${bookId}/versions`)
}

export const getVersionApi = (versionId) => {
  return api.get(`/books/versions/${versionId}`)
}

export const uploadPageImageApi = (versionId, pageNumber, file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post(`/books/versions/${versionId}/pages/upload?page_number=${pageNumber}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export const getVersionPagesApi = (versionId) => {
  return api.get(`/books/versions/${versionId}/pages`)
}

export const getPageApi = (pageId) => {
  return api.get(`/books/pages/${pageId}`)
}

export const updatePageApi = (pageId, pageData) => {
  return api.put(`/books/pages/${pageId}`, pageData)
}
