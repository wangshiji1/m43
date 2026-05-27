<template>
  <div class="comparison-page">
    <div class="page-container">
      <h1 class="page-title">版本比对</h1>

      <el-card class="filter-card">
        <el-form :inline="true" :model="comparisonForm" class="comparison-form">
          <el-form-item label="选择古籍">
            <el-select v-model="comparisonForm.bookId" placeholder="请选择古籍" style="width: 200px;" @change="loadVersions">
              <el-option v-for="book in books" :key="book.id" :label="book.title" :value="book.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="版本1">
            <el-select v-model="comparisonForm.version1Id" placeholder="请选择版本" style="width: 200px;">
              <el-option v-for="v in versions" :key="v.id" :label="v.version_name" :value="v.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="版本2">
            <el-select v-model="comparisonForm.version2Id" placeholder="请选择版本" style="width: 200px;">
              <el-option v-for="v in versions" :key="v.id" :label="v.version_name" :value="v.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="比对方式">
            <el-radio-group v-model="comparisonForm.compareType">
              <el-radio-button value="char">逐字比对</el-radio-button>
              <el-radio-button value="text">文本比对</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="comparing" @click="doComparison">
              <el-icon><Connection /></el-icon>
              开始比对
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card v-if="comparisonResult" class="result-card">
        <template #header>
          <div class="result-header">
            <span>比对结果</span>
            <div class="result-stats">
              <el-tag type="success">相似度：{{ (comparisonResult.overall_similarity * 100).toFixed(2) }}%</el-tag>
              <el-tag type="info">差异数：{{ comparisonResult.total_differences }}</el-tag>
              <el-tag type="warning">耗时：{{ comparisonResult.processing_time.toFixed(2) }}s</el-tag>
            </div>
          </div>
        </template>

        <el-tabs v-model="activeTab">
          <el-tab-pane label="总体比对" name="overview">
            <div class="comparison-overview">
              <div class="version-compare">
                <div class="version-info-box">
                  <h3>{{ comparisonResult.version1_name }}</h3>
                </div>
                <el-icon class="vs-icon"><Switch /></el-icon>
                <div class="version-info-box">
                  <h3>{{ comparisonResult.version2_name }}</h3>
                </div>
              </div>
              <div class="pages-compare">
                <div
                  v-for="pageDiff in comparisonResult.page_diffs"
                  :key="pageDiff.page_number"
                  class="page-compare-item"
                >
                  <div class="page-header">
                    <span class="page-num">第 {{ pageDiff.page_number }} 页</span>
                    <el-tag size="small" :type="getSimilarityType(pageDiff.similarity)">
                      相似度：{{ (pageDiff.similarity * 100).toFixed(1) }}%
                    </el-tag>
                    <el-button size="small" @click="viewPageDiff(pageDiff)">查看详情</el-button>
                  </div>
                  <div class="page-diff-preview">
                    <span
                      v-for="(segment, idx) in pageDiff.diffs.slice(0, 20)"
                      :key="idx"
                      :class="`diff-segment diff-${segment.type}`"
                    >{{ segment.content.slice(0, 5) }}{{ segment.content.length > 5 ? '...' : '' }}</span>
                  </div>
                </div>
              </div>
            </div>
          </el-tab-pane>

          <el-tab-pane label="单页详比" name="detail" v-if="selectedPageDiff">
            <div class="page-detail">
              <h3>第 {{ selectedPageDiff.page_number }} 页 详细比对</h3>
              <DiffViewer :diffs="selectedPageDiff.diffs" />
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-card>

      <el-empty v-else-if="!comparing" description="请选择版本并开始比对" />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getBooksApi } from '@/api/books'
import { getBookVersionsApi } from '@/api/books'
import { compareVersionsApi } from '@/api/comparison'
import DiffViewer from '@/components/DiffViewer.vue'

const books = ref([])
const versions = ref([])
const comparing = ref(false)
const comparisonResult = ref(null)
const selectedPageDiff = ref(null)
const activeTab = ref('overview')

const comparisonForm = reactive({
  bookId: '',
  version1Id: '',
  version2Id: '',
  compareType: 'char'
})

const loadBooks = async () => {
  try {
    books.value = await getBooksApi({ limit: 100 })
  } catch (error) {
    ElMessage.error('加载古籍列表失败')
  }
}

const loadVersions = async () => {
  if (!comparisonForm.bookId) return
  try {
    versions.value = await getBookVersionsApi(comparisonForm.bookId)
  } catch (error) {
    ElMessage.error('加载版本列表失败')
  }
}

const doComparison = async () => {
  if (!comparisonForm.version1Id || !comparisonForm.version2Id) {
    ElMessage.warning('请选择两个版本')
    return
  }
  if (comparisonForm.version1Id === comparisonForm.version2Id) {
    ElMessage.warning('请选择不同的版本')
    return
  }
  try {
    comparing.value = true
    comparisonResult.value = await compareVersionsApi({
      version1_id: comparisonForm.version1Id,
      version2_id: comparisonForm.version2Id,
      compare_type: comparisonForm.compareType
    })
    if (comparisonResult.value.success) {
      ElMessage.success('比对完成')
    } else {
      ElMessage.error('比对失败')
    }
  } catch (error) {
    ElMessage.error('比对失败')
  } finally {
    comparing.value = false
  }
}

const viewPageDiff = (pageDiff) => {
  selectedPageDiff.value = pageDiff
  activeTab.value = 'detail'
}

const getSimilarityType = (similarity) => {
  if (similarity >= 0.95) return 'success'
  if (similarity >= 0.8) return 'warning'
  return 'danger'
}

onMounted(() => {
  loadBooks()
})
</script>

<style lang="scss" scoped>
.filter-card {
  margin-bottom: 20px;
}

.comparison-form {
  margin: 0;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .result-stats {
    display: flex;
    gap: 8px;
  }
}

.comparison-overview {
  .version-compare {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 24px;
    margin-bottom: 24px;
    padding: 16px;
    background: #f5f7fa;
    border-radius: 8px;

    .version-info-box {
      padding: 16px 32px;
      background: #fff;
      border-radius: 8px;
      border: 2px solid #ebeef5;

      h3 {
        margin: 0;
        font-size: 18px;
      }
    }

    .vs-icon {
      font-size: 32px;
      color: #409eff;
    }
  }

  .pages-compare {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .page-compare-item {
    padding: 16px;
    border: 1px solid #ebeef5;
    border-radius: 8px;

    .page-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 12px;

      .page-num {
        font-weight: 600;
        font-size: 16px;
      }
    }

    .page-diff-preview {
      font-family: 'SimSun', serif;
      font-size: 14px;
      line-height: 1.8;

      .diff-segment {
        padding: 2px 4px;
        border-radius: 2px;
        margin-right: 2px;
      }
    }
  }
}

.page-detail {
  h3 {
    margin-bottom: 16px;
    color: #303133;
  }
}
</style>
