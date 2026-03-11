**Algo Kolam** is a web application that brings the traditional Indian art form of Kolam to the digital world. This project allows users to explore a gallery of intricate Kolam designs and generate new, unique patterns. It combines a user-friendly interface with a powerful backend to create a seamless experience for discovering and creating Kolam art.


## Technologies used

*   **Frontend:** React, TypeScript, TailwindCSS, Vite, Three.js, Framer Motion
*   **Backend:** Python, Flask, Stable Diffusion, PyTorch (EfficientNet)
*   **Database & Storage:** Local SQLite + filesystem buffer

## Usage
1. Install python dependencies (python 3.9+)
    - create python virtual environment (run `python3 -m venv .venv` in root dir)
    - activate virtual environment (`source .venv/bin/activate`)
    - Install packages (`pip install -r requirements.txt`)
2. Copy local config template (`cp .env.example .env`) and adjust values if needed.
3. Install npm packages (`cd frontend && npm install`).
4. Start backend server (`python3 backend/app.py`).
5. Start frontend dev server (`cd frontend && npm run dev`).

## Local buffer pipeline

- `GET /api/kolam/next`: returns the next image from the ready local buffer.
- `POST /api/generate`: queues a generation job (does not block on image creation).
- `GET /api/buffer/status`: shows queue/worker status.
- Generated images are served from `/buffer-images/<filename>`.

On startup, the backend seeds the buffer with images from `frontend/public/my-images` and then continues generating images in a background worker to maintain the target buffer size.

## Notes

- The legacy Node backend in `backend/server.js` is deprecated and should not be used.
- Frontend dev proxy includes `/api` and `/buffer-images` routes to the Flask backend on `http://localhost:5000`.