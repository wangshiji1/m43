<template>
  <div class="diff-viewer">
    <div class="diff-toolbar">
      <el-radio-group v-model="viewMode" size="small">
        <el-radio-button value="inline">内嵌视图</el-radio-button>
        <el-radio-button value="side-by-side">并排视图</el-radio-button>
      </el-radio-group>
      <div class="diff-stats">
        <el-tag type="success" size="small">相同: {{ stats.equal }}</el-tag>
        <el-tag type="danger" size="small">删除: {{ stats.delete }}</el-tag>
        <el-tag type="primary" size="small">插入: {{ stats.insert }}</el-tag>
        <el-tag type="warning" size="small">异体字: {{ stats.variant }}</el-tag>
      </div>
    </div>
    
    <div v-if="viewMode === 'inline'" class="inline-view">
      <div class="diff-content">
        <span
          v-for="(segment, index) in diffs"
          :key="index"
          :class="`diff-segment diff-${segment.type}`"
          :title="getSegmentTitle(segment)"
        >{{ segment.content }}</span>
      </div>
    </div>

    <div v-else class="side-by-side-view">
      <div class="version-pane">
        <div class="pane-header">版本 1</div>
        <div class="pane-content">
          <template v-for="(segment, index) in diffs" :key="'v1-' + index">
            <span
              v-if="segment.type !== 'insert'"
              :class="`diff-segment diff-${segment.type === 'delete' ? 'delete' : 'equal'}`"
            >{{ segment.type === 'delete' ? segment.content : segment.content }}</span>
          </template>
        </div>
      </div>
      <div class="version-pane">
        <div class="pane-header">版本 2</div>
        <div class="pane-content">
          <template v-for="(segment, index) in diffs" :key="'v2-' + index">
            <span
              v-if="segment.type !== 'delete'"
              :class="`diff-segment diff-${segment.type === 'insert' ? 'insert' : segment.type}`"
            >{{ segment.type === 'insert' ? segment.content : segment.content }}</span>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  diffs: {
    type: Array,
    required: true
  }
})

const viewMode = ref('inline')

const stats = computed(() => {
  const result = { equal: 0, delete: 0, insert: 0, variant: 0 }
  props.diffs.forEach(segment => {
    if (result[segment.type] !== undefined) {
      result[segment.type] += segment.content.length
    }
  })
  return result
})

const getSegmentTitle = (segment) => {
  const titles = {
    equal: '相同文本',
    delete: '删除的文本',
    insert: '插入的文本',
    variant: '异体字',
    replace: '替换的文本'
  }
  return titles[segment.type] || ''
}
</script>

<style lang="scss" scoped>
.diff-viewer {
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
}

.diff-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f5f7fa;
  border-bottom: 1px solid #dcdfe6;

  .diff-stats {
    display: flex;
    gap: 8px;
  }
}

.inline-view {
  padding: 16px;
}

.diff-content {
  font-family: 'SimSun', 'STSong', serif;
  font-size: 16px;
  line-height: 2;
}

.diff-segment {
  padding: 2px 4px;
  border-radius: 2px;
}

.side-by-side-view {
  display: flex;
  height: 400px;
}

.version-pane {
  flex: 1;
  display: flex;
  flex-direction: column;
  border-right: 1px solid #dcdfe6;

  &:last-child {
    border-right: none;
  }

  .pane-header {
    padding: 12px 16px;
    background: #ecf5ff;
    font-weight: 600;
    color: #409eff;
    border-bottom: 1px solid #dcdfe6;
  }

  .pane-content {
    flex: 1;
    padding: 16px;
    overflow-y: auto;
    font-family: 'SimSun', 'STSong', serif;
    font-size: 16px;
    line-height: 2;
  }
}
</style>
