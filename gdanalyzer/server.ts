import express from 'express';
import { createServer as createViteServer } from 'vite';
import { createProxyMiddleware } from 'http-proxy-middleware';
import { spawn } from 'child_process';
import path from 'path';
import fs from 'fs';

const app = express();
const PORT = process.env.PORT || 3000;
const FASTAPI_PORT = 8000;

let pythonProcess: any = null;

// Start FastAPI backend daemon if not already running
function startFastAPI() {
  try {
    console.log('[FastAPI] Spawning Python FastAPI backend on port 8000...');
    pythonProcess = spawn('python3', ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', String(FASTAPI_PORT)], {
      cwd: process.cwd(),
      stdio: ['ignore', 'inherit', 'inherit'],
      env: { ...process.env, PYTHONPATH: `${process.cwd()}:${process.cwd()}/backend` }
    });

    pythonProcess.on('error', (err: any) => {
      console.warn('[FastAPI] Could not spawn uvicorn process directly:', err.message);
    });

    pythonProcess.on('exit', (code: any, signal: any) => {
      console.log(`[FastAPI] Backend exited with code ${code} signal ${signal}`);
    });
  } catch (err: any) {
    console.warn('[FastAPI] Error initializing FastAPI process:', err);
  }
}

async function startServer() {
  startFastAPI();

  // Proxy /api requests to Python FastAPI backend
  app.use(
    '/api',
    createProxyMiddleware({
      target: `http://127.0.0.1:${FASTAPI_PORT}`,
      changeOrigin: true,
      ws: true,
      on: {
        error: (err: any, req: any, res: any) => {
          console.warn(`[Proxy Error] FastAPI backend not answering on /api:`, err?.message);
          if (res && typeof res.status === 'function' && !res.headersSent) {
            res.status(503).json({
              status: 'warning',
              message: 'FastAPI backend is starting up or reloading. Please retry in a few seconds.',
              error: err?.message
            });
          }
        }
      }
    } as any)
  );

  // In development, hook up Vite middleware
  if (process.env.NODE_ENV !== 'production') {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    // In production, serve static files from dist
    const distPath = path.resolve(process.cwd(), 'dist');
    if (fs.existsSync(distPath)) {
      app.use(express.static(distPath));
      app.get('*', (req, res) => {
        res.sendFile(path.resolve(distPath, 'index.html'));
      });
    }
  }

  app.listen(PORT, () => {
    console.log(`[Server] GDAnalyzer full-stack server running on http://0.0.0.0:${PORT}`);
    console.log(`[Server] Proxying /api to http://127.0.0.1:${FASTAPI_PORT}`);
  });
}

// Cleanup child process on exit
process.on('SIGTERM', () => {
  if (pythonProcess) pythonProcess.kill('SIGTERM');
  process.exit(0);
});

process.on('SIGINT', () => {
  if (pythonProcess) pythonProcess.kill('SIGINT');
  process.exit(0);
});

startServer();
