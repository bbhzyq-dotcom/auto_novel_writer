import express from 'express';
import cors from 'cors';
import { createServer } from 'http';
import { WebSocketServer } from 'ws';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import fs from 'fs/promises';

import projectRoutes from './routes/projects.js';
import chapterRoutes from './routes/chapters.js';
import agentRoutes from './routes/agents.js';
import { SchedulerService } from './services/SchedulerService.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const app = express();
const server = createServer(app);
const wss = new WebSocketServer({ server });

app.use(cors());
app.use(express.json());

const scheduler = new SchedulerService();

const clients = new Map();

wss.on('connection', (ws, req) => {
  const url = new URL(req.url, 'http://localhost');
  const projectId = url.searchParams.get('projectId');
  
  if (projectId) {
    clients.set(projectId, ws);
  }

  ws.on('close', () => {
    if (projectId) {
      clients.delete(projectId);
    }
  });
});

scheduler.on('event', (event) => {
  const client = clients.get(event.projectId);
  if (client && client.readyState === 1) {
    client.send(JSON.stringify(event));
  }
});

app.locals.scheduler = scheduler;

app.use('/api/v1/projects', projectRoutes);
app.use('/api/v1/projects', chapterRoutes);
app.use('/api/v1', agentRoutes);

app.get('/health', (req, res) => {
  res.json({ status: 'healthy' });
});

const PORT = process.env.PORT || 3001;

server.listen(PORT, () => {
  console.log(`Backend API server running on port ${PORT}`);
});
