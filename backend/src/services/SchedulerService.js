import { EventEmitter } from 'events';
import axios from 'axios';
import fs from 'fs/promises';
import path from 'path';
import { v4 as uuidv4 } from 'uuid';

const CONFIG_PATH = path.join(process.cwd(), '..', 'config.yaml');

function loadConfig() {
  try {
    const fs = require('fs');
    const yaml = require('yaml');
    const configFile = fs.readFileSync(CONFIG_PATH, 'utf8');
    return yaml.parse(configFile);
  } catch {
    return {
      python_agent: { host: 'localhost', port: 8000 },
      writing: {
        batch_size: 3,
        max_rewrite_count: 3,
        pass_score_threshold: 8.0
      }
    };
  }
}

const config = loadConfig();
const PYTHON_AGENT_URL = `http://${config.python_agent.host}:${config.python_agent.port}`;
const BATCH_SIZE = config.writing?.batch_size || 3;
const MAX_REWRITE_COUNT = config.writing?.max_rewrite_count || 3;
const PASS_SCORE = config.writing?.pass_score_threshold || 8.0;

export class SchedulerService extends EventEmitter {
  constructor() {
    super();
    this.projects = new Map();
    this.storageDir = path.join(process.cwd(), '..', 'storage', 'projects');
  }

  getAgentUrl() {
    return PYTHON_AGENT_URL;
  }

  async createProject(data) {
    const project = {
      id: uuidv4(),
      title: data.title || '未命名小说',
      outline: data.outline || { synopsis: '', chapters: [], characters: [], world_settings: {} },
      total_words_target: data.total_words_target || 200000,
      words_per_chapter: data.words_per_chapter || 4000,
      status: 'idle',
      chapters: [],
      rewrite_counts: {},
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    this.projects.set(project.id, project);
    await this.saveProject(project);

    return project;
  }

  async getProject(projectId) {
    if (this.projects.has(projectId)) {
      return this.projects.get(projectId);
    }

    const filePath = path.join(this.storageDir, `${projectId}.json`);
    try {
      const data = await fs.readFile(filePath, 'utf8');
      const project = JSON.parse(data);
      this.projects.set(projectId, project);
      return project;
    } catch {
      return null;
    }
  }

  async saveProject(project) {
    await fs.mkdir(this.storageDir, { recursive: true });
    const filePath = path.join(this.storageDir, `${project.id}.json`);
    await fs.writeFile(filePath, JSON.stringify(project, null, 2));
  }

  async startWriting(projectId) {
    const project = await this.getProject(projectId);
    if (!project) throw new Error('Project not found');

    project.status = 'writing';
    project.updated_at = new Date().toISOString();
    await this.saveProject(project);

    this.emit('event', {
      type: 'writing:start',
      projectId,
      data: { status: 'writing' }
    });

    await this.processNextBatch(projectId);

    return project;
  }

  async processNextBatch(projectId) {
    const project = await this.getProject(projectId);
    if (!project) return;

    const outline = project.outline;
    const existingChapterNums = new Set(project.chapters.map(ch => ch.number));

    const nextChapters = [];
    for (let i = 1; i <= outline.chapters.length; i++) {
      if (!existingChapterNums.has(i) && nextChapters.length < BATCH_SIZE) {
        nextChapters.push({
          number: i,
          title: outline.chapters[i - 1]?.title || `第${i}章`,
          summary: outline.chapters[i - 1]?.summary || ''
        });
      }
    }

    if (nextChapters.length === 0) {
      project.status = 'completed';
      await this.saveProject(project);
      this.emit('event', {
        type: 'project:completed',
        projectId,
        data: { total_words: this.calculateTotalWords(project) }
      });
      return;
    }

    this.emit('event', {
      type: 'writing:start',
      projectId,
      data: { batch: nextChapters.map(ch => ch.number) }
    });

    const context = await this.getContext(projectId, nextChapters[0].number);

    try {
      const writeResponse = await axios.post(`${PYTHON_AGENT_URL}/agent/write`, {
        request_id: uuidv4(),
        project_id: projectId,
        chapters: nextChapters,
        context: context.map(c => ({
          chapter: c.chapter_num,
          content: c.content,
          similarity: c.similarity
        })),
        word_target: project.words_per_chapter
      });

      if (!writeResponse.data.success) {
        throw new Error(writeResponse.data.error || 'Write failed');
      }

      const chapters = writeResponse.data.data.chapters;

      for (const ch of chapters) {
        this.emit('event', {
          type: 'chapter:generated',
          projectId,
          data: { chapter: ch.number, word_count: ch.word_count }
        });
      }

      this.emit('event', {
        type: 'review:start',
        projectId,
        data: { chapters: chapters.map(ch => ch.number) }
      });

      const reviewResponse = await axios.post(`${PYTHON_AGENT_URL}/agent/review`, {
        request_id: uuidv4(),
        chapters: chapters.map(ch => ({
          number: ch.number,
          content: ch.content
        })),
        context: context.map(c => ({
          chapter: c.chapter_num,
          content: c.content,
          similarity: c.similarity
        }))
      });

      const reviewResult = reviewResponse.data.data;

      for (const review of reviewResult.reviews) {
        this.emit('event', {
          type: 'review:completed',
          projectId,
          data: {
            chapter: review.chapter_num,
            scores: {
              style: review.style_score,
              logic: review.logic_score,
              detail: review.detail_score,
              overall: review.overall
            }
          }
        });
      }

      const needsRewrite = reviewResult.need_rewrite ||
        reviewResult.overall_score < PASS_SCORE ||
        reviewResult.logic_issues?.some(issue => issue.severity === 'high');

      if (needsRewrite) {
        await this.handleRewrite(projectId, chapters, reviewResult, nextChapters);
      } else {
        await this.finalizeChapters(projectId, chapters, reviewResult);
      }

    } catch (error) {
      this.emit('event', {
        type: 'error',
        projectId,
        data: { message: error.message }
      });
      project.status = 'idle';
      await this.saveProject(project);
    }
  }

  async handleRewrite(projectId, chapters, reviewResult, targetChapters) {
    const project = await this.getProject(projectId);
    
    for (const target of targetChapters) {
      if (!project.rewrite_counts[target.number]) {
        project.rewrite_counts[target.number] = 0;
      }
      project.rewrite_counts[target.number]++;
    }

    if (Object.values(project.rewrite_counts).some(count => count >= MAX_REWRITE_COUNT)) {
      this.emit('event', {
        type: 'error',
        projectId,
        data: { message: '某些章节重写次数过多，需要人工介入' }
      });
      project.status = 'idle';
      await this.saveProject(project);
      return;
    }

    const chapterToRewrite = chapters.find(ch =>
      reviewResult.reviews.find(r => r.chapter_num === ch.number && r.overall < PASS_SCORE)
    ) || chapters[0];

    try {
      const rewriteResponse = await axios.post(`${PYTHON_AGENT_URL}/agent/rewrite`, {
        request_id: uuidv4(),
        chapter: {
          number: chapterToRewrite.number,
          content: chapterToRewrite.content
        },
        feedback: reviewResult.feedback,
        word_target: project.words_per_chapter
      });

      if (rewriteResponse.data.success) {
        const newChapter = rewriteResponse.data.data.chapter;
        
        const idx = chapters.findIndex(ch => ch.number === newChapter.number);
        if (idx !== -1) {
          chapters[idx] = newChapter;
        }

        this.emit('event', {
          type: 'chapter:rewritten',
          projectId,
          data: { chapter: newChapter.number, version: newChapter.version }
        });

        await this.processNextBatch(projectId);
      }
    } catch (error) {
      this.emit('event', {
        type: 'error',
        projectId,
        data: { message: `重写失败: ${error.message}` }
      });
    }
  }

  async finalizeChapters(projectId, chapters, reviewResult) {
    const project = await this.getProject(projectId);

    const reviewMap = new Map(
      reviewResult.reviews.map(r => [r.chapter_num, r])
    );

    for (const ch of chapters) {
      const review = reviewMap.get(ch.number);
      const finalizedChapter = {
        ...ch,
        status: 'finalized',
        finalized_at: new Date().toISOString(),
        score: review?.overall || 0,
        scores: review || null
      };

      const existingIdx = project.chapters.findIndex(c => c.number === ch.number);
      if (existingIdx !== -1) {
        project.chapters[existingIdx] = finalizedChapter;
      } else {
        project.chapters.push(finalizedChapter);
      }

      this.emit('event', {
        type: 'chapter:finalized',
        projectId,
        data: { chapter: ch.number, score: finalizedChapter.score }
      });
    }

    project.chapters.sort((a, b) => a.number - b.number);
    project.updated_at = new Date().toISOString();
    await this.saveProject(project);

    try {
      await axios.post(`${PYTHON_AGENT_URL}/agent/memory/add`, {
        request_id: uuidv4(),
        project_id: projectId,
        chapters: chapters.map(ch => ({
          number: ch.number,
          content: ch.content,
          summary: ''
        }))
      });
    } catch (error) {
      console.error('Failed to add to memory:', error.message);
    }

    await this.processNextBatch(projectId);
  }

  async getContext(projectId, currentChapter, window = 1) {
    try {
      const response = await axios.post(`${PYTHON_AGENT_URL}/agent/memory/search`, {
        request_id: uuidv4(),
        project_id: projectId,
        query: '相关章节内容',
        top_k: 5
      });
      return response.data.data?.results || [];
    } catch {
      return [];
    }
  }

  calculateTotalWords(project) {
    return project.chapters.reduce((sum, ch) => sum + (ch.word_count || 0), 0);
  }

  async getProgress(projectId) {
    const project = await this.getProject(projectId);
    if (!project) return null;

    const outline = project.outline;
    const totalChapters = outline.chapters?.length || 0;
    const completedChapters = project.chapters.filter(ch => ch.status === 'finalized').length;

    return {
      total_chapters: totalChapters,
      completed_chapters: completedChapters,
      total_words: this.calculateTotalWords(project),
      status: project.status
    };
  }
}
