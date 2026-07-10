import request from './request.js'

/** 获取指定账号的会话列表（按发送者聚合） */
export const getConversations = (accountId) => request.get('/message/conversations', { params: { accountId } })

/** 获取与某个发送者的聊天记录 */
export const getChatHistory = (accountId, senderId) => request.get('/message/chat', { params: { accountId, senderId } })

/** 发送回复消息 */
export const sendReply = (data) => request.post('/message/reply', data)

/** 获取所有账号的全部未读消息 */
export const getAllUnread = () => request.get('/message/unread/all')

/** 获取账号未读消息 */
export const getUnreadMessages = (accountId) => request.get('/message/unread', { params: { accountId } })

/** 统计账号未读消息数 */
export const getUnreadCount = (accountId) => request.get('/message/unread/count', { params: { accountId } })

/** 标记单条消息已读 */
export const markAsRead = (msgId) => request.post(`/message/read/${msgId}`)

/** 标记某个会话为已读 */
export const markConversationRead = (accountId, senderId) => request.post('/message/read/conversation', { accountId, senderId })

/** 标记账号所有消息已读 */
export const markAllAsRead = (accountId) => request.post('/message/read/all', null, { params: { accountId } })

/** 标记所有账号全部消息为已读 */
export const markAllAccountsRead = () => request.post('/message/read/all-accounts')
