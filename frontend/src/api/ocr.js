import api from './index'

export const recognizePageApi = (pageId, language = 'chi_sim') => {
  return api.post(`/ocr/recognize/${pageId}?language=${language}`)
}

export const proofreadPageApi = (pageId) => {
  return api.post(`/ocr/proofread/${pageId}`)
}

export const getProofreadSuggestionsApi = (pageId) => {
  return api.post(`/ocr/proofread/suggest/${pageId}`)
}

export const getVariantCharsApi = (char) => {
  return api.get(`/ocr/variant/${char}`)
}

export const normalizeTextApi = (text) => {
  return api.post('/ocr/variant/normalize', null, { params: { text } })
}

export const batchRecognizeApi = (pageIds, language = 'chi_sim') => {
  return api.post('/ocr/batch/recognize', { pageIds, language })
}
