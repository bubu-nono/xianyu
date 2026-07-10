<template>
  <div style="padding: 24px; height: 100%; overflow-y: auto;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
      <h2 style="margin: 0;">消息中心 <span style="font-size: 13px; font-weight: normal; color: #909399;">所有账号未读消息</span></h2>
      <el-button type="primary" @click="handleMarkAllRead" :disabled="messages.length === 0">
        全部一键已读
      </el-button>
    </div>

    <div v-if="messages.length === 0" style="text-align: center; padding: 80px 0; color: #c0c4cc;">
      <el-icon :size="48"><BellFilled /></el-icon>
      <p style="margin-top: 12px;">暂无未读消息</p>
    </div>

    <div
      v-for="msg in messages"
      :key="msg.id"
      class="msg-card"
      :class="{ unread: !msg.read }"
      @click="jumpToChat(msg)"
    >
      <div style="display: flex; align-items: flex-start; gap: 12px;">
        <el-avatar :size="40" :src="msg.senderAvatar">{{ msg.senderName?.[0] }}</el-avatar>
        <div style="flex: 1; min-width: 0;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="display: flex; align-items: center; gap: 8px;">
              <span style="font-weight: 600;">{{ msg.senderName }}</span>
              <el-tag type="info" size="small">{{ typeText(msg.msgType) }}</el-tag>
              <el-tag v-if="!msg.read" type="danger" size="small">未读</el-tag>
            </div>
            <span style="color: #909399; font-size: 12px;">{{ formatTime(msg.sendTime || msg.receivedAt) }}</span>
          </div>
          <div style="margin-top: 6px; color: #303133;">{{ msg.content }}</div>
          <div style="margin-top: 4px; display: flex; gap: 16px; font-size: 12px; color: #909399;">
            <span v-if="msg.itemTitle">商品: {{ msg.itemTitle }}</span>
            <span>账号: {{ getAccountAlias(msg.accountId) }}</span>
          </div>
        </div>
        <el-button type="primary" size="small" @click.stop="jumpToChat(msg)">查看对话</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { BellFilled } from '@element-plus/icons-vue'
import { useAccountStore } from '../stores/account.js'
import { getAllUnread, markAllAccountsRead, markAsRead } from '../api/message.js'
import { switchAccount } from '../api/account.js'
import { ElMessage } from 'element-plus'

const router = useRouter()
const accountStore = useAccountStore()
const messages = ref([])

const getAccountAlias = (accountId) => {
  const acc = accountStore.accounts.find(a => a.id === accountId)
  return acc?.alias || acc?.username || '未知'
}

const typeText = (type) => ({ 1: '买家咨询', 2: '系统通知', 3: '交易提醒', 4: '议价' }[type] || '其他')

const formatTime = (time) => {
  if (!time) return ''
  const d = new Date(time)
  const pad = n => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/** 跳转到聊天窗口 */
const jumpToChat = async (msg) => {
  /* 切换到对应账号 */
  await switchAccount(msg.accountId)
  accountStore.setCurrentAccount(msg.accountId)
  /* 标记已读 */
  if (!msg.read) {
    await markAsRead(msg.id)
    msg.read = true
  }
  /* 跳转到聊天页面 */
  router.push({ path: '/chat', query: { senderId: msg.senderId } })
}

const handleMarkAllRead = async () => {
  await markAllAccountsRead()
  ElMessage.success('全部已读')
  messages.value = []
  accountStore.accounts.forEach(a => { a.unreadCount = 0 })
}

const fetchMessages = async () => {
  messages.value = await getAllUnread()
}

onMounted(fetchMessages)
</script>

<style scoped>
.msg-card {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
  cursor: pointer;
  transition: box-shadow 0.2s;
}
.msg-card:hover { box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.msg-card.unread { border-left: 4px solid #f56c6c; }
</style>
