<template>
  <div class="chat-view">
    <!-- 左侧：会话列表 -->
    <div class="conv-list">
      <div class="conv-header">
        <span>{{ currentAccAlias }} - 会话</span>
        <el-button type="primary" link size="small" @click="refreshConversations">刷新</el-button>
      </div>
      <div v-if="conversations.length === 0" class="conv-empty">暂无会话</div>
      <div
        v-for="conv in conversations"
        :key="conv.senderId"
        class="conv-item"
        :class="{ active: selectedSenderId === conv.senderId }"
        @click="openConversation(conv)"
      >
        <el-avatar :size="42" :src="conv.senderAvatar">{{ conv.senderName?.[0] }}</el-avatar>
        <div class="conv-info">
          <div class="conv-name-row">
            <span class="conv-name">{{ conv.senderName }}</span>
            <el-badge v-if="conv.unreadCount > 0" :value="conv.unreadCount" :max="99" type="danger" />
          </div>
          <div class="conv-last">{{ conv.lastMessage }}</div>
          <div v-if="conv.itemTitle" class="conv-item-title">{{ conv.itemTitle }}</div>
        </div>
      </div>
    </div>

    <!-- 右侧：聊天窗口 -->
    <div class="chat-window">
      <template v-if="selectedConv">
        <!-- 聊天头部 -->
        <div class="chat-header">
          <el-avatar :size="32" :src="selectedConv.senderAvatar" />
          <div>
            <div class="chat-name">{{ selectedConv.senderName }}</div>
            <div v-if="selectedConv.itemTitle" class="chat-item">{{ selectedConv.itemTitle }}</div>
          </div>
        </div>

        <!-- 消息列表 -->
        <div ref="msgListRef" class="msg-list">
          <div
            v-for="msg in chatMessages"
            :key="msg.id"
            class="msg-row"
            :class="msg.direction === 1 ? 'msg-right' : 'msg-left'"
          >
            <el-avatar v-if="msg.direction === 0" :size="32" :src="msg.senderAvatar" />
            <div class="msg-bubble" :class="msg.direction === 1 ? 'bubble-me' : 'bubble-other'">
              <div class="msg-content">{{ msg.content }}</div>
              <div class="msg-time">{{ formatTime(msg.sendTime || msg.receivedAt) }}</div>
            </div>
            <el-avatar v-if="msg.direction === 1" :size="32" class="me-avatar">
              {{ accountStore.currentAccount?.nickname?.[0] || '我' }}
            </el-avatar>
          </div>
          <div v-if="chatMessages.length === 0" class="msg-empty">暂无聊天记录</div>
        </div>

        <!-- 回复输入框 -->
        <div class="reply-bar">
          <el-input
            v-model="replyText"
            placeholder="输入回复内容..."
            @keyup.enter="handleReply"
            :disabled="!selectedConv"
          >
            <template #append>
              <el-button type="primary" @click="handleReply">发送</el-button>
            </template>
          </el-input>
        </div>
      </template>

      <!-- 未选择会话 -->
      <div v-else class="chat-placeholder">
        <el-icon :size="64" color="#c0c4cc"><ChatDotRound /></el-icon>
        <p>选择一个会话开始聊天</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { ChatDotRound } from '@element-plus/icons-vue'
import { useAccountStore } from '../stores/account.js'
import { getConversations, getChatHistory, sendReply, markConversationRead } from '../api/message.js'
import { ElMessage } from 'element-plus'

const accountStore = useAccountStore()
const conversations = ref([])
const selectedSenderId = ref(null)
const selectedConv = ref(null)
const chatMessages = ref([])
const replyText = ref('')
const msgListRef = ref(null)

const currentAccAlias = computed(() =>
  accountStore.currentAccount?.alias || accountStore.currentAccount?.username || '未选择'
)

const refreshConversations = async () => {
  if (!accountStore.currentAccountId) return
  conversations.value = await getConversations(accountStore.currentAccountId)
}

const openConversation = async (conv) => {
  selectedSenderId.value = conv.senderId
  selectedConv.value = conv
  /* 标记会话已读 */
  if (conv.unreadCount > 0) {
    await markConversationRead(accountStore.currentAccountId, conv.senderId)
    conv.unreadCount = 0
    const unreadRes = await import('../api/message.js').then(m => m.getUnreadCount(accountStore.currentAccountId))
    accountStore.updateAccountUnread(accountStore.currentAccountId, unreadRes.count)
  }
  /* 加载聊天记录 */
  chatMessages.value = await getChatHistory(accountStore.currentAccountId, conv.senderId)
  await nextTick()
  scrollToBottom()
}

const handleReply = async () => {
  if (!replyText.value.trim()) return
  const res = await sendReply({
    accountId: accountStore.currentAccountId,
    senderId: selectedSenderId.value,
    content: replyText.value.trim()
  })
  chatMessages.value.push(res)
  replyText.value = ''
  /* 更新会话列表的最后一条消息 */
  const conv = conversations.value.find(c => c.senderId === selectedSenderId.value)
  if (conv) {
    conv.lastMessage = res.content
    conv.lastMessageTime = res.receivedAt
  }
  await nextTick()
  scrollToBottom()
}

const scrollToBottom = () => {
  if (msgListRef.value) {
    msgListRef.value.scrollTop = msgListRef.value.scrollHeight
  }
}

const formatTime = (time) => {
  if (!time) return ''
  const d = new Date(time)
  const pad = n => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

watch(() => accountStore.currentAccountId, () => {
  selectedSenderId.value = null
  selectedConv.value = null
  chatMessages.value = []
  refreshConversations()
})

onMounted(() => {
  if (accountStore.currentAccountId) refreshConversations()
})
</script>

<style scoped>
.chat-view {
  display: flex;
  height: 100%;
}
.conv-list {
  width: 280px;
  border-right: 1px solid #e4e7ed;
  background: #fff;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.conv-header {
  padding: 14px 16px;
  font-size: 15px;
  font-weight: 600;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.conv-empty {
  text-align: center;
  color: #c0c4cc;
  padding: 40px 0;
}
.conv-item {
  display: flex;
  gap: 10px;
  padding: 12px 16px;
  cursor: pointer;
  border-bottom: 1px solid #f5f5f5;
  transition: background 0.15s;
}
.conv-item:hover { background: #f9f9f9; }
.conv-item.active { background: #ecf5ff; }
.conv-info { flex: 1; min-width: 0; }
.conv-name-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
}
.conv-name { font-size: 14px; font-weight: 500; }
.conv-last {
  font-size: 12px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.conv-item-title {
  font-size: 11px;
  color: #409eff;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.chat-window {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #f0f2f5;
}
.chat-header {
  padding: 12px 20px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  gap: 12px;
}
.chat-name { font-size: 15px; font-weight: 500; }
.chat-item { font-size: 12px; color: #909399; }
.msg-list {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}
.msg-empty {
  text-align: center;
  color: #c0c4cc;
  padding: 60px 0;
}
.msg-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 16px;
}
.msg-right { flex-direction: row-reverse; }
.msg-bubble {
  max-width: 60%;
  padding: 10px 14px;
  border-radius: 8px;
  word-break: break-word;
}
.bubble-other {
  background: #fff;
  border-top-left-radius: 2px;
}
.bubble-me {
  background: #95ec69;
  border-top-right-radius: 2px;
}
.msg-content { font-size: 14px; line-height: 1.5; }
.msg-time { font-size: 11px; color: #b0b0b0; margin-top: 4px; text-align: right; }
.me-avatar {
  background: #409eff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
}
.reply-bar {
  padding: 12px 20px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}
.chat-placeholder {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;
  gap: 12px;
}
</style>
