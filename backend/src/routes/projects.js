import express from 'express';
import fs from 'fs/promises';
import path from 'path';

const router = express.Router();

const getStorageDir = () => path.join(process.cwd(), '..', 'storage', 'projects');

const listProjects = async () => {
  const dir = getStorageDir();
  try {
    const files = await fs.readdir(dir);
    const projects = [];
    
    for (const file of files) {
      if (file.endsWith('.json')) {
        try {
          const content = await fs.readFile(path.join(dir, file), 'utf8');
          const project = JSON.parse(content);
          projects.push(project);
        } catch (e) {
          console.error(`Failed to read ${file}:`, e);
        }
      }
    }
    
    return projects.sort((a, b) => 
      new Date(b.updated_at || b.created_at) - new Date(a.updated_at || a.created_at)
    );
  } catch (e) {
    return [];
  }
};

router.get('/', async (req, res) => {
  try {
    const projects = await listProjects();
    res.json({
      projects: projects.map(p => ({
        id: p.id,
        title: p.title,
        status: p.status,
        outline: p.outline,
        total_words_target: p.total_words_target,
        words_per_chapter: p.words_per_chapter,
        progress: {
          total_chapters: p.outline?.chapters?.length || 0,
          completed_chapters: p.chapters?.filter(c => c.status === 'finalized').length || 0,
          total_words: p.chapters?.reduce((sum, c) => sum + (c.word_count || 0), 0) || 0
        },
        created_at: p.created_at,
        updated_at: p.updated_at
      }))
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.post('/', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.createProject(req.body);
    res.status(201).json({
      id: project.id,
      title: project.title,
      status: project.status,
      outline: project.outline,
      total_words_target: project.total_words_target,
      words_per_chapter: project.words_per_chapter,
      progress: {
        total_chapters: project.outline?.chapters?.length || 0,
        completed_chapters: 0,
        total_words: 0
      },
      created_at: project.created_at
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/:id', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    const progress = await scheduler.getProgress(req.params.id);

    res.json({
      id: project.id,
      title: project.title,
      outline: project.outline,
      total_words_target: project.total_words_target,
      words_per_chapter: project.words_per_chapter,
      status: project.status,
      progress,
      created_at: project.created_at,
      updated_at: project.updated_at
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.put('/:id/outline', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    project.outline = req.body.outline || project.outline;
    project.updated_at = new Date().toISOString();
    await scheduler.saveProject(project);

    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.put('/:id/settings', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    if (req.body.words_per_chapter) {
      project.words_per_chapter = req.body.words_per_chapter;
    }
    if (req.body.total_words_target) {
      project.total_words_target = req.body.total_words_target;
    }
    project.updated_at = new Date().toISOString();
    await scheduler.saveProject(project);

    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.delete('/:id', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    const filePath = path.join(getStorageDir(), `${req.params.id}.json`);
    await fs.unlink(filePath);
    scheduler.projects.delete(req.params.id);

    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.post('/:id/write', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    if (project.status === 'writing') {
      return res.status(400).json({ error: 'Writing already in progress' });
    }

    await scheduler.startWriting(req.params.id);

    res.json({
      task_id: project.id,
      status: 'writing'
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/:id/progress', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const progress = await scheduler.getProgress(req.params.id);
    
    if (!progress) {
      return res.status(404).json({ error: 'Project not found' });
    }

    res.json(progress);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/:id/reviews', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    const reviews = [];
    for (const chapter of project.chapters || []) {
      if (chapter.scores) {
        reviews.push({
          chapter_num: chapter.number,
          scores: chapter.scores,
          feedback: chapter.feedback || '',
          timestamp: chapter.finalized_at || chapter.created_at
        });
      }
      if (chapter.review_history) {
        for (const review of chapter.review_history) {
          reviews.push({
            chapter_num: chapter.number,
            scores: review.scores,
            feedback: review.feedback,
            timestamp: review.timestamp
          });
        }
      }
    }

    res.json({ reviews });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/:id/export', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    let content = `# ${project.title}\n\n`;
    content += `> ${project.outline?.synopsis || '暂无简介'}\n\n`;

    const sortedChapters = [...project.chapters].sort((a, b) => a.number - b.number);
    
    for (const ch of sortedChapters) {
      content += `---\n\n`;
      content += `## 第${ch.number}章 ${ch.title}\n\n`;
      content += `${ch.content}\n\n`;
    }

    res.setHeader('Content-Type', 'text/plain; charset=utf-8');
    res.setHeader('Content-Disposition', `attachment; filename="${project.title}.txt"`);
    res.send(content);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

export default router;
