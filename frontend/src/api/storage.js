import api from './index'

export const uploadFileApi = (file, folder = '') => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/storage/upload', formData, {
    params: { folder },
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export const uploadFilesApi = (files, folder = '') => {
  const formData = new FormData()
  files.forEach(file => formData.append('files', file))
  return api.post('/storage/upload/batch', formData, {
    params: { folder },
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export const downloadFileApi = (path) => {
  return api.get(`/storage/download/${path}`, {
    responseType: 'blob'
  })
}

export const listFilesApi = (folder = '', isUpload = true) => {
  return api.get('/storage/list', {
    params: { folder, is_upload: isUpload }
  })
}

export const deleteFileApi = (path, isUpload = true) => {
  return api.delete(`/storage/${path}`, {
    params: { is_upload: isUpload }
  })
}

export const exportVersionTextApi = (versionId) => {
  return api.post(`/storage/export/text/${versionId}`)
}

export const exportStandardApi = (versionId) => {
  return api.post(`/storage/export/standard/${versionId}`)
}

export const exportTeiApi = (versionId) => {
  return api.post(`/storage/export/tei/${versionId}`)
}

export const exportJsonApi = (versionId) => {
  return api.post(`/storage/export/json/${versionId}`)
}

export const exportPackageApi = (versionId, includeImages = false) => {
  return api.post(`/storage/export/package/${versionId}`, null, {
    params: { include_images: includeImages }
  })
}

export const getExportFormatsApi = () => {
  return api.get('/storage/export/formats')
}
