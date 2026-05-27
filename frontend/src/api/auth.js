import api from './index'

export const loginApi = (username, password) => {
  const formData = new FormData()
  formData.append('username', username)
  formData.append('password', password)
  return api.post('/auth/login', formData)
}

export const registerApi = (userData) => {
  return api.post('/auth/register', userData)
}

export const getCurrentUserApi = () => {
  return api.get('/auth/me')
}
