<template>
  <div class="graph-page">
    <div class="page-container">
      <h1 class="page-title">知识图谱</h1>

      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="entity-panel">
            <template #header>
              <div class="panel-header">
                <span>实体列表</span>
                <el-button type="primary" size="small" @click="showAddEntityDialog = true">
                  <el-icon><Plus /></el-icon>
                </el-button>
              </div>
            </template>
            <div class="entity-search">
              <el-input
                v-model="searchKeyword"
                placeholder="搜索实体..."
                clearable
                @input="searchEntities"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-select v-model="filterType" placeholder="类型" style="width: 100%; margin-top: 8px;" clearable @change="searchEntities">
                <el-option v-for="t in entityTypes" :key="t.type" :label="`${t.type} (${t.count})`" :value="t.type" />
              </el-select>
            </div>
            <div class="entity-list">
              <div
                v-for="entity in entities"
                :key="entity.id"
                class="entity-item"
                :class="{ active: selectedEntity?.id === entity.id }"
                @click="selectEntity(entity)"
              >
                <el-tag size="small" :type="getEntityTypeColor(entity.entity_type)">
                  {{ entity.entity_type }}
                </el-tag>
                <span class="entity-name">{{ entity.name }}</span>
              </div>
            </div>
            <el-empty v-if="entities.length === 0 && !loading" description="暂无实体" />
          </el-card>
        </el-col>

        <el-col :span="18">
          <el-card class="graph-panel">
            <template #header>
              <div class="panel-header">
                <span>图谱可视化</span>
                <div class="graph-actions">
                  <el-button size="small" @click="resetView">
                    <el-icon><Refresh /></el-icon>
                    重置视图
                  </el-button>
                  <el-button size="small" type="primary" @click="showBuildDialog = true">
                    <el-icon><Connection /></el-icon>
                    构建图谱
                  </el-button>
                </div>
              </div>
            </template>
            <div ref="graphContainer" class="graph-container"></div>
          </el-card>

          <el-card v-if="selectedEntity" class="entity-detail">
            <template #header>
              <div class="panel-header">
                <span>实体详情</span>
                <el-button size="small" type="danger" @click="deleteEntity">
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </template>
            <div class="detail-content">
              <div class="detail-item">
                <span class="label">名称：</span>
                <span class="value">{{ selectedEntity.name }}</span>
              </div>
              <div class="detail-item">
                <span class="label">类型：</span>
                <el-tag :type="getEntityTypeColor(selectedEntity.entity_type)">
                  {{ selectedEntity.entity_type }}
                </el-tag>
              </div>
              <div class="detail-item" v-if="selectedEntity.description">
                <span class="label">描述：</span>
                <span class="value">{{ selectedEntity.description }}</span>
              </div>
              <div class="detail-item" v-if="selectedEntity.properties">
                <span class="label">属性：</span>
                <pre>{{ JSON.stringify(selectedEntity.properties, null, 2) }}</pre>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <el-dialog v-model="showAddEntityDialog" title="添加实体" width="500px">
      <el-form :model="entityForm" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="entityForm.name" placeholder="实体名称" />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-select v-model="entityForm.entity_type" style="width: 100%;">
            <el-option label="人物" value="person" />
            <el-option label="地点" value="place" />
            <el-option label="书籍" value="book" />
            <el-option label="朝代" value="dynasty" />
            <el-option label="事件" value="event" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="entityForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddEntityDialog = false">取消</el-button>
        <el-button type="primary" :loading="addingEntity" @click="addEntity">添加</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showBuildDialog" title="构建知识图谱" width="500px">
      <el-form label-width="80px">
        <el-form-item label="选择版本" required>
          <el-select v-model="buildVersionId" placeholder="请选择版本" style="width: 100%;">
            <el-option v-for="v in allVersions" :key="v.id" :label="v.version_name" :value="v.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBuildDialog = false">取消</el-button>
        <el-button type="primary" :loading="building" @click="buildGraph">开始构建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'
import { searchEntitiesApi, createEntityApi, deleteEntityApi, getEntityTypesApi, buildKnowledgeGraphApi, getEntityGraphApi } from '@/api/graph'
import { getBooksApi, getBookVersionsApi } from '@/api/books'

const graphContainer = ref(null)
let chart = null

const entities = ref([])
const entityTypes = ref([])
const selectedEntity = ref(null)
const searchKeyword = ref('')
const filterType = ref('')
const loading = ref(false)
const addingEntity = ref(false)
const building = ref(false)
const showAddEntityDialog = ref(false)
const showBuildDialog = ref(false)
const allVersions = ref([])
const buildVersionId = ref('')

const entityForm = reactive({
  name: '',
  entity_type: '',
  description: ''
})

const getEntityTypeColor = (type) => {
  const colors = {
    person: 'primary',
    place: 'success',
    book: 'warning',
    dynasty: 'danger',
    event: 'info',
    other: 'info'
  }
  return colors[type] || 'info'
}

const loadEntityTypes = async () => {
  try {
    entityTypes.value = await getEntityTypesApi()
  } catch (error) {
    console.error('加载实体类型失败:', error)
  }
}

const searchEntities = async () => {
  loading.value = true
  try {
    entities.value = await searchEntitiesApi({
      keyword: searchKeyword.value || undefined,
      entity_type: filterType.value || undefined
    })
  } catch (error) {
    ElMessage.error('搜索实体失败')
  } finally {
    loading.value = false
  }
}

const selectEntity = async (entity) => {
  selectedEntity.value = entity
  try {
    const graphData = await getEntityGraphApi(entity.id, 2)
    renderGraph(graphData)
  } catch (error) {
    console.error('加载实体图谱失败:', error)
  }
}

const addEntity = async () => {
  if (!entityForm.name || !entityForm.entity_type) {
    ElMessage.warning('请填写完整信息')
    return
  }
  try {
    addingEntity.value = true
    await createEntityApi(entityForm)
    ElMessage.success('添加成功')
    showAddEntityDialog.value = false
    entityForm.name = ''
    entityForm.entity_type = ''
    entityForm.description = ''
    searchEntities()
    loadEntityTypes()
  } catch (error) {
    ElMessage.error('添加失败')
  } finally {
    addingEntity.value = false
  }
}

const deleteEntity = async () => {
  try {
    await ElMessageBox.confirm('确定要删除这个实体吗？', '提示', { type: 'warning' })
    await deleteEntityApi(selectedEntity.value.id)
    ElMessage.success('删除成功')
    selectedEntity.value = null
    searchEntities()
    loadEntityTypes()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const loadAllVersions = async () => {
  try {
    const books = await getBooksApi({ limit: 100 })
    const versionPromises = books.map(book => getBookVersionsApi(book.id))
    const versionsArrays = await Promise.all(versionPromises)
    allVersions.value = versionsArrays.flat()
  } catch (error) {
    console.error('加载版本列表失败:', error)
  }
}

const buildGraph = async () => {
  if (!buildVersionId) {
    ElMessage.warning('请选择版本')
    return
  }
  try {
    building.value = true
    const result = await buildKnowledgeGraphApi(buildVersionId)
    ElMessage.success(`成功提取 ${result.entities_extracted} 个实体`)
    showBuildDialog.value = false
    searchEntities()
    loadEntityTypes()
  } catch (error) {
    ElMessage.error('构建失败')
  } finally {
    building.value = false
  }
}

const renderGraph = (graphData) => {
  if (!graphContainer.value) return

  if (!chart) {
    chart = echarts.init(graphContainer.value)
  }

  const nodes = graphData.nodes.map(node => ({
    id: node.id,
    name: node.properties.name || node.id,
    category: node.labels[0] || 'default',
    symbolSize: 50
  }))

  const links = graphData.edges.map(edge => ({
    source: edge.source,
    target: edge.target,
    label: {
      show: true,
      formatter: edge.type
    }
  }))

  const categories = [
    { name: 'Entity' },
    { name: 'person' },
    { name: 'place' },
    { name: 'book' },
    { name: 'dynasty' }
  ]

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          return `<strong>${params.data.name}</strong><br/>类型: ${params.data.category}`
        }
        return params.data.label?.formatter || ''
      }
    },
    legend: [{
      data: categories.map(c => c.name)
    }],
    animationDurationUpdate: 1500,
    animationEasingUpdate: 'quinticInOut',
    series: [{
      type: 'graph',
      layout: 'force',
      data: nodes,
      links: links,
      categories: categories,
      roam: true,
      label: {
        show: true,
        position: 'right',
        formatter: '{b}'
      },
      lineStyle: {
        color: 'source',
        curveness: 0.3
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: {
          width: 5
        }
      },
      force: {
        repulsion: 400,
        edgeLength: 150
      }
    }]
  }

  chart.setOption(option)
}

const resetView = () => {
  if (chart) {
    chart.dispatchAction({ type: 'restore' })
  }
}

onMounted(async () => {
  await nextTick()
  searchEntities()
  loadEntityTypes()
  loadAllVersions()

  window.addEventListener('resize', () => {
    if (chart) {
      chart.resize()
    }
  })
})
</script>

<style lang="scss" scoped>
.entity-panel,
.graph-panel,
.entity-detail {
  margin-bottom: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.entity-search {
  margin-bottom: 12px;
}

.entity-list {
  max-height: 500px;
  overflow-y: auto;

  .entity-item {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 12px;
    border-radius: 4px;
    cursor: pointer;
    transition: background 0.2s;
    margin-bottom: 4px;

    &:hover {
      background: #f5f7fa;
    }

    &.active {
      background: #ecf5ff;
    }

    .entity-name {
      flex: 1;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }
}

.graph-container {
  height: 500px;
}

.graph-actions {
  display: flex;
  gap: 8px;
}

.detail-content {
  .detail-item {
    display: flex;
    margin-bottom: 12px;

    .label {
      width: 80px;
      color: #606266;
      flex-shrink: 0;
    }

    .value {
      flex: 1;
      color: #303133;
    }

    pre {
      margin: 0;
      background: #f5f7fa;
      padding: 12px;
      border-radius: 4px;
      font-size: 12px;
      max-height: 200px;
      overflow: auto;
    }
  }
}
</style>
