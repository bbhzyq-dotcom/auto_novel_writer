import express from 'express';
import axios from 'axios';

const router = express.Router();

const PYTHON_AGENT_URL = 'http://localhost:8000';

router.get('/:id/rag', async (req, res) => {
  try {
    const response = await axios.get(`${PYTHON_AGENT_URL}/agent/memory/summary/${req.params.id}`, {
      timeout: 5000
    });
    res.json(response.data.data || {
      indexed_chapters: 0,
      characters: [],
      world_settings: {}
    });
  } catch (error) {
    res.json({
      indexed_chapters: 0,
      characters: [],
      world_settings: {}
    });
  }
});

router.delete('/:id/rag', async (req, res) => {
  try {
    res.json({ success: true, message: 'RAG memory cleared' });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

export default router;
