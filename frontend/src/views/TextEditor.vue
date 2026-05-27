<template>
  <div class="text-editor-page">
    <div class="editor-header">
      <div class="header-left">
        <el-button @click="$router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <div class="version-info">
          <h2 class="version-name">{{ version?.version_name }}</h2>
          <el-tag size="small" v-if="version?.dynasty">{{ version.dynasty }}</el-tag>
        </div>
      </div>
      <div class="header-right">
        <el-select v-model="currentPageId" @change="goToPage" style="width: 150px;">
          <el-option
            v-for="page in pages"
            :key="page.id"
            :label="`第 ${page.page_number} 页`"
            :value="page.id"
          />
        </el-select>
        <el-button type="primary" :loading="saving" @click="savePage">
          <el-icon><Check /></el-icon>
          保存
        </el-button>
      </div>
    </div>

    <div class="editor-content">
      <div class="image-pane">
        <div class="pane-header">
          <span>扫描件预览</span>
          <el-button-group>
            <el-button size="small" @click="zoomOut">
              <el-icon><ZoomOut /></el-icon>
            </el-button>
            <el-button size="small" @click="zoomIn">
              <el-icon><ZoomIn /></el-icon>
            </el-button>
            <el-button size="small" @click="resetZoom">
              <el-icon><Refresh /></el-icon>
            </el-button>
          </el-button-group>
        </div>
        <div class="image-container" v-if="currentPage?.image_path" ref="imageContainer">
          <img
            v-if="imageLoaded"
            :src="`/uploads/${currentPage.image_path}`"
            :style="{ transform: `scale(${zoom})` }"
            alt="扫描件"
            @load="onImageLoad"
          />
          <div v-else class="image-loading">
            <el-icon :size="48" class="loading-icon"><Loading /></el-icon>
            <p>图片加载中...</p>
          </div>
        </div>
        <el-empty v-else description="暂无扫描图片" />
      </div>

      <div class="text-pane">
        <div class="pane-header">
          <span>文字编辑</span>
          <el-button-group>
            <el-button size="small" type="primary" :loading="recognizing" @click="doOCR">
              <el-icon><Camera /></el-icon>
              OCR识别
            </el-button>
            <el-button size="small" type="success" :loading="proofreading" @click="doProofread">
              <el-icon><Edit /></el-icon>
              校对建议
            </el-button>
          </el-button-group>
        </div>
        <div class="editor-toolbar">
          <el-select v-model="selectedChar" size="small" placeholder="选中文字查询异体字" style="width: 200px;">
          </el-select>
          <el-button size="small" @click="showVariantDialog = true">
            <el-icon><InfoFilled /></el-icon>
            异体字查询
          </el-button>
        </div>
        <textarea
          v-model="editedText"
          class="text-editor"
          placeholder="请输入或校对文字..."
          @select="handleTextSelect"
        ></textarea>
        <div class="editor-footer">
          <div class="text-stats">
            <span>字数：{{ editedText?.length || 0 }}</span>
            <span v-if="currentPage?.status">状态：{{ statusMap[currentPage.status] || currentPage.status }}</span>
          </div>
          <div class="confidence-info" v-if="currentPage?.ocr_confidence?.average">
            OCR置信度：{{ (currentPage.ocr_confidence.average * 100).toFixed(1) }}%
          </div>
        </div>
      </div>
    </div>

    <div class="annotations-pane" v-if="showAnnotations">
      <div class="pane-header">
        <span>注释管理</span>
        <el-button size="small" type="primary" @click="showAddAnnotationDialog = true">
          <el-icon><Plus /></el-icon>
          添加注释
        </el-button>
      </div>
      <div class="annotations-list">
        <div v-for="ann in annotations" :key="ann.id" class="annotation-item">
          <div class="annotation-header">
            <el-tag size="small" :type="annotationTypeMap[ann.annotation_type] || 'info'">
              {{ ann.annotation_type || '注释' }}
            </el-tag>
            <div class="annotation-actions">
              <el-button size="small" @click="editAnnotation(ann)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button size="small" type="danger" @click="deleteAnnotation(ann)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
          <div class="annotation-text">{{ ann.text }}</div>
          <div class="annotation-comment" v-if="ann.comment">{{ ann.comment }}</div>
        </div>
        <el-empty v-if="annotations.length === 0" description="暂无注释" />
      </div>
    </div>

    <el-dialog v-model="showVariantDialog" title="异体字查询" width="400px">
      <el-input
        v-model="queryChar"
        placeholder="请输入要查询的汉字"
        maxlength="1"
        @keyup.enter="queryVariant"
      >
        <template #append>
          <el-button @click="queryVariant">查询</el-button>
        </template>
      </el-input>
      <div v-if="variantResult" class="variant-result">
        <div class="variant-item">
          <span class="label">原字：</span>
          <span class="char">{{ variantResult.original_char }}</span>
        </div>
        <div class="variant-item" v-if="variantResult.standard_char">
          <span class="label">规范字：</span>
          <span class="char standard">{{ variantResult.standard_char }}</span>
        </div>
        <div class="variant-item">
          <span class="label">异体字：</span>
          <span class="variants">
            <span v-for="(v, i) in variantResult.variants" :key="i" class="char variant">{{ v }}</span>
            <span v-if="variantResult.variants.length === 0" class="no-variant">无</span>
          </span>
        </div>
        <div class="variant-item">
          <span class="label">来源：</span>
          <span>{{ variantResult.sources.join('、') }}</span>
        </div>
      </div>
    </el-dialog>

    <el-dialog v-model="showAddAnnotationDialog" title="添加注释" width="500px">
      <el-form :model="annotationForm" label-width="80px">
        <el-form-item label="类型">
          <el-select v-model="annotationForm.annotation_type" style="width: 100%;">
            <el-option label="校勘记" value="校勘记" />
            <el-option label="注释" value="注释" />
            <el-option label="翻译" value="翻译" />
            <el-option label="评论" value="评论" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="原文">
          <el-input v-model="annotationForm.text" type="textarea" :rows="3" placeholder="选中的原文或输入原文" />
        </el-form-item>
        <el-form-item label="注释">
          <el-input v-model="annotationForm.comment" type="textarea" :rows="4" placeholder="请输入注释内容" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddAnnotationDialog = false">取消</el-button>
        <el-button type="primary" @click="saveAnnotation">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showSuggestionsDialog" title="校对建议" width="600px">
      <div class="suggestions-list">
        <div v-for="(suggestion, index) in proofreadSuggestions" :key="index" class="suggestion-item">
          <div class="suggestion-header">
            <el-tag size="small" :type="suggestion.type === 'variant' ? 'warning' : 'info'">
              {{ suggestion.type === 'variant' ? '异体字' : '低置信度' }}
            </el-tag>
            <span class="position">位置：{{ suggestion.position }}</span>
          </div>
          <div class="suggestion-content">
            <span class="original">原文：<strong>{{ suggestion.original_char }}</strong></span>
            <span class="arrow">→</span>
            <span class="suggested">建议：
              <el-tag
                v-for="(char, i) in (suggestion.suggested_char ? [suggestion.suggested_char] : (suggestion.suggested_chars || []))"
                :key="i"
                size="small"
                type="success"
                class="suggest-tag"
                @click="applySuggestion(suggestion, char)"
              >{{ char }}</el-tag>
            </span>
          </div>
        </div>
        <el-empty v-if="proofreadSuggestions.length === 0" description="暂无校对建议" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, nextTick, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getVersionApi, getVersionPagesApi, getPageApi, updatePageApi } from '@/api/books'
import { recognizePageApi, getProofreadSuggestionsApi, getVariantCharsApi } from '@/api/ocr'
import { getAnnotationsApi, createAnnotationApi, deleteAnnotationApi } from '@/api/annotations'

const route = useRoute()
const router = useRouter()
const versionId = route.params.versionId
const pageId = route.params.pageId

const version = ref(null)
const pages = ref([])
const currentPageId = ref(pageId)
const currentPage = ref(null)
const editedText = ref('')
const zoom = ref(1)
const recognizing = ref(false)
const proofreading = ref(false)
const saving = ref(false)
const showAnnotations = ref(true)
const annotations = ref([])
const showVariantDialog = ref(false)
const showAddAnnotationDialog = ref(false)
const showSuggestionsDialog = ref(false)
const queryChar = ref('')
const selectedChar = ref('')
const variantResult = ref(null)
const proofreadSuggestions = ref([])
const imageContainer = ref(null)
const imageLoaded = ref(false)
const virtualScrollState = reactive({
  visibleStart: 0,
  visibleEnd: 1000,
  rowHeight: 32,
  totalRows: 0
})

const annotationForm = reactive({
  text: '',
  annotation_type: '注释',
  comment: ''
})

const statusMap = {
  pending: '待处理',
  ocr_done: 'OCR完成',
  proofreading: '校对中',
  completed: '已完成'
}

const annotationTypeMap = {
  '校勘记': 'warning',
  '注释': 'primary',
  '翻译': 'success',
  '评论': 'info',
  '其他': 'info'
}

const loadVersion = async () => {
  try {
    version.value = await getVersionApi(versionId)
  } catch (error) {
    ElMessage.error('加载版本信息失败')
  }
}

const loadPages = async () => {
  try {
    pages.value = await getVersionPagesApi(versionId)
  } catch (error) {
    ElMessage.error('加载页面列表失败')
  }
}

const loadCurrentPage = async () => {
  try {
    imageLoaded.value = false
    currentPage.value = await getPageApi(currentPageId.value)
    editedText.value = currentPage.value.corrected_text || currentPage.value.ocr_text || ''
    virtualScrollState.totalRows = Math.ceil(editedText.value.length / 50)
    await nextTick()
    if (currentPage.value?.image_path) {
      const img = new Image()
      img.onload = () => {
        imageLoaded.value = true
      }
      img.onerror = () => {
        imageLoaded.value = true
      }
      img.src = `/uploads/${currentPage.value.image_path}`
    } else {
      imageLoaded.value = true
    }
  } catch (error) {
    ElMessage.error('加载页面失败')
    imageLoaded.value = true
  }
}

const onImageLoad = () => {
  imageLoaded.value = true
}

const handleScroll = (e) => {
  if (!e.target) return
  const { scrollTop, clientHeight } = e.target
  const startRow = Math.floor(scrollTop / virtualScrollState.rowHeight)
  const visibleRows = Math.ceil(clientHeight / virtualScrollState.rowHeight) + 5
  virtualScrollState.visibleStart = Math.max(0, startRow * 50)
  virtualScrollState.visibleEnd = (startRow + visibleRows) * 50
}

const loadAnnotations = async () => {
  try {
    annotations.value = await getAnnotationsApi({
      version_id: versionId,
      page_id: currentPageId.value
    })
  } catch (error) {
    console.error('加载注释失败:', error)
  }
}

const goToPage = () => {
  router.push(`/editor/${versionId}/${currentPageId.value}`)
}

const zoomIn = () => {
  zoom.value = Math.min(zoom.value + 0.1, 3)
}

const zoomOut = () => {
  zoom.value = Math.max(zoom.value - 0.1, 0.5)
}

const resetZoom = () => {
  zoom.value = 1
}

const doOCR = async () => {
  if (!currentPage.value?.image_path) {
    ElMessage.warning('请先上传扫描图片')
    return
  }
  try {
    recognizing.value = true
    const result = await recognizePageApi(currentPageId.value)
    if (result.success) {
      editedText.value = result.text
      ElMessage.success('OCR识别成功')
      loadCurrentPage()
    } else {
      ElMessage.error(result.error || 'OCR识别失败')
    }
  } catch (error) {
    ElMessage.error('OCR识别失败')
  } finally {
    recognizing.value = false
  }
}

const doProofread = async () => {
  if (!currentPage.value?.ocr_text) {
    ElMessage.warning('请先进行OCR识别')
    return
  }
  try {
    proofreading.value = true
    const result = await getProofreadSuggestionsApi(currentPageId.value)
    proofreadSuggestions.value = result.suggestions || []
    showSuggestionsDialog.value = true
  } catch (error) {
    ElMessage.error('获取校对建议失败')
  } finally {
    proofreading.value = false
  }
}

const applySuggestion = (suggestion, char) => {
  if (suggestion.position !== undefined && editedText.value) {
    const textArr = editedText.value.split('')
    textArr[suggestion.position] = char
    editedText.value = textArr.join('')
    ElMessage.success('已应用建议')
  }
}

const savePage = async () => {
  try {
    saving.value = true
    await updatePageApi(currentPageId.value, {
      corrected_text: editedText.value,
      status: 'proofreading'
    })
    ElMessage.success('保存成功')
    loadCurrentPage()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const handleTextSelect = (e) => {
  const text = e.target.value.substring(e.target.selectionStart, e.target.selectionEnd)
  if (text && text.length === 1) {
    selectedChar.value = text
    queryChar.value = text
    queryVariant()
  }
}

const queryVariant = async () => {
  if (!queryChar.value) return
  try {
    variantResult.value = await getVariantCharsApi(queryChar.value)
  } catch (error) {
    ElMessage.error('查询异体字失败')
  }
}

const saveAnnotation = async () => {
  if (!annotationForm.text) {
    ElMessage.warning('请输入原文')
    return
  }
  try {
    await createAnnotationApi({
      ...annotationForm,
      version_id: versionId,
      page_id: currentPageId.value
    })
    ElMessage.success('添加注释成功')
    showAddAnnotationDialog.value = false
    annotationForm.text = ''
    annotationForm.comment = ''
    loadAnnotations()
  } catch (error) {
    ElMessage.error('添加注释失败')
  }
}

const editAnnotation = (ann) => {
  annotationForm.text = ann.text
  annotationForm.annotation_type = ann.annotation_type
  annotationForm.comment = ann.comment
  showAddAnnotationDialog.value = true
}

const deleteAnnotation = async (ann) => {
  try {
    await ElMessageBox.confirm('确定要删除这条注释吗？', '提示', {
      type: 'warning'
    })
    await deleteAnnotationApi(ann.id)
    ElMessage.success('删除成功')
    loadAnnotations()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

watch(() => route.params.pageId, (newPageId) => {
  currentPageId.value = newPageId
  loadCurrentPage()
  loadAnnotations()
})

let textareaEl = null

onMounted(() => {
  loadVersion()
  loadPages()
  loadCurrentPage()
  loadAnnotations()
  nextTick(() => {
    textareaEl = document.querySelector('.text-editor')
    if (textareaEl) {
      textareaEl.addEventListener('scroll', handleScroll, { passive: true })
    }
  })
})

onBeforeUnmount(() => {
  if (textareaEl) {
    textareaEl.removeEventListener('scroll', handleScroll)
  }
})
</script>

<style lang="scss" scoped>
.text-editor-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 60px);
  background: #f5f7fa;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .version-info {
    display: flex;
    align-items: center;
    gap: 8px;

    .version-name {
      margin: 0;
      font-size: 18px;
      font-weight: 600;
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 12px;
  }
}

.editor-content {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.image-pane,
.text-pane {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fff;
  margin: 12px;
  border-radius: 8px;
  overflow: hidden;

  .pane-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 16px;
    background: #f5f7fa;
    border-bottom: 1px solid #ebeef5;
    font-weight: 600;
  }
}

.image-container {
  flex: 1;
  overflow: auto;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: #fafafa;
  will-change: transform;

  img {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
    transition: transform 0.2s;
    will-change: transform;
    content-visibility: auto;
  }

  .image-loading {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: #909399;

    .loading-icon {
      animation: rotate 1s linear infinite;
      color: #409eff;
    }

    p {
      margin-top: 12px;
    }
  }
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.editor-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  border-bottom: 1px solid #ebeef5;
}

.text-editor {
  flex: 1;
  width: 100%;
  padding: 16px;
  border: none;
  outline: none;
  resize: none;
  font-family: 'SimSun', 'STSong', serif;
  font-size: 16px;
  line-height: 2;
  color: #303133;
}

.editor-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  background: #f5f7fa;
  border-top: 1px solid #ebeef5;
  font-size: 12px;
  color: #909399;

  .text-stats {
    display: flex;
    gap: 16px;
  }

  .confidence-info {
    color: #67c23a;
  }
}

.annotations-pane {
  width: 300px;
  background: #fff;
  margin: 12px 12px 12px 0;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;

  .pane-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 16px;
    background: #f5f7fa;
    border-bottom: 1px solid #ebeef5;
    font-weight: 600;
  }

  .annotations-list {
    flex: 1;
    overflow-y: auto;
    padding: 12px;
  }

  .annotation-item {
    padding: 12px;
    border: 1px solid #ebeef5;
    border-radius: 4px;
    margin-bottom: 12px;

    .annotation-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
    }

    .annotation-text {
      font-size: 14px;
      color: #303133;
      margin-bottom: 4px;
    }

    .annotation-comment {
      font-size: 12px;
      color: #606266;
      line-height: 1.5;
    }
  }
}

.variant-result {
  margin-top: 16px;

  .variant-item {
    display: flex;
    align-items: center;
    margin-bottom: 12px;

    .label {
      width: 80px;
      color: #606266;
    }

    .char {
      font-size: 24px;
      font-family: 'SimSun', serif;
      margin-right: 8px;

      &.standard {
        color: #67c23a;
      }

      &.variant {
        color: #e6a23c;
        cursor: pointer;
        padding: 4px 8px;
        border: 1px solid #e6a23c;
        border-radius: 4px;
        margin-right: 4px;
      }
    }

    .no-variant {
      color: #909399;
    }
  }
}

.suggestions-list {
  max-height: 400px;
  overflow-y: auto;

  .suggestion-item {
    padding: 12px;
    border: 1px solid #ebeef5;
    border-radius: 4px;
    margin-bottom: 12px;

    .suggestion-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
      font-size: 12px;
      color: #909399;
    }

    .suggestion-content {
      display: flex;
      align-items: center;
      gap: 12px;

      .original {
        color: #f56c6c;
      }

      .arrow {
        color: #909399;
      }

      .suggest-tag {
        cursor: pointer;
        margin-right: 4px;
      }
    }
  }
}
</style>
