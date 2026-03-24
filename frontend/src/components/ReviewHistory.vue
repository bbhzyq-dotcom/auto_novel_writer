<template>
  <div class="review-history">
    <div v-if="reviews.length === 0" class="empty">
      暂无审稿记录
    </div>
    <div v-else class="review-list">
      <div 
        v-for="(group, idx) in reviews" 
        :key="idx" 
        class="review-group"
      >
        <div class="group-header">
          <span class="group-title">第{{ group.chapter_num }}章</span>
          <span class="group-time">{{ formatTime(group.timestamp) }}</span>
        </div>
        <div class="scores">
          <div class="score-item">
            <span class="label">风格</span>
            <span class="value">{{ group.scores?.style?.toFixed(1) || 'N/A' }}</span>
          </div>
          <div class="score-item">
            <span class="label">逻辑</span>
            <span class="value">{{ group.scores?.logic?.toFixed(1) || 'N/A' }}</span>
          </div>
          <div class="score-item">
            <span class="label">细节</span>
            <span class="value">{{ group.scores?.detail?.toFixed(1) || 'N/A' }}</span>
          </div>
          <div class="score-item highlight">
            <span class="label">综合</span>
            <span class="value">{{ group.scores?.overall?.toFixed(1) || 'N/A' }}</span>
          </div>
        </div>
        <div v-if="group.feedback" class="feedback">
          {{ group.feedback }}
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = 'http://localhost:3001/api/v1'

export default {
  name: 'ReviewHistory',
  props: {
    projectId: String
  },
  setup(props) {
    const reviews = ref([])
    
    const loadReviews = async () => {
      try {
        const response = await axios.get(`${API_BASE}/projects/${props.projectId}/reviews`)
        reviews.value = response.data.reviews || []
      } catch (error) {
        console.error('加载审稿记录失败:', error)
        reviews.value = []
      }
    }
    
    const formatTime = (timestamp) => {
      if (!timestamp) return ''
      return new Date(timestamp).toLocaleString('zh-CN')
    }
    
    onMounted(() => {
      loadReviews()
    })
    
    return { reviews, formatTime }
  }
}
</script>

<style scoped>
.review-history { background: white; border-radius: 12px; padding: 1.5rem; }
.empty { text-align: center; color: #999; padding: 3rem; }
.review-list { display: flex; flex-direction: column; gap: 1rem; }
.review-group { border: 1px solid #e2e8f0; border-radius: 8px; padding: 1rem; }
.group-header { display: flex; justify-content: space-between; margin-bottom: 0.75rem; }
.group-title { font-weight: 600; color: #333; }
.group-time { font-size: 0.85rem; color: #999; }
.scores { display: flex; gap: 1rem; }
.score-item { text-align: center; flex: 1; }
.score-item .label { display: block; font-size: 0.8rem; color: #666; }
.score-item .value { font-size: 1.2rem; font-weight: bold; color: #333; }
.score-item.highlight .value { color: #667eea; }
.feedback { margin-top: 0.75rem; padding-top: 0.75rem; border-top: 1px solid #e2e8f0; font-size: 0.9rem; color: #666; line-height: 1.5; }
</style>
