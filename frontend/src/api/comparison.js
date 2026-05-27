import api from './index'

export const compareVersionsApi = (request) => {
  return api.post('/comparison/versions', request)
}

export const comparePagesApi = (page1Id, page2Id) => {
  return api.post(`/comparison/pages/${page1Id}/${page2Id}`)
}

export const getComparisonStatisticsApi = (version1Id, version2Id) => {
  return api.get(`/comparison/statistics/${version1Id}/${version2Id}`)
}
