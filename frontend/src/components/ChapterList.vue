<template>
  <div class="chapter-list">
    <h3>章节列表</h3>
    <div v-if="chapters.length === 0" class="empty">
      暂无章节
    </div>
    <ul v-else>
      <li 
        v-for="chapter in chapters" 
        :key="chapter.number"
        :class="{ selected: selectedChapter?.number === chapter.number, finalized: chapter.status === 'finalized' }"
        @click="$emit('select', chapter)"
      >
        <span class="chapter-num">第{{ chapter.number }}章</span>
        <span class="chapter-title">{{ chapter.title }}</span>
        <div class="chapter-meta">
          <span class="word-count">{{ chapter.word_count || 0 }}字</span>
          <span v-if="chapter.score" class="score" :class="getScoreClass(chapter.score)">
            {{ chapter.score.toFixed(1) }}
          </span>
        </div>
      </li>
    </ul>
  </div>
</template>

<script>
export default {
  name: 'ChapterList',
  props: {
    chapters: Array,
    selectedChapter: Object
  },
  emits: ['select'],
  setup() {
    const getScoreClass = (score) => {
      if (score >= 8) return 'good'
      if (score >= 6) return 'medium'
      return 'poor'
    }
    
    return { getScoreClass }
  }
}
</script>

<style scoped>
.chapter-list { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 12px rgba(0,0,0,0.1); }
.chapter-list h3 { margin-bottom: 1rem; }
.empty { color: #999; text-align: center; padding: 2rem; }
ul { list-style: none; }
li { padding: 0.75rem; border-radius: 8px; cursor: pointer; transition: background 0.2s; margin-bottom: 0.5rem; }
li:hover { background: #f7fafc; }
li.selected { background: #edf2f7; border-left: 3px solid #667eea; }
li.finalized { border-left: 3px solid #48bb78; }
.chapter-num { font-size: 0.8rem; color: #667eea; margin-right: 0.5rem; }
.chapter-title { font-weight: 500; }
.chapter-meta { display: flex; justify-content: space-between; margin-top: 0.25rem; font-size: 0.8rem; color: #666; }
.score { padding: 0.1rem 0.4rem; border-radius: 4px; font-weight: bold; }
.score.good { background: #d1fae5; color: #065f46; }
.score.medium { background: #fef3c7; color: #92400e; }
.score.poor { background: #fee2e2; color: #991b1b; }
</style>
