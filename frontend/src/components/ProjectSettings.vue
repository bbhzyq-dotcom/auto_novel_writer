<template>
  <div class="project-settings">
    <div class="settings-section">
      <h3>项目信息</h3>
      <div class="form-group">
        <label>小说标题</label>
        <input v-model="editTitle" @blur="updateTitle">
      </div>
      <div class="form-group">
        <label>故事简介</label>
        <textarea v-model="editSynopsis" @blur="updateSynopsis" rows="4"></textarea>
      </div>
    </div>
    
    <div class="settings-section">
      <h3>写作设置</h3>
      <div class="form-row">
        <div class="form-group">
          <label>每章目标字数</label>
          <input v-model.number="wordsPerChapter" type="number" min="1000" max="10000">
        </div>
        <div class="form-group">
          <label>总目标字数</label>
          <input v-model.number="totalWords" type="number" min="10000" max="1000000">
        </div>
      </div>
      <button @click="updateSettings" class="btn-primary">保存设置</button>
    </div>
    
    <div class="settings-section">
      <h3>RAG知识库状态</h3>
      <div class="rag-info">
        <div class="info-item">
          <span class="label">已索引章节</span>
          <span class="value">{{ ragStatus.indexed_chapters || 0 }}</span>
        </div>
        <div class="info-item">
          <span class="label">人物设定</span>
          <span class="value">{{ ragStatus.characters?.length || 0 }}</span>
        </div>
        <div class="info-item">
          <span class="label">世界观设定</span>
          <span class="value">{{ Object.keys(ragStatus.world_settings || {}).length }}</span>
        </div>
      </div>
      <button @click="refreshRag" class="btn-secondary">刷新状态</button>
    </div>
    
    <div class="settings-section danger-zone">
      <h3>危险操作</h3>
      <button @click="clearMemory" class="btn-danger">清除RAG记忆</button>
      <p class="warning">注意：清除后将丢失所有已定稿章节的记忆，可能导致后续写作不一致</p>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted, watch } from 'vue'
import axios from 'axios'

const API_BASE = 'http://localhost:3001/api/v1'

export default {
  name: 'ProjectSettings',
  props: {
    project: Object
  },
  setup(props) {
    const editTitle = ref('')
    const editSynopsis = ref('')
    const wordsPerChapter = ref(4000)
    const totalWords = ref(200000)
    const ragStatus = ref({})
    
    watch(() => props.project, (newVal) => {
      if (newVal) {
        editTitle.value = newVal.title || ''
        editSynopsis.value = newVal.outline?.synopsis || ''
        wordsPerChapter.value = newVal.words_per_chapter || 4000
        totalWords.value = newVal.total_words_target || 200000
      }
    }, { immediate: true })
    
    const loadRagStatus = async () => {
      if (!props.project?.id) return
      try {
        const response = await axios.get(`${API_BASE}/${props.project.id}/rag`)
        ragStatus.value = response.data || {}
      } catch (error) {
        console.error('加载RAG状态失败:', error)
      }
    }
    
    const updateTitle = async () => {
      if (!props.project?.id || editTitle.value === props.project.title) return
      try {
        await axios.put(`${API_BASE}/projects/${props.project.id}/outline`, {
          outline: { ...props.project.outline, title: editTitle.value }
        })
      } catch (error) {
        console.error('更新标题失败:', error)
      }
    }
    
    const updateSynopsis = async () => {
      if (!props.project?.id) return
      try {
        await axios.put(`${API_BASE}/projects/${props.project.id}/outline`, {
          outline: { ...props.project.outline, synopsis: editSynopsis.value }
        })
      } catch (error) {
        console.error('更新简介失败:', error)
      }
    }
    
    const updateSettings = async () => {
      if (!props.project?.id) return
      try {
        await axios.put(`${API_BASE}/projects/${props.project.id}/settings`, {
          words_per_chapter: wordsPerChapter.value,
          total_words_target: totalWords.value
        })
        alert('设置已保存')
      } catch (error) {
        console.error('保存设置失败:', error)
      }
    }
    
    const refreshRag = () => {
      loadRagStatus()
    }
    
    const clearMemory = async () => {
      if (!props.project?.id) return
      if (!confirm('确定要清除RAG记忆吗？这将删除所有已定稿章节的记忆数据。')) return
      try {
        await axios.delete(`${API_BASE}/${props.project.id}/rag`)
        await loadRagStatus()
        alert('RAG记忆已清除')
      } catch (error) {
        console.error('清除记忆失败:', error)
      }
    }
    
    onMounted(() => {
      loadRagStatus()
    })
    
    return {
      editTitle,
      editSynopsis,
      wordsPerChapter,
      totalWords,
      ragStatus,
      updateTitle,
      updateSynopsis,
      updateSettings,
      refreshRag,
      clearMemory
    }
  }
}
</script>

<style scoped>
.project-settings { background: white; border-radius: 12px; padding: 1.5rem; }
.settings-section { margin-bottom: 2rem; padding-bottom: 2rem; border-bottom: 1px solid #e2e8f0; }
.settings-section:last-child { border-bottom: none; margin-bottom: 0; }
.settings-section h3 { margin: 0 0 1rem 0; font-size: 1.1rem; }
.form-group { margin-bottom: 1rem; }
.form-group label { display: block; margin-bottom: 0.5rem; font-weight: 500; color: #333; font-size: 0.9rem; }
.form-group input, .form-group textarea { width: 100%; padding: 0.75rem; border: 1px solid #ddd; border-radius: 8px; font-size: 1rem; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.btn-primary { background: #667eea; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 8px; cursor: pointer; }
.btn-secondary { background: #48bb78; color: white; border: none; padding: 0.5rem 1rem; border-radius: 6px; cursor: pointer; }
.btn-danger { background: #ef4444; color: white; border: none; padding: 0.5rem 1rem; border-radius: 6px; cursor: pointer; }
.warning { font-size: 0.85rem; color: #999; margin-top: 0.5rem; }

.rag-info { display: flex; gap: 2rem; margin-bottom: 1rem; }
.info-item { text-align: center; }
.info-item .label { display: block; font-size: 0.85rem; color: #666; }
.info-item .value { font-size: 1.5rem; font-weight: bold; color: #333; }

.danger-zone { background: #fef2f2; margin: 0 -1.5rem -1.5rem; padding: 1.5rem; border-radius: 0 0 12px 12px; }
</style>
