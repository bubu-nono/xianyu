<template>
  <div style="padding: 24px; height: 100%; overflow-y: auto;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
      <h2 style="margin: 0;">商品管理</h2>
      <div style="display: flex; gap: 12px;">
        <el-select v-model="selectedAccountId" placeholder="选择账号" style="width: 160px;" @change="fetchProducts">
          <el-option v-for="acc in accountStore.accounts" :key="acc.id" :label="acc.alias || acc.username" :value="acc.id" />
        </el-select>
        <el-button type="primary" @click="openAddDialog">发布商品</el-button>
      </div>
    </div>

    <el-table :data="products" border v-loading="loading">
      <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="price" label="价格" width="100">
        <template #default="scope">¥{{ scope.row.price }}</template>
      </el-table-column>
      <el-table-column prop="category" label="分类" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="scope">
          <el-tag :type="statusType(scope.row.status)">{{ statusText(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="viewCount" label="浏览" width="80" />
      <el-table-column prop="wantCount" label="想要" width="80" />
      <el-table-column label="操作" width="220">
        <template #default="scope">
          <el-button type="primary" size="small" @click="openEditDialog(scope.row)">编辑</el-button>
          <el-button v-if="scope.row.status !== 1" type="success" size="small" @click="handleList(scope.row.id)">上架</el-button>
          <el-button v-if="scope.row.status === 1" type="warning" size="small" @click="handleDelist(scope.row.id)">下架</el-button>
          <el-button type="danger" size="small" @click="handleDelete(scope.row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑商品' : '发布商品'" width="600px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="标题"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" rows="4" /></el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="价格"><el-input-number v-model="form.price" :min="0" :precision="2" style="width:100%" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="原价"><el-input-number v-model="form.originalPrice" :min="0" :precision="2" style="width:100%" /></el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="分类"><el-input v-model="form.category" /></el-form-item>
        <el-form-item label="图片URLs"><el-input v-model="form.imageUrls" type="textarea" rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAccountStore } from '../stores/account.js'
import { listProducts, createProduct, updateProduct, listProduct, delistProduct, deleteProduct } from '../api/product.js'
import { ElMessage, ElMessageBox } from 'element-plus'

const accountStore = useAccountStore()
const products = ref([])
const loading = ref(false)
const selectedAccountId = ref(null)
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const form = ref({ title: '', description: '', price: 0, originalPrice: 0, category: '', imageUrls: '' })

const fetchProducts = async () => {
  if (!selectedAccountId.value) return
  loading.value = true
  products.value = await listProducts(selectedAccountId.value)
  loading.value = false
}
const statusText = (s) => ({ 0: '已下架', 1: '上架中', 2: '已售出', 3: '编辑中' }[s] || '未知')
const statusType = (s) => ({ 0: 'info', 1: 'success', 2: 'warning', 3: '' }[s] || '')

const openAddDialog = () => {
  if (!selectedAccountId.value) { ElMessage.warning('请先选择账号'); return }
  isEdit.value = false; editId.value = null
  form.value = { title: '', description: '', price: 0, originalPrice: 0, category: '', imageUrls: '' }
  dialogVisible.value = true
}
const openEditDialog = (row) => {
  isEdit.value = true; editId.value = row.id; form.value = { ...row }
  dialogVisible.value = true
}
const submitForm = async () => {
  if (!form.value.title) { ElMessage.warning('请填写标题'); return }
  const payload = { ...form.value, accountId: selectedAccountId.value }
  if (isEdit.value) { await updateProduct(editId.value, payload); ElMessage.success('更新成功') }
  else { await createProduct(payload); ElMessage.success('创建成功') }
  dialogVisible.value = false; fetchProducts()
}
const handleList = async (id) => { await listProduct(id); ElMessage.success('上架成功'); fetchProducts() }
const handleDelist = async (id) => { await delistProduct(id); ElMessage.success('下架成功'); fetchProducts() }
const handleDelete = async (id) => {
  await ElMessageBox.confirm('确定删除该商品？', '提示', { type: 'warning' })
  await deleteProduct(id); ElMessage.success('删除成功'); fetchProducts()
}

onMounted(() => {
  if (accountStore.currentAccountId) { selectedAccountId.value = accountStore.currentAccountId; fetchProducts() }
})
</script>
