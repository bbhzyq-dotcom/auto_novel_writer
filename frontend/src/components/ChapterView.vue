<template>
  <div class="chapter-view">
    <div class="chapter-header">
      <h3>第{{ chapter.number }}章 {{ chapter.title }}</h3>
      <div class="chapter-info">
        <span>{{ chapter.word_count }}字</span>
        <span v-if="chapter.score">评分: {{ chapter.score.toFixed(1) }}</span>
        <span class="status" :class="chapter.status">{{ statusText }}</span>
      </div>
    </div>
    
    <div class="chapter-content">
      <p v-if="!chapter.content" class="empty">章节内容加载中...</p>
      <div v-else class="content-text">
        {{ chapter.content }}
      </div>
    </div>
    
    <div v-if="chapter.versions?.length > 1" class="version-selector">
      <label>版本:</label>
      <select v-model="selectedVersion">
        <option v-for="v in chapter.versions" :key="v.version" :value="v.version">
          v{{ v.version }} {{ v.finalized ? '(定稿)' : '' }} - 评分{{ v.score?.toFixed(1) || 'N/A' }}
        </option>
      </select>
    </div>
  </div>
</template>

<script>
import { computed, ref, watch } from 'vue'

export default {
  name: 'ChapterView',
  props: {
    chapter: Object
  },
  setup(props) {
    const selectedVersion = ref(props.chapter?.version || 1)
    
    const statusText = computed(() => {
      const map = {
        draft: '草稿',
        reviewing: '审稿中',
        finalized: '已定稿'
      }
      return map[props.chapter?.status] || '未知'
    })
    
    watch(() => props.chapter, (newVal) => {
      if (newVal) {
        selectedVersion.value = newVal.version
      }
    })
    
    return { statusText, selectedVersion }
  }
}
</script>

<style scoped>
.chapter-view { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 12px rgba(0,0,0,0.1); min-height: 500px; display: flex; flex-direction: column; }
.chapter-header { border-bottom: 1px solid #e2e8f0; padding-bottom: 1rem; margin-bottom: 1rem; }
.chapter-header h3 { margin: 0; }
.chapter-info { display: flex; gap: 1rem; margin-top: 0.5rem; font-size: 0.85rem; color: #666; }
.status { padding: 0.1rem 0.5rem; border-radius: 4px; }
.status.draft { background: #e2e8f0; color: #475569; }
.status.reviewing { background: #fef3c7; color: #92400e; }
.status.finalized { background: #d1fae5; color: #065f46; }
.content-text { flex: 1; line-height: 1.8; white-space: pre-wrap; }
.empty { color: #999; text-align: center; padding: 3rem; }
.version-selector { margin-top: 1rem; padding-top: 1rem; border-top: 1px solid #e2e8f0; display: flex; align-items: center; gap: 0.5rem; }
.version-selector select { padding: 0.5rem; border: 1px solid #ddd; border-radius: 6px; }
</style>
