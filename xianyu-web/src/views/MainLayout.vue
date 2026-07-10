<template>
  <el-container class="main-layout">
    <el-aside width="260px" class="left-panel">
      <div class="panel-logo">闲鱼多账号管理</div>
      <div class="account-section">
        <div class="section-header">
          <span>账号列表</span>
          <el-button type="primary" link :icon="Plus" @click="showAddDialog = true" />
        </div>
        <div class="account-list">
          <div v-for="acc in accountStore.accounts" :key="acc.id" class="account-item" :class="{ active: accountStore.currentAccountId === acc.id }" @click="handleSwitchAccount(acc.id)">
            <el-avatar :size="36" :src="acc.avatarUrl" />
            <div class="account-info">
              <div class="account-alias">
                {{ acc.alias || acc.username }}
                <el-tag v-if="acc.unreadCount > 0" type="danger" size="small" round>{{ acc.unreadCount }}</el-tag>
                <el-tag v-if="acc.status === 1" type="success" size="small" round>在线</el-tag>
                <el-tag v-else-if="acc.status === 2" type="warning" size="small" round>Cookie失效</el-tag>
              </div>
              <div class="account-status" style="display:flex;align-items:center;gap:6px;">
                <span :class="statusDot(acc.status)" />
                {{ statusText(acc.status) }}
                <el-button type="primary" link size="small" @click.stop="handleOpenCookie(acc)">登录</el-button>
              </div>
            </div>
          </div>
        </div>
      </div>
      <el-divider />
      <el-menu :default-active="$route.path" router class="nav-menu">
        <el-menu-item index="/chat"><el-icon><ChatDotRound /></el-icon><span>聊天</span></el-menu-item>
        <el-menu-item index="/products"><el-icon><Goods /></el-icon><span>商品管理</span></el-menu-item>
        <el-menu-item index="/messages"><el-icon><Bell /></el-icon><span>消息中心</span><el-tag v-if="totalUnread > 0" type="danger" size="small" class="nav-badge">{{ totalUnread }}</el-tag></el-menu-item>
      </el-menu>
    </el-aside>
    <el-main class="main-content"><router-view /></el-main>

    <el-dialog v-model="showAddDialog" title="添加账号" width="450px">
      <el-form :model="addForm" label-width="80px">
        <el-form-item label="别名"><el-input v-model="addForm.alias" placeholder="例如：主号、小号" /></el-form-item>
        <el-form-item label="用户名"><el-input v-model="addForm.username" placeholder="手机号/邮箱" /></el-form-item>
        <el-form-item label="昵称"><el-input v-model="addForm.nickname" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showAddDialog = false">取消</el-button><el-button type="primary" @click="handleAddAccount">确定</el-button></template>
    </el-dialog>

    <!-- 登录弹窗 -->
    <el-dialog v-model="cookieDialog.visible" :title="'登录 - ' + (cookieDialog.account?.alias || '')" width="620px" :close-on-click-modal="false">
      <el-alert v-if="cookieDialog.existingCookieHint" :title="cookieDialog.existingCookieHint" type="info" show-icon :closable="false" style="margin-bottom:16px;" />

      <!-- 二维码区域 -->
      <div style="background:#f0f9eb;border-radius:8px;padding:16px 20px;margin-bottom:16px;">
        <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;">
          <div style="flex-shrink:0;">
            <div style="font-size:15px;font-weight:600;color:#303133;margin-bottom:8px;">📱 扫码登录</div>
            <img v-if="qrCodeUrl" :src="qrCodeUrl" style="width:172px;height:172px;border:2px solid #e4e7ed;border-radius:8px;background:#fff;" />
            <div v-else style="width:172px;height:172px;border:2px dashed #e4e7ed;border-radius:8px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#fafafa;color:#909399;font-size:13px;">
              <el-icon class="is-loading" :size="32"><Loading /></el-icon>
              <span style="margin-top:8px;">加载中...</span>
            </div>
          </div>
          <div style="flex:1;min-width:200px;">
            <div style="font-size:13px;color:#606266;line-height:1.8;">
              <p style="margin:0 0 4px;">1. 二维码每 <b>30秒</b> 自动刷新</p>
              <p style="margin:0 0 4px;">2. 打开 <b>闲鱼App</b> → 扫一扫</p>
              <p style="margin:0 0 8px;">3. 扫码后自动检测登录状态</p>
            </div>
            <el-button type="success" size="small" @click="handleRefreshQr" :disabled="qrLoading" :loading="qrLoading">刷新二维码</el-button>
          </div>
        </div>
      </div>

      <!-- Cookie粘贴 -->
      <el-collapse v-model="activeCollapse">
        <el-collapse-item title="🔑 手动粘贴 Cookie（备选）" name="cookie">
          <div style="background:#f5f7fa;border-radius:8px;padding:12px 16px;margin-bottom:12px;">
            <div style="font-size:13px;color:#606266;line-height:1.8;">
              <p style="margin:0 0 4px;">① 在电脑浏览器打开 goofish.com</p>
              <p style="margin:0 0 4px;">② 用闲鱼App扫码登录后按 F12 → Network</p>
              <p style="margin:0 0 4px;">③ 复制任意请求的 Cookie 粘贴到下方</p>
            </div>
            <el-button type="primary" size="small" @click="openGoofish" style="margin-top:4px;">
              <el-icon><Link /></el-icon> 打开 goofish.com
            </el-button>
          </div>
          <el-input v-model="cookieDialog.cookie" type="textarea" :rows="3" placeholder="粘贴 Cookie 字符串..." style="background:#fff;" />
          <div style="margin-top:8px;display:flex;gap:8px;justify-content:flex-end;">
            <el-button type="primary" :loading="cookieDialog.loading" @click="handleSaveCookie" :disabled="!cookieDialog.cookie.trim()">验证并保存</el-button>
          </div>
          <div v-if="cookieDialog.status" style="margin-top:8px;">
            <el-alert :title="cookieDialog.status" :type="cookieDialog.statusType || 'info'" show-icon :closable="false" />
          </div>
        </el-collapse-item>
      </el-collapse>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccountStore } from '../stores/account.js'
import { addAccount, saveAccountCookie, getAccountCookie, switchAccount } from '../api/account.js'
import { ChatDotRound, Goods, Bell, Plus, Link, Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const accountStore = useAccountStore()
const route = useRoute()
const router = useRouter()

const totalUnread = computed(() => accountStore.accounts.reduce((s, a) => s + (a.unreadCount || 0), 0))

const qrCodeUrl = ref(null)
const qrLoading = ref(false)
const activeCollapse = ref([])

const statusDot = (status) => {
  const map = { 0: 'dot-offline', 1: 'dot-online', 2: 'dot-warning', 3: 'dot-danger' }
  return map[status] || 'dot-offline'
}

const statusText = (status) => {
  const map = { 0: '未登录', 1: '在线', 2: 'Cookie失效', 3: '已封禁' }
  return map[status] || '未知'
}

const openGoofish = () => {
  window.open('https://www.goofish.com', '_blank')
}

const handleRefreshQr = async () => {
  qrLoading.value = true
  qrCodeUrl.value = null
  try {
    await fetch('/api/bot/qr-login/start', { method: 'POST' })
    // Wait for QR to be generated
    await new Promise(r => setTimeout(r, 3000))
    qrCodeUrl.value = '/qr_current.png?_t=' + Date.now()
    ElMessage.success('二维码已生成，请用闲鱼App扫码')
  } catch (e) {
    ElMessage.error('生成二维码失败: ' + e.message)
  } finally {
    qrLoading.value = false
  }
}

const cookieDialog = ref({
  visible: false,
  account: null,
  cookie: '',
  status: '',
  statusType: '',
  loading: false,
  existingCookieHint: ''
})
const showAddDialog = ref(false)
const addForm = ref({ alias: '', username: '', nickname: '' })

const handleOpenCookie = async (acc) => {
  cookieDialog.value.account = acc
  cookieDialog.value.cookie = ''
  cookieDialog.value.status = ''
  cookieDialog.value.statusType = ''
  cookieDialog.value.existingCookieHint = ''
  cookieDialog.value.visible = true
  qrCodeUrl.value = null
  activeCollapse.value = []
  try {
    const res = await getAccountCookie(acc.id)
    if (res.hasCookie) {
      cookieDialog.value.existingCookieHint = '此账号已有 Cookie（' + (res.nickname || '') + '），继续操作将覆盖旧状态。'
    }
  } catch (e) {}
  // Auto-load QR
  handleRefreshQr()
}

const handleSaveCookie = async () => {
  const c = cookieDialog.value.cookie.trim()
  if (!c) { ElMessage.warning('请粘贴 Cookie'); return }
  cookieDialog.value.loading = true
  cookieDialog.value.status = '正在验证 Cookie...'
  cookieDialog.value.statusType = 'info'
  try {
    const res = await saveAccountCookie(cookieDialog.value.account.id, c)
    if (res.valid) {
      cookieDialog.value.status = 'Cookie 验证成功！' + (res.nickname || '')
      cookieDialog.value.statusType = 'success'
      ElMessage.success('登录成功！')
      accountStore.fetchAccounts()
      setTimeout(() => { cookieDialog.value.visible = false }, 1500)
    } else {
      cookieDialog.value.status = 'Cookie 无效或已过期。请重新从 goofish.com 复制。'
      cookieDialog.value.statusType = 'warning'
    }
  } catch (e) {
    cookieDialog.value.status = '请求失败: ' + (e.message || '未知错误')
    cookieDialog.value.statusType = 'error'
  } finally {
    cookieDialog.value.loading = false
  }
}

const handleSwitchAccount = async (id) => {
  await switchAccount(id)
  accountStore.setCurrentAccount(id)
}

const handleAddAccount = async () => {
  if (!addForm.value.alias || !addForm.value.username) {
    ElMessage.warning('请填写别名和用户名')
    return
  }
  try {
    await addAccount(addForm.value)
    ElMessage.success('添加成功')
    showAddDialog.value = false
    addForm.value = { alias: '', username: '', nickname: '' }
    accountStore.fetchAccounts()
  } catch (e) {
    ElMessage.error('添加失败: ' + (e.response?.data?.error || e.message || '未知错误'))
  }
}

onMounted(() => {
  accountStore.fetchAccounts().then(() => {
    const active = accountStore.accounts.find(a => a.active)
    if (active) accountStore.setCurrentAccount(active.id)
    else if (accountStore.accounts.length > 0) accountStore.setCurrentAccount(accountStore.accounts[0].id)
  })
  accountStore.connectWebSocket()
})
</script>

<style scoped>
.main-layout { height: 100vh; overflow: hidden; }
.left-panel { background: #fff; border-right: 1px solid #e4e7ed; display: flex; flex-direction: column; overflow-y: auto; }
.panel-logo { padding: 16px 20px; font-size: 18px; font-weight: bold; color: #ff6a00; border-bottom: 1px solid #f0f0f0; }
.account-section { flex: 0 0 auto; }
.section-header { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px 4px; font-size: 13px; color: #909399; }
.account-list { padding: 0 8px; max-height: 260px; overflow-y: auto; }
.account-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; cursor: pointer; transition: background 0.2s; }
.account-item:hover { background: #f5f7fa; }
.account-item.active { background: #ecf5ff; }
.account-info { flex: 1; min-width: 0; }
.account-alias { font-size: 14px; font-weight: 500; display: flex; align-items: center; gap: 6px; }
.account-status { font-size: 12px; color: #909399; }
.dot-online, .dot-offline, .dot-warning, .dot-danger { display: inline-block; width: 6px; height: 6px; border-radius: 50%; }
.dot-online { background: #67c23a; }
.dot-offline { background: #c0c4cc; }
.dot-warning { background: #e6a23c; }
.dot-danger { background: #f56c6c; }
.nav-menu { border-right: none !important; }
.nav-badge { margin-left: auto; margin-right: 8px; }
.main-content { padding: 0 !important; overflow: hidden; background: #f5f7fa; }
</style>
