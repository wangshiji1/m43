<template>
  <div class="home-page">
    <div class="page-container">
      <h1 class="page-title">古籍整理平台</h1>
      
      <el-row :gutter="20" class="stats-row">
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon book-icon">
                <el-icon :size="32"><Reading /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ stats.books }}</div>
                <div class="stat-label">古籍总数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon version-icon">
                <el-icon :size="32"><Files /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ stats.versions }}</div>
                <div class="stat-label">版本总数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon page-icon">
                <el-icon :size="32"><Document /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ stats.pages }}</div>
                <div class="stat-label">页面总数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon graph-icon">
                <el-icon :size="32"><Connection /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ stats.entities }}</div>
                <div class="stat-label">知识实体</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="20" class="content-row">
        <el-col :span="16">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>最近古籍</span>
                <el-button type="primary" size="small" @click="$router.push('/books')">
                  查看全部
                </el-button>
              </div>
            </template>
            <el-row :gutter="16">
              <el-col :span="12" v-for="book in recentBooks" :key="book.id">
                <BookCard :book="book" @click="goToBook(book)" />
              </el-col>
            </el-row>
            <el-empty v-if="recentBooks.length === 0" description="暂无古籍，点击右上角创建" />
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card class="quick-actions">
            <template #header>
              <span>快捷操作</span>
            </template>
            <div class="action-list">
              <el-button type="primary" size="large" class="action-btn" @click="showCreateDialog = true">
                <el-icon><Plus /></el-icon>
                创建古籍
              </el-button>
              <el-button type="success" size="large" class="action-btn" @click="$router.push('/comparison')">
                <el-icon><Files /></el-icon>
                版本比对
              </el-button>
              <el-button type="warning" size="large" class="action-btn" @click="$router.push('/graph')">
                <el-icon><Connection /></el-icon>
                知识图谱
              </el-button>
            </div>
          </el-card>

          <el-card class="system-info" style="margin-top: 20px;">
            <template #header>
              <span>系统信息</span>
            </template>
            <div class="info-list">
              <div class="info-item">
                <span class="info-label">平台版本</span>
                <span class="info-value">1.0.0</span>
              </div>
              <div class="info-item">
                <span class="info-label">OCR引擎</span>
                <span class="info-value">Tesseract-OCR</span>
              </div>
              <div class="info-item">
                <span class="info-label">图数据库</span>
                <span class="info-value">Neo4j</span>
              </div>
              <div class="info-item">
                <span class="info-label">异体字库</span>
                <span class="info-value">内置</span>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <el-dialog v-model="showCreateDialog" title="创建新古籍" width="500px">
      <el-form :model="newBookForm" label-width="80px">
        <el-form-item label="书名">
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
const recentBooks = ref([])
const showCreateDialog = ref(false)
const creating = ref(false)

const stats = ref({
  books: 0,
  versions: 0,
  pages: 0,
  entities: 0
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
  try {
    const books = await getBooksApi({ limit: 4 })
    recentBooks.value = books
    stats.value.books = books.length
  } catch (error) {
    console.error('加载古籍失败:', error)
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
.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  .stat-content {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .stat-icon {
    width: 60px;
    height: 60px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;

    &.book-icon { background: linear-gradient(135deg, #667eea, #764ba2); }
    &.version-icon { background: linear-gradient(135deg, #f093fb, #f5576c); }
    &.page-icon { background: linear-gradient(135deg, #4facfe, #00f2fe); }
    &.graph-icon { background: linear-gradient(135deg, #43e97b, #38f9d7); }
  }

  .stat-number {
    font-size: 28px;
    font-weight: 600;
    color: #303133;
    line-height: 1.2;
  }

  .stat-label {
    font-size: 14px;
    color: #909399;
  }
}

.content-row {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.quick-actions {
  .action-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .action-btn {
    justify-content: flex-start;
    padding-left: 20px;
  }
}

.system-info {
  .info-list {
    .info-item {
      display: flex;
      justify-content: space-between;
      padding: 8px 0;
      border-bottom: 1px solid #ebeef5;

      &:last-child {
        border-bottom: none;
      }
    }

    .info-label {
      color: #909399;
    }

    .info-value {
      color: #303133;
      font-weight: 500;
    }
  }
}
</style>
