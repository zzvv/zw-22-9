import request from './request.js'

export function listBoardings(params) {
  return request.get('/boardings', { params })
}

export function createBoarding(data) {
  return request.post('/boardings', data)
}

export function checkoutBoarding(id, extras = []) {
  return request.put(`/boardings/${id}/checkout`, { extras })
}

export function deleteBoarding(id) {
  return request.delete(`/boardings/${id}`)
}

export function listBoardingExtras(bid) {
  return request.get(`/boardings/${bid}/extras`)
}

export function addBoardingExtra(bid, data) {
  return request.post(`/boardings/${bid}/extras`, data)
}

export function deleteBoardingExtra(bid, eid) {
  return request.delete(`/boardings/${bid}/extras/${eid}`)
}
