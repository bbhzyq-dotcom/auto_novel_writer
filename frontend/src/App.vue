<template>
  <div class="app">
    <header class="header">
      <h1>自动小说写作系统</h1>
      <p class="subtitle">多智能体协作 - 写作 · 审稿 · 记忆</p>
    </header>
    
    <main class="main">
      <div v-if="view === 'home'" class="home-view">
        <div class="home-header">
          <h2>我的小说项目</h2>
          <button @click="view = 'create'" class="btn-primary">创建新项目</button>
        </div>
        
        <div v-if="projects.length === 0" class="empty-state">
          <p>还没有任何项目</p>
          <button @click="view = 'create'" class="btn-secondary">创建第一本小说</button>
        </div>
        
        <div v-else class="project-grid">
          <div 
            v-for="project in projects" 
            :key="project.id" 
            class="project-card"
            @click="openProject(project)"
          >
            <div class="card-header">
              <h3>{{ project.title }}</h3>
              <span class="status-badge" :class="project.status">{{ getStatusText(project.status) }}</span>
            </div>
            <p class="synopsis">{{ project.outline?.synopsis || '暂无简介' }}</p>
            <div class="card-stats">
              <span>{{ project.outline?.chapters?.length || 0 }} 章</span>
              <span>{{ formatNumber(project.progress?.total_words || 0) }} 字</span>
              <span v-if="project.progress">{{ (project.progress.completed_chapters / Math.max(1, project.progress.total_chapters) * 100).toFixed(0) }}%</span>
            </div>
            <div class="progress-mini">
              <div class="progress-fill" :style="{ width: (project.progress?.completed_chapters / Math.max(1, project.progress?.total_chapters || 1) * 100) + '%' }"></div>
            </div>
          </div>
        </div>
      </div>
      
      <div v-else-if="view === 'create'" class="create-view">
        <button @click="view = 'home'" class="btn-back">返回项目列表</button>
        <div class="create-panel">
          <h2>创建新项目</h2>
          <form @submit.prevent="createProject">
            <div class="form-group">
              <label>小说标题</label>
              <input v-model="newProject.title" placeholder="输入小说标题" required>
            </div>
            
            <div class="form-group">
              <label>故事简介</label>
              <textarea v-model="newProject.synopsis" placeholder="简要描述故事背景和主线..." rows="3"></textarea>
            </div>
            
            <div class="form-group">
              <label>章节大纲 (每行一章，格式: 章节名|简介)</label>
              <textarea v-model="newProject.chaptersText" placeholder="例如:&#10;第一章 觉醒|主角在实验室醒来...&#10;第二章 逃离|发现真相后决定..." rows="8"></textarea>
            </div>
            
            <div class="form-row">
              <div class="form-group">
                <label>每章目标字数</label>
                <input v-model.number="newProject.wordsPerChapter" type="number" min="1000" max="10000">
              </div>
              <div class="form-group">
                <label>总目标字数</label>
                <input v-model.number="newProject.totalWords" type="number" min="10000" max="1000000">
              </div>
            </div>
            
            <button type="submit" class="btn-primary" :disabled="creating">
              {{ creating ? '创建中...' : '创建项目' }}
            </button>
          </form>
        </div>
      </div>
      
      <div v-else-if="view === 'detail'" class="detail-view">
        <button @click="backToHome" class="btn-back">返回项目列表</button>
        
        <div class="project-header">
          <div>
            <h2>{{ currentProject.title }}</h2>
            <p class="project-meta">
              {{ currentProject.outline?.chapters?.length || 0 }} 章 | 
              目标 {{ formatNumber(currentProject.total_words_target) }} 字 |
              状态: <span :class="currentProject.status">{{ getStatusText(currentProject.status) }}</span>
            </p>
          </div>
          <div class="header-actions">
            <button @click="exportNovel" class="btn-secondary">导出小说</button>
            <button @click="deleteProject" class="btn-danger">删除项目</button>
          </div>
        </div>
        
        <ProgressPanel 
          :project="currentProject" 
          :progress="progress"
          @start="startWriting"
        />
        
        <div class="tabs">
          <button :class="{ active: activeTab === 'chapters' }" @click="activeTab = 'chapters'">章节</button>
          <button :class="{ active: activeTab === 'reviews' }" @click="activeTab = 'reviews'">审稿记录</button>
          <button :class="{ active: activeTab === 'settings' }" @click="activeTab = 'settings'">设置</button>
        </div>
        
        <div v-if="activeTab === 'chapters'" class="tab-content">
          <div class="content-grid">
            <ChapterList 
              :chapters="chapters" 
              :selectedChapter="selectedChapter"
              @select="selectChapter"
            />
            
            <ChapterView 
              v-if="selectedChapter"
              :chapter="selectedChapter"
            />
            <div v-else class="no-selection">
              <p>选择一个章节查看内容</p>
            </div>
          </div>
        </div>
        
        <div v-if="activeTab === 'reviews'" class="tab-content">
          <ReviewHistory :projectId="currentProject.id" />
        </div>
        
        <div v-if="activeTab === 'settings'" class="tab-content">
          <ProjectSettings :project="currentProject" />
        </div>
        
        <ReviewPanel 
          v-if="latestReview"
          :review="latestReview"
        />
      </div>
    </main>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import axios from 'axios'
import ProgressPanel from './components/ProgressPanel.vue'
import ChapterList from './components/ChapterList.vue'
import ChapterView from './components/ChapterView.vue'
import ReviewPanel from './components/ReviewPanel.vue'
import ReviewHistory from './components/ReviewHistory.vue'
import ProjectSettings from './components/ProjectSettings.vue'

const API_BASE = 'http://localhost:3001/api/v1'

export default {
  name: 'App',
  components: {
    ProgressPanel,
    ChapterList,
    ChapterView,
    ReviewPanel,
    ReviewHistory,
    ProjectSettings
  },
  setup() {
    const view = ref('home')
    const projects = ref([])
    const currentProject = ref(null)
    const progress = ref(null)
    const chapters = ref([])
    const selectedChapter = ref(null)
    const latestReview = ref(null)
    const creating = ref(false)
    const activeTab = ref('chapters')
    const ws = ref(null)
    
    const newProject = reactive({
      title: '',
      synopsis: '',
      chaptersText: '',
      wordsPerChapter: 4000,
      totalWords: 200000
    })
    
    const loadProjects = async () => {
      try {
        const response = await axios.get(`${API_BASE}/projects`)
        projects.value = response.data.projects || []
      } catch (error) {
        console.error('加载项目列表失败:', error)
      }
    }
    
    const openProject = async (project) => {
      currentProject.value = project
      progress.value = project.progress || null
      chapters.value = project.progress?.chapters || []
      view.value = 'detail'
      activeTab.value = 'chapters'
      connectWebSocket(project.id)
      await loadProjectDetails(project.id)
    }
    
    const loadProjectDetails = async (id) => {
      try {
        const response = await axios.get(`${API_BASE}/projects/${id}`)
        currentProject.value = response.data
        progress.value = response.data.progress
        chapters.value = response.data.progress?.chapters || []
      } catch (error) {
        console.error('加载项目详情失败:', error)
      }
    }
    
    const backToHome = () => {
      view.value = 'home'
      currentProject.value = null
      selectedChapter.value = null
      if (ws.value) {
        ws.value.close()
        ws.value = null
      }
      loadProjects()
    }
    
    const parseChapters = (text) => {
      return text.split('\n')
        .filter(line => line.trim())
        .map((line, idx) => {
          const parts = line.split('|')
          return {
            title: parts[0]?.trim() || `第${idx + 1}章`,
            summary: parts[1]?.trim() || ''
          }
        })
    }
    
    const createProject = async () => {
      creating.value = true
      try {
        const outline = {
          synopsis: newProject.synopsis,
          chapters: parseChapters(newProject.chaptersText),
          characters: [],
          world_settings: {}
        }
        
        const response = await axios.post(`${API_BASE}/projects`, {
          title: newProject.title,
          outline,
          words_per_chapter: newProject.wordsPerChapter,
          total_words_target: newProject.totalWords
        })
        
        Object.assign(newProject, {
          title: '',
          synopsis: '',
          chaptersText: '',
          wordsPerChapter: 4000,
          totalWords: 200000
        })
        
        await openProject(response.data)
      } catch (error) {
        alert('创建失败: ' + error.message)
      } finally {
        creating.value = false
      }
    }
    
    const startWriting = async () => {
      try {
        await axios.post(`${API_BASE}/projects/${currentProject.value.id}/write`, {
          action: 'start'
        })
      } catch (error) {
        alert('启动写作失败: ' + error.message)
      }
    }
    
    const selectChapter = async (chapter) => {
      try {
        const response = await axios.get(`${API_BASE}/projects/${currentProject.value.id}/chapters/${chapter.number}`)
        selectedChapter.value = response.data
      } catch (error) {
        console.error('加载章节失败:', error)
      }
    }
    
    const exportNovel = () => {
      window.open(`${API_BASE}/${currentProject.value.id}/export`, '_blank')
    }
    
    const deleteProject = async () => {
      if (!confirm('确定要删除这个项目吗？所有数据将被永久删除。')) return
      try {
        await axios.delete(`${API_BASE}/projects/${currentProject.value.id}`)
        backToHome()
      } catch (error) {
        alert('删除失败: ' + error.message)
      }
    }
    
    const connectWebSocket = (projectId) => {
      if (ws.value) {
        ws.value.close()
      }
      ws.value = new WebSocket(`ws://localhost:3001/ws?projectId=${projectId}`)
      
      ws.value.onmessage = async (event) => {
        const data = JSON.parse(event.data)
        
        switch (data.type) {
          case 'chapter:generated':
            await loadProjectDetails(projectId)
            break
          case 'review:completed':
            latestReview.value = data.data
            break
          case 'chapter:finalized':
            await loadProjectDetails(projectId)
            break
          case 'project:completed':
            alert('小说写作完成!')
            await loadProjectDetails(projectId)
            break
          case 'error':
            alert('错误: ' + data.data.message)
            break
        }
      }
    }
    
    const getStatusText = (status) => {
      const map = {
        idle: '待开始',
        writing: '写作中',
        reviewing: '审稿中',
        completed: '已完成'
      }
      return map[status] || '未知'
    }
    
    const formatNumber = (num) => {
      return num?.toLocaleString() || '0'
    }
    
    onMounted(() => {
      loadProjects()
    })
    
    onUnmounted(() => {
      if (ws.value) {
        ws.value.close()
      }
    })
    
    return {
      view,
      projects,
      currentProject,
      progress,
      chapters,
      selectedChapter,
      latestReview,
      creating,
      activeTab,
      newProject,
      createProject,
      startWriting,
      selectChapter,
      exportNovel,
      deleteProject,
      backToHome,
      openProject,
      getStatusText,
      formatNumber
    }
  }
}
</script>

<style>
.app { min-height: 100vh; background: #f8fafc; }
.header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; text-align: center; }
.header h1 { font-size: 2rem; margin-bottom: 0.5rem; }
.subtitle { opacity: 0.9; font-size: 0.9rem; }
.main { max-width: 1400px; margin: 0 auto; padding: 2rem; }

.btn-primary { background: #667eea; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 8px; font-size: 1rem; cursor: pointer; }
.btn-primary:disabled { opacity: 0.7; cursor: not-allowed; }
.btn-secondary { background: #48bb78; color: white; border: none; padding: 0.5rem 1rem; border-radius: 6px; cursor: pointer; }
.btn-danger { background: #ef4444; color: white; border: none; padding: 0.5rem 1rem; border-radius: 6px; cursor: pointer; }
.btn-back { background: none; border: none; color: #667eea; cursor: pointer; margin-bottom: 1rem; font-size: 1rem; }

.home-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem; }
.home-header h2 { margin: 0; }
.empty-state { text-align: center; padding: 4rem; background: white; border-radius: 12px; }
.empty-state p { color: #666; margin-bottom: 1rem; }

.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(350px, 1fr)); gap: 1.5rem; }
.project-card { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 8px rgba(0,0,0,0.08); cursor: pointer; transition: all 0.2s; }
.project-card:hover { transform: translateY(-2px); box-shadow: 0 4px 16px rgba(0,0,0,0.12); }
.card-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.75rem; }
.card-header h3 { margin: 0; font-size: 1.2rem; }
.status-badge { font-size: 0.75rem; padding: 0.25rem 0.5rem; border-radius: 4px; }
.status-badge.idle { background: #e2e8f0; color: #475569; }
.status-badge.writing { background: #fef3c7; color: #92400e; }
.status-badge.completed { background: #d1fae5; color: #065f46; }
.synopsis { color: #666; font-size: 0.9rem; margin: 0.5rem 0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.card-stats { display: flex; gap: 1rem; font-size: 0.85rem; color: #999; margin-top: 1rem; }
.progress-mini { height: 4px; background: #e2e8f0; border-radius: 2px; margin-top: 0.75rem; overflow: hidden; }
.progress-fill { height: 100%; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); transition: width 0.3s; }

.create-view { max-width: 800px; margin: 0 auto; }
.create-panel { background: white; border-radius: 12px; padding: 2rem; box-shadow: 0 2px 12px rgba(0,0,0,0.1); }
.create-panel h2 { margin-bottom: 1.5rem; }
.form-group { margin-bottom: 1rem; }
.form-group label { display: block; margin-bottom: 0.5rem; font-weight: 500; color: #333; }
.form-group input, .form-group textarea { width: 100%; padding: 0.75rem; border: 1px solid #ddd; border-radius: 8px; font-size: 1rem; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }

.project-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 1.5rem; background: white; padding: 1.5rem; border-radius: 12px; }
.project-header h2 { margin: 0 0 0.5rem 0; }
.project-meta { color: #666; font-size: 0.9rem; margin: 0; }
.header-actions { display: flex; gap: 0.75rem; }

.tabs { display: flex; gap: 0.5rem; margin: 1.5rem 0; background: white; padding: 0.5rem; border-radius: 8px; }
.tabs button { background: none; border: none; padding: 0.75rem 1.5rem; border-radius: 6px; cursor: pointer; color: #666; font-size: 0.95rem; }
.tabs button.active { background: #667eea; color: white; }
.tab-content { min-height: 400px; }

.content-grid { display: grid; grid-template-columns: 350px 1fr; gap: 1.5rem; }
.no-selection { background: white; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #999; }
</style>
