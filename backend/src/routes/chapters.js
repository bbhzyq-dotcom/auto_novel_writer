import express from 'express';

const router = express.Router();

router.get('/:id/chapters', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    res.json({
      chapters: project.chapters.map(ch => ({
        number: ch.number,
        title: ch.title,
        status: ch.status,
        word_count: ch.word_count,
        score: ch.score,
        version: ch.version
      }))
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

router.get('/:id/chapters/:num', async (req, res) => {
  try {
    const scheduler = req.app.locals.scheduler;
    const project = await scheduler.getProject(req.params.id);
    
    if (!project) {
      return res.status(404).json({ error: 'Project not found' });
    }

    const chapter = project.chapters.find(ch => ch.number === parseInt(req.params.num));
    
    if (!chapter) {
      return res.status(404).json({ error: 'Chapter not found' });
    }

    res.json(chapter);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

export default router;
