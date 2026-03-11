**Algo Kolam** is a web application that brings the traditional Indian art form of Kolam to the digital world. This project allows users to explore a gallery of intricate Kolam designs and generate new, unique patterns. It combines a user-friendly interface with a powerful backend to create a seamless experience for discovering and creating Kolam art.


## Technologies used

*   **Frontend:** React, TypeScript, TailwindCSS, Vite, Three.js, Framer Motion
*   **Backend:** Python, Flask, Stable Diffusion, PyTorch (EfficientNet)
*   **Database & Storage:** Supabase (PostgreSQL and Storage)

## Usage
1. Install python dependencies (python 3.9+)
    - create python virtual environment (run `python3 -m venv .venv` in root dir)
    - activate virtual environment (`source .venv/bin/activate`)
    - Install packages (`pip install -r requirements.txt`)
2. Install npm packages (run `npm install` in frontend directory)
3. Configure Supabase   
    *   Create a new project on [Supabase](https://supabase.com/).
    *   In the **SQL Editor**, create the `kolams` table:
        ```sql
        CREATE TABLE kolams (
          id SERIAL PRIMARY KEY,
          image_data TEXT,
          created_at TIMESTAMPTZ DEFAULT NOW()
        );
        ```
    *   Create a Storage bucket named `kolam_images`.
    *   Set environment variables (or edit defaults in `backend/app.py`):
        ```bash
        export SUPABASE_URL="https://your-project.supabase.co"
        export SUPABASE_KEY="your-anon-key"
        ```
4.  Build frontend (`npm run build` in frontend directory)
5.  Start the backend server (`3 backend/app.py`)