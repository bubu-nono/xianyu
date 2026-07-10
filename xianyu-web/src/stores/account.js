import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { listAccounts } from '../api/account.js'
import { getUnreadCount } from '../api/message.js'

/**
 * 账号状态管理Store
 * 管理账号列表、当前选中账号、WebSocket连接和未读消息
 */
export const useAccountStore = defineStore('account', () => {
  const accounts = ref([])
  const currentAccountId = ref(null)
  const ws = ref(null)

  const currentAccount = computed(() => {
    return accounts.value.find(a => a.id === currentAccountId.value) || null
  })

  const fetchAccounts = async () => {
    const data = await listAccounts()
    accounts.value = data
    return data
  }

  const setCurrentAccount = (id) => {
    currentAccountId.value = id
  }

  const updateAccountUnread = (accountId, count) => {
    const acc = accounts.value.find(a => a.id === accountId)
    if (acc) {
      acc.unreadCount = count
    }
  }

  const connectWebSocket = () => {
    if (ws.value) return
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const socket = new WebSocket(`${protocol}//${location.host}/ws/message`)
    socket.onopen = () => {
      console.log('WebSocket已连接')
    }
    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'UNREAD_UPDATE') {
          updateAccountUnread(data.accountId, data.unreadCount)
        } else {
          if (data.accountId) {
            getUnreadCount(data.accountId).then(res => {
              updateAccountUnread(data.accountId, res.count)
            })
          }
        }
      } catch (e) {
        console.error('WebSocket消息解析失败', e)
      }
    }
    socket.onclose = () => {
      console.log('WebSocket已断开，3秒后重连...')
      ws.value = null
      setTimeout(() => connectWebSocket(), 3000)
    }
    socket.onerror = () => {}
    ws.value = socket
  }

  return {
    accounts,
    currentAccountId,
    currentAccount,
    fetchAccounts,
    setCurrentAccount,
    updateAccountUnread,
    connectWebSocket
  }
})
