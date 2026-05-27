<template>
  <div class="book-detail-page">
    <div class="page-container">
      <div class="book-header">
        <div class="book-info">
          <h1 class="book-title">{{ book?.title }}</h1>
          <div class="book-meta">
            <el-tag v-if="book?.author" type="info">作者：{{ book.author }}</el-tag>
            <el-tag v-if="book?.dynasty" type="success">朝代：{{ book.dynasty }}</el-tag>
            <el-tag v-if="book?.category" type="warning">分类：{{ book.category }}</el-tag>
            <el-tag :type="book?.is_public ? 'success' : 'info'">
              {{ book?.is_public ? '公开' : '私有' }}
            </el-tag>
          </div>
          <p class="book-description" v-if="book?.description">{{ book.description }}</p>
        </div>
        <div class="book-actions">
          <el-button @click="$router.back()">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-button>
          <el-button type="primary" @click="showAddVersionDialog = true">
            <el-icon><Plus /></el-icon>
            添加版本
          </el-button>
          <el-button type="warning" @click="showEditDialog = true">
            <el-icon><Edit /></el-icon>
            编辑
          </el-button>
        </div>
      </div>

      <el-tabs v-model="activeTab" class="book-tabs">
        <el-tab-pane label="版本列表" name="versions">
          <div class="versions-list">
            <div v-for="version in versions" :key="version.id" class="version-card">
              <div class="version-header">
                <div class="version-info">
                  <h3 class="version-name">{{ version.version_name }}</h3>
                  <div class="version-meta">
                    <el-tag v-if="version.dynasty" size="small">{{ version.dynasty }}</el-tag>
                    <el-tag v-if="version.is_original" type="success" size="small">原版</el-tag>
                    <span class="page-count">{{ version.pages?.length || 0 }} 页</span>
                    <span class="create-time">{{ formatDate(version.created_at) }}</span>
                  </div>
                </div>
                <div class="version-actions">
                  <el-button size="small" @click="goToEditor(version)">
                    <el-icon><Edit /></el-icon>
                    编辑
                  </el-button>
                  <el-button size="small" type="primary" @click="uploadPageForVersion(version)">
                    <el-icon><Upload /></el-icon>
                    上传页面
                  </el-button>
                  <el-dropdown size="small" @command="(cmd) => handleExport(version, cmd)">
                    <el-button size="small" type="success">
                      <el-icon><Download /></el-icon>
                      导出
                      <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                    </el-button>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item command="standard">规范古籍文本</el-dropdown-item>
                        <el-dropdown-item command="tei">TEI/XML 格式</el-dropdown-item>
                        <el-dropdown-item command="json">JSON 结构化</el-dropdown-item>
                        <el-dropdown-item command="package">完整整理包</el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </div>
              </div>
              <div v-if="version.pages && version.pages.length > 0" class="pages-preview">
                <div
                  v-for="page in version.pages.slice(0, 5)"
                  :key="page.id"
                  class="page-thumb"
                  @click="goToPage(version.id, page.id)"
                >
                  <div class="thumb-image" v-if="page.image_path">
                    <img :src="`/uploads/${page.image_path}`" :alt="`第${page.page_number}页`" />
                  </div>
                  <div class="thumb-placeholder" v-else>
                    <el-icon><Document /></el-icon>
                  </div>
                  <span class="page-number">第{{ page.page_number }}页</span>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="知识图谱" name="graph">
          <div class="graph-section">
            <div class="graph-actions">
              <el-button type="primary" @click="buildGraph">
                <el-icon><Connection /></el-icon>
                构建完整知识图谱
              </el-button>
              <el-button type="success" @click="buildPersonPlaceGraph">
                <el-icon><User /></el-icon>
                构建人物地域图谱
              </el-button>
              <el-button @click="goToGraphView">
                <el-icon><DataAnalysis /></el-icon>
                查看图谱可视化
              </el-button>
            </div>
            <el-alert
              title="知识图谱构建说明"
              type="info"
              :closable="false"
              style="margin-top: 16px;"
            >
              <ul>
                <li>系统将自动从文本中提取人物、地点、书籍、朝代等实体</li>
                <li>基于实体出现位置的邻近度，自动构建人物-地域、人物-人物、人物-书籍等关联</li>
                <li>可前往「图谱可视化」页面以 ECharts 力导向图查看完整网络</li>
              </ul>
            </el-alert>

            <div v-if="buildResult" class="build-result" style="margin-top: 20px;">
              <el-descriptions :column="3" border>
                <el-descriptions-item label="提取实体数">{{ buildResult.entities_extracted || 0 }}</el-descriptions-item>
                <el-descriptions-item label="创建实体数">{{ buildResult.entities_created || 0 }}</el-descriptions-item>
                <el-descriptions-item label="构建关系数">{{ buildResult.relations_created || 0 }}</el-descriptions-item>
                <el-descriptions-item label="人物数量">{{ buildResult.persons_count || 0 }}</el-descriptions-item>
                <el-descriptions-item label="地点数量">{{ buildResult.places_count || 0 }}</el-descriptions-item>
                <el-descriptions-item label="书籍实体">{{ buildResult.book_entity?.name || '-' }}</el-descriptions-item>
              </el-descriptions>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="注释管理" name="annotations">
          <div class="annotations-section">
            <p>注释管理功能</p>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <el-dialog v-model="showAddVersionDialog" title="添加版本" width="500px">
      <el-form :model="versionForm" label-width="80px">
        <el-form-item label="版本名称" required>
          <el-input v-model="versionForm.version_name" placeholder="如：宋刻本、明抄本等" />
        </el-form-item>
        <el-form-item label="朝代">
          <el-select v-model="versionForm.dynasty" placeholder="请选择朝代" style="width: 100%;">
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
        <el-form-item label="来源">
          <el-input v-model="versionForm.source" placeholder="版本来源" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="versionForm.description" type="textarea" :rows="3" placeholder="版本描述" />
        </el-form-item>
        <el-form-item label="原版">
          <el-switch v-model="versionForm.is_original" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddVersionDialog = false">取消</el-button>
        <el-button type="primary" :loading="addingVersion" @click="handleAddVersion">添加</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showUploadDialog" title="上传页面图片" width="500px">
      <el-form label-width="80px">
        <el-form-item label="页码" required>
          <el-input-number v-model="uploadPageNumber" :min="1" />
        </el-form-item>
        <el-form-item label="图片" required>
          <el-upload
            :auto-upload="false"
            :limit="1"
            accept="image/*"
            :on-change="handleFileChange"
          >
            <el-button type="primary">
              <el-icon><Upload /></el-icon>
              选择图片
            </el-button>
            <template #tip>
              <div class="el-upload__tip">支持 jpg、png、tiff 等格式</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showUploadDialog = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="handleUploadPage">上传</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showEditDialog" title="编辑古籍" width="500px">
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="书名" required>
          <el-input v-model="editForm.title" />
        </el-form-item>
        <el-form-item label="作者">
          <el-input v-model="editForm.author" />
        </el-form-item>
        <el-form-item label="朝代">
          <el-select v-model="editForm.dynasty" style="width: 100%;">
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
          <el-input v-model="editForm.category" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" :loading="editing" @click="handleEditBook">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getBookApi, getBookVersionsApi, createVersionApi, updateBookApi, uploadPageImageApi } from '@/api/books'
import { buildKnowledgeGraphApi } from '@/api/graph'
import { exportStandardApi, exportTeiApi, exportJsonApi, exportPackageApi } from '@/api/storage'

const route = useRoute()
const router = useRouter()
const bookId = route.params.id

const book = ref(null)
const versions = ref([])
const activeTab = ref('versions')
const showAddVersionDialog = ref(false)
const showUploadDialog = ref(false)
const showEditDialog = ref(false)
const addingVersion = ref(false)
const uploading = ref(false)
const editing = ref(false)
const exporting = ref(false)
const selectedVersion = ref(null)
const uploadPageNumber = ref(1)
const uploadFile = ref(null)
const buildResult = ref(null)

const versionForm = reactive({
  version_name: '',
  dynasty: '',
  source: '',
  description: '',
  is_original: false
})

const editForm = reactive({
  title: '',
  author: '',
  dynasty: '',
  category: '',
  description: '',
  is_public: true
})

const loadBook = async () => {
  try {
    book.value = await getBookApi(bookId)
    Object.assign(editForm, book.value)
  } catch (error) {
    ElMessage.error('加载书籍信息失败')
  }
}

const loadVersions = async () => {
  try {
    versions.value = await getBookVersionsApi(bookId)
  } catch (error) {
    ElMessage.error('加载版本列表失败')
  }
}

const handleAddVersion = async () => {
  if (!versionForm.version_name) {
    ElMessage.warning('请输入版本名称')
    return
  }
  try {
    addingVersion.value = true
    await createVersionApi(bookId, versionForm)
    ElMessage.success('添加成功')
    showAddVersionDialog.value = false
    loadVersions()
    versionForm.version_name = ''
    versionForm.dynasty = ''
    versionForm.source = ''
    versionForm.description = ''
    versionForm.is_original = false
  } catch (error) {
    ElMessage.error('添加失败')
  } finally {
    addingVersion.value = false
  }
}

const handleEditBook = async () => {
  if (!editForm.title) {
    ElMessage.warning('请输入书名')
    return
  }
  try {
    editing.value = true
    await updateBookApi(bookId, editForm)
    ElMessage.success('保存成功')
    showEditDialog.value = false
    loadBook()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    editing.value = false
  }
}

const uploadPageForVersion = (version) => {
  selectedVersion.value = version
  showUploadDialog.value = true
}

const handleFileChange = (file) => {
  uploadFile.value = file.raw
}

const handleUploadPage = async () => {
  if (!uploadFile.value) {
    ElMessage.warning('请选择图片')
    return
  }
  try {
    uploading.value = true
    await uploadPageImageApi(selectedVersion.value.id, uploadPageNumber.value, uploadFile.value)
    ElMessage.success('上传成功')
    showUploadDialog.value = false
    loadVersions()
    uploadFile.value = null
  } catch (error) {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const goToEditor = (version) => {
  if (version.pages && version.pages.length > 0) {
    router.push(`/editor/${version.id}/${version.pages[0].id}`)
  } else {
    ElMessage.warning('该版本暂无页面，请先上传页面图片')
  }
}

const goToPage = (versionId, pageId) => {
  router.push(`/editor/${versionId}/${pageId}`)
}

const buildGraph = async () => {
  if (versions.value.length === 0) {
    ElMessage.warning('请先添加版本')
    return
  }
  try {
    const result = await buildKnowledgeGraphApi(versions.value[0].id, true)
    buildResult.value = result
    ElMessage.success(`成功提取 ${result.entities_extracted} 个实体，构建 ${result.relations_created} 条关系`)
  } catch (error) {
    ElMessage.error('构建知识图谱失败')
  }
}

const buildPersonPlaceGraph = async () => {
  if (versions.value.length === 0) {
    ElMessage.warning('请先添加版本')
    return
  }
  try {
    const result = await buildKnowledgeGraphApi(versions.value[0].id, true)
    buildResult.value = result
    ElMessage.success(`人物地域图谱构建完成，人物：${result.persons_count}，地点：${result.places_count}`)
  } catch (error) {
    ElMessage.error('构建人物地域图谱失败')
  }
}

const goToGraphView = () => {
  router.push('/graph')
}

const handleExport = async (version, format) => {
  if (!version) return
  try {
    exporting.value = true
    let result
    const formatNames = {
      standard: '规范古籍文本',
      tei: 'TEI/XML 格式',
      json: 'JSON 结构化',
      package: '完整整理包'
    }

    switch (format) {
      case 'standard':
        result = await exportStandardApi(version.id)
        break
      case 'tei':
        result = await exportTeiApi(version.id)
        break
      case 'json':
        result = await exportJsonApi(version.id)
        break
      case 'package':
        result = await exportPackageApi(version.id, false)
        break
      default:
        result = await exportStandardApi(version.id)
    }

    if (result.success) {
      ElMessage.success(`${formatNames[format] || '文件'}导出成功`)
      if (result.url) {
        window.open(result.url, '_blank')
      }
    } else {
      ElMessage.error('导出失败')
    }
  } catch (error) {
    ElMessage.error('导出失败：' + (error?.response?.data?.detail || error.message))
  } finally {
    exporting.value = false
  }
}

const formatDate = (date) => {
  if (!date) return ''
  return new Date(date).toLocaleDateString('zh-CN')
}

onMounted(() => {
  loadBook()
  loadVersions()
})
</script>

<style lang="scss" scoped>
.book-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.book-info {
  flex: 1;
}

.book-title {
  font-size: 28px;
  font-weight: 600;
  margin: 0 0 12px 0;
  color: #303133;
}

.book-meta {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.book-description {
  color: #606266;
  line-height: 1.6;
  margin: 0;
}

.book-actions {
  display: flex;
  gap: 8px;
}

.book-tabs {
  margin-top: 24px;
}

.versions-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.version-card {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 16px;
  transition: box-shadow 0.2s;

  &:hover {
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  }
}

.version-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.version-name {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 8px 0;
  color: #303133;
}

.version-meta {
  display: flex;
  align-items: center;
  gap: 8px;

  .page-count,
  .create-time {
    font-size: 12px;
    color: #909399;
  }
}

.pages-preview {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding: 8px 0;
}

.page-thumb {
  flex-shrink: 0;
  cursor: pointer;
  text-align: center;

  .thumb-image,
  .thumb-placeholder {
    width: 80px;
    height: 100px;
    border: 1px solid #ebeef5;
    border-radius: 4px;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #f5f7fa;
    margin-bottom: 4px;

    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .el-icon {
      font-size: 32px;
      color: #c0c4cc;
    }
  }

  .page-number {
    font-size: 12px;
    color: #606266;
  }

  &:hover {
    .thumb-image,
    .thumb-placeholder {
      border-color: #409eff;
    }
  }
}

.graph-section,
.annotations-section {
  padding: 16px 0;
}
</style>
