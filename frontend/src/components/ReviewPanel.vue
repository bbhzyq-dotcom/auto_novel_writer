<template>
  <div class="review-panel" v-if="review">
    <h3>最新审稿结果</h3>
    
    <div class="scores-grid">
      <div class="score-item">
        <span class="score-label">风格</span>
        <span class="score-value">{{ review.scores?.style?.toFixed(1) || 'N/A' }}</span>
      </div>
      <div class="score-item">
        <span class="score-label">逻辑</span>
        <span class="score-value">{{ review.scores?.logic?.toFixed(1) || 'N/A' }}</span>
      </div>
      <div class="score-item">
        <span class="score-label">细节</span>
        <span class="score-value">{{ review.scores?.detail?.toFixed(1) || 'N/A' }}</span>
      </div>
      <div class="score-item highlight">
        <span class="score-label">综合</span>
        <span class="score-value">{{ review.scores?.overall?.toFixed(1) || 'N/A' }}</span>
      </div>
    </div>
    
    <div v-if="review.need_rewrite" class="rewrite-notice">
      需要重写
    </div>
    
    <div v-if="review.feedback" class="feedback">
      <h4>审稿意见</h4>
      <p>{{ review.feedback }}</p>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ReviewPanel',
  props: {
    review: Object
  }
}
</script>

<style scoped>
.review-panel { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 12px rgba(0,0,0,0.1); margin-top: 1.5rem; }
.review-panel h3 { margin-bottom: 1rem; }
.scores-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
.score-item { text-align: center; padding: 1rem; background: #f7fafc; border-radius: 8px; }
.score-item.highlight { background: linear-gradient(135deg, #667eea20 0%, #764ba220 100%); border: 1px solid #667eea40; }
.score-label { display: block; font-size: 0.85rem; color: #666; margin-bottom: 0.25rem; }
.score-value { font-size: 1.5rem; font-weight: bold; color: #333; }
.rewrite-notice { margin-top: 1rem; padding: 0.75rem; background: #fef3c7; color: #92400e; border-radius: 8px; text-align: center; font-weight: 500; }
.feedback { margin-top: 1rem; }
.feedback h4 { font-size: 0.9rem; color: #666; margin-bottom: 0.5rem; }
.feedback p { color: #333; line-height: 1.6; }
</style>
