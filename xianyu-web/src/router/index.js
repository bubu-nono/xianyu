import { createRouter, createWebHashHistory } from 'vue-router'
import MainLayout from '../views/MainLayout.vue'
import ChatView from '../views/ChatView.vue'
import MessageCenter from '../views/MessageCenter.vue'
import ProductManage from '../views/ProductManage.vue'

const routes = [
  {
    path: '/',
    component: MainLayout,
    redirect: '/chat',
    children: [
      { path: '/chat', name: 'Chat', component: ChatView, meta: { title: '聊天' } },
      { path: '/products', name: 'ProductManage', component: ProductManage, meta: { title: '商品管理' } },
      { path: '/messages', name: 'MessageCenter', component: MessageCenter, meta: { title: '消息中心' } }
    ]
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

export default router
