<template>
  <el-card class="book-card" shadow="hover" @click="$emit('click', book)">
    <div class="card-content">
      <div class="book-icon">
        <el-icon :size="40" color="#409eff"><Document /></el-icon>
      </div>
      <div class="book-info">
        <h3 class="book-title">{{ book.title }}</h3>
        <p class="book-author" v-if="book.author">作者：{{ book.author }}</p>
        <p class="book-dynasty" v-if="book.dynasty">朝代：{{ book.dynasty }}</p>
        <p class="book-category" v-if="book.category">分类：{{ book.category }}</p>
        <div class="book-stats" v-if="book.versions">
          <span class="stat-item">
            <el-icon><Files /></el-icon>
            {{ book.versions.length }} 个版本
          </span>
        </div>
      </div>
    </div>
    <div class="card-footer">
      <span class="create-time">{{ formatDate(book.created_at) }}</span>
      <el-tag :type="book.is_public ? 'success' : 'info'" size="small">
        {{ book.is_public ? '公开' : '私有' }}
      </el-tag>
    </div>
  </el-card>
</template>

<script setup>
defineProps({
  book: {
    type: Object,
    required: true
  }
})

defineEmits(['click'])

const formatDate = (date) => {
  if (!date) return ''
  return new Date(date).toLocaleDateString('zh-CN')
}
</script>

<style lang="scss" scoped>
.book-card {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;

  &:hover {
    transform: translateY(-4px);
  }
}

.card-content {
  display: flex;
  gap: 16px;
  padding: 8px 0;
}

.book-icon {
  width: 60px;
  height: 60px;
  background: #ecf5ff;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.book-info {
  flex: 1;
  min-width: 0;
}

.book-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.book-author,
.book-dynasty,
.book-category {
  font-size: 13px;
  color: #606266;
  margin: 2px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.book-stats {
  margin-top: 8px;

  .stat-item {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 12px;
    color: #909399;
  }
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;

  .create-time {
    font-size: 12px;
    color: #c0c4cc;
  }
}
</style>
