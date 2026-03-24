<template>
  <div class="progress-panel">
    <div class="stats-row">
      <div class="stat-item">
        <span class="stat-label">总章节</span>
        <span class="stat-value">{{ progress?.total_chapters || 0 }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">已完成</span>
        <span class="stat-value">{{ progress?.completed_chapters || 0 }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">总字数</span>
        <span class="stat-value">{{ formatNumber(progress?.total_words || 0) }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">状态</span>
        <span class="stat-value status-badge" :class="progress?.status">{{ statusText }}</span>
      </div>
    </div>
    
    <div class="progress-bar-container">
      <div class="progress-bar" :style="{ width: progressPercent + '%' }"></div>
    </div>
    <p class="progress-text">{{ progressPercent.toFixed(1) }}% 完成</p>
    
    <button 
      v-if="progress?.status !== 'writing'" 
      @click="$emit('start')" 
      class="btn-start"
    >
      {{ progress?.completed_chapters > 0 ? '继续写作' : '开始写作' }}
    </button>
    <p v-else class="writing-indicator">写作中...</p>
  </div>
</template>

<script>
import { computed } from 'vue'

export default {
  name: 'ProgressPanel',
  props: {
    project: Object,
    progress: Object
  },
  emits: ['start'],
  setup(props) {
    const progressPercent = computed(() => {
      if (!props.progress?.total_chapters) return 0
      return (props.progress.completed_chapters / props.progress.total_chapters) * 100
    })
    
    const statusText = computed(() => {
      const map = {
        idle: '待开始',
        writing: '写作中',
        reviewing: '审稿中',
        completed: '已完成'
      }
      return map[props.progress?.status] || '未知'
    })
    
    const formatNumber = (num) => {
      return num.toLocaleString()
    }
    
    return { progressPercent, statusText, formatNumber }
  }
}
</script>

<style scoped>
.progress-panel { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 12px rgba(0,0,0,0.1); }
.stats-row { display: flex; justify-content: space-between; margin-bottom: 1rem; }
.stat-item { text-align: center; }
.stat-label { display: block; font-size: 0.85rem; color: #666; margin-bottom: 0.25rem; }
.stat-value { font-size: 1.5rem; font-weight: bold; color: #333; }
.status-badge { font-size: 0.9rem; padding: 0.25rem 0.75rem; border-radius: 12px; }
.status-badge.idle { background: #e2e8f0; color: #475569; }
.status-badge.writing { background: #fef3c7; color: #92400e; }
.status-badge.completed { background: #d1fae5; color: #065f46; }
.progress-bar-container { height: 8px; background: #e2e8f0; border-radius: 4px; overflow: hidden; }
.progress-bar { height: 100%; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); transition: width 0.3s; }
.progress-text { text-align: center; margin-top: 0.5rem; color: #666; font-size: 0.9rem; }
.btn-start { width: 100%; margin-top: 1rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 1rem; border-radius: 8px; font-size: 1.1rem; cursor: pointer; }
.btn-start:hover { opacity: 0.9; }
.writing-indicator { text-align: center; margin-top: 1rem; color: #667eea; font-weight: 500; }
</style>
