import request from './request'

export function login(data: { username: string; password: string }) {
  return request.post('/api/v1/auth/login', data)
}

export function logout() {
  return request.post('/api/v1/auth/logout')
}

export function getMe() {
  return request.get('/api/v1/auth/me')
}

export function changePassword(data: { old_password: string; new_password: string }) {
  return request.put('/api/v1/auth/password', data)
}
