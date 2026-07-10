import request from './request.js'

export const listProducts = (accountId) => request.get('/product/list', { params: { accountId } })
export const getProduct = (id) => request.get(`/product/detail/${id}`)
export const createProduct = (data) => request.post('/product/create', data)
export const updateProduct = (id, data) => request.post(`/product/update/${id}`, data)
export const listProduct = (id) => request.post(`/product/list/${id}`)
export const delistProduct = (id) => request.post(`/product/delist/${id}`)
export const deleteProduct = (id) => request.post(`/product/delete/${id}`)
