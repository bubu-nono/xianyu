import request from './request.js'

export const listAccounts = () => request.get('/account/list')
export const getActiveAccount = () => request.get('/account/active')
export const addAccount = (data) => request.post('/account/add', data)
export const updateAccount = (id, data) => request.post('/account/update/' + id, data)
export const deleteAccount = (id) => request.post('/account/delete/' + id)
export const switchAccount = (id) => request.post('/account/switch/' + id)

// Cookie 管理
export const saveAccountCookie = (id, cookie) => request.post('/bot/accounts/' + id + '/cookie', { cookie })
export const getAccountCookie = (id) => request.get('/bot/accounts/' + id + '/cookie')
