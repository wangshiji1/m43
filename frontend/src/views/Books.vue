<template>
  <div class="books-page">
    <div class="page-container">
      <div class="page-header">
        <h1 class="page-title">古籍管理</h1>
        <el-button type="primary" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
          创建古籍
        </el-button>
      </div>

      <el-card class="filter-card">
        <el-form :inline="true" :model="filterForm" class="filter-form">
          <el-form-item label="关键词">
            <el-input v-model="filterForm.keyword" placeholder="搜索书名或作者" clearable @input="loadBooks" />
          </el-form-item>
          <el-form-item label="朝代">
            <el-select v-model="filterForm.dynasty" placeholder="全部朝代" clearable @change="loadBooks">
              <el-option label="先秦" value="先秦" />
              <el-option label="汉" value="汉" />
              <el-option label="唐" value="唐" />
              <el-option label="宋" value="宋" />
              <el-option label="元" value="元" />
              <el-option label="明" value="明" />
              <el-option label="清" value="清" />
              <el-option label="现代" value="现代" />
            </el-select>
          </el-form-item>
          <el-form-item label="分类">
            <el-input v-model="filterForm.category" placeholder="分类" clearable @input="loadBooks" />
          </el-form-item>
        </el-form>
      </el-card>

      <el-row :gutter="16" class="books-grid">
        <el-col :span="6" v-for="book in books" :key="book.id">
          <BookCard :book="book" @click="goToBook(book)" />
        </el-col>
      </el-row>

      <el-empty v-if="books.length === 0 && !loading" description="暂无古籍，点击右上角创建" />

      <div class="pagination" v-if="total > 0">
        <el-pagination
          v-model:current-page="filterForm.page"
          v-model:page-size="filterForm.limit"
          :total="total"
          layout="total, sizes, prev, pager, next"
          :page-sizes="[12, 24, 48, 96]"
          @size-change="loadBooks"
          @current-change="loadBooks"
        />
      </div>
    </div>

    <el-dialog v-model="showCreateDialog" title="创建新古籍" width="500px">
      <el-form :model="newBookForm" label-width="80px">
        <el-form-item label="书名" required>
          <el-input v-model="newBookForm.title" placeholder="请输入书名" />
        </el-form-item>
        <el-form-item label="作者">
          <el-input v-model="newBookForm.author" placeholder="请输入作者" />
        </el-form-item>
        <el-form-item label="朝代">
          <el-select v-model="newBookForm.dynasty" placeholder="请选择朝代" style="width: 100%;">
            <el-option label="先秦" value="先秦" />
            <el-option label="汉" value="汉" />
            <el-option label="唐" value="唐" />
            <el-option label="宋" value="宋" />
            <el-option label="元" value="元" />
            <el-option label="明" value="明" />
            <el-option label="清" value="清" />
            <el-option label="现代" value="现代" />
          </el-select>
        </el-form-item>
        <el-form-item label="分类">
          <el-input v-model="newBookForm.category" placeholder="请输入分类" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="newBookForm.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="公开">
          <el-switch v-model="newBookForm.is_public" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreateBook">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getBooksApi, createBookApi } from '@/api/books'
import BookCard from '@/components/BookCard.vue'

const router = useRouter()
const books = ref([])
const total = ref(0)
const loading = ref(false)
const showCreateDialog = ref(false)
const creating = ref(false)

const filterForm = reactive({
  keyword: '',
  dynasty: '',
  category: '',
  page: 1,
  limit: 12
})

const newBookForm = reactive({
  title: '',
  author: '',
  dynasty: '',
  category: '',
  description: '',
  is_public: true
})

const loadBooks = async () => {
  loading.value = true
  try {
    const result = await getBooksApi({
      keyword: filterForm.keyword || undefined,
      dynasty: filterForm.dynasty || undefined,
      category: filterForm.category || undefined,
      skip: (filterForm.page - 1) * filterForm.limit,
      limit: filterForm.limit
    })
    books.value = Array.isArray(result) ? result : (result.items || [])
    total.value = Array.isArray(result) ? result.length : (result.total || result.length || 0)
  } catch (error) {
    ElMessage.error('加载古籍列表失败')
  } finally {
    loading.value = false
  }
}

const handleCreateBook = async () => {
  if (!newBookForm.title) {
    ElMessage.warning('请输入书名')
    return
  }
  try {
    creating.value = true
    const book = await createBookApi(newBookForm)
    ElMessage.success('创建成功')
    showCreateDialog.value = false
    router.push(`/books/${book.id}`)
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    creating.value = false
  }
}

const goToBook = (book) => {
  router.push(`/books/${book.id}`)
}

onMounted(() => {
  loadBooks()
})
</script>

<style lang="scss" scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.filter-card {
  margin-bottom: 20px;

  .filter-form {
    margin: 0;
  }
}

.books-grid {
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
