import hashlib
import os
import random
import shutil
import sqlite3
import threading
import time
import traceback
from pathlib import Path
from typing import Any

import torch
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from PIL import Image
from torchvision import transforms
from werkzeug.utils import secure_filename

from kolamnetv2 import KolamNetV2

# Configuration
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
UPLOAD_DIR = BASE_DIR / "uploads"
GENERATED_DIR = BASE_DIR / "backend" / "images_generated"
FALLBACK_DIR = BASE_DIR / "frontend" / "public" / "images_fallback"
DB_PATH = BASE_DIR / "backend" / "kolam_buffer.db"

DEFAULT_PROMPT = os.environ.get(
    "KOLAM_DEFAULT_PROMPT",
    "Kolam pattern with traditional Indian kolam design, colorful, no black background",
)
BUFFER_TARGET_READY = int(os.environ.get("BUFFER_TARGET_READY", "30"))
WORKER_SLEEP_SECONDS = float(os.environ.get("WORKER_SLEEP_SECONDS", "1.0"))

# Flask App
app = Flask(__name__, static_folder=str(FRONTEND_DIST), static_url_path="")
CORS(app)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(GENERATED_DIR, exist_ok=True)

# SQLite storage + worker state
_db_lock = threading.Lock()
_db_conn: sqlite3.Connection | None = None
_worker_thread: threading.Thread | None = None
_worker_started = False


# Stable Diffusion pipeline (lazy-loaded, heavy model)
_sd_pipe = None


def get_sd_pipe():
    global _sd_pipe
    if _sd_pipe is None:
        from diffusers import StableDiffusionPipeline

        _sd_pipe = StableDiffusionPipeline.from_pretrained(
            "CompVis/stable-diffusion-v1-4", safety_checker=None
        ).to("cpu")
    return _sd_pipe


# ---------------------------------------------------------------------------
# Kolam Classifier (lazy-loaded)
# ---------------------------------------------------------------------------
_classifier = None


class KolamClassifier:
    def __init__(self, model_path="best_model.pth"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = KolamNetV2(num_classes=13)

        if os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model = self.model.to(self.device)
        self.model.eval()

        self.classes = [
            "Butterfly",
            "Cow",
            "Creeper",
            "Fish",
            "Footprint",
            "Geometric",
            "Kamal",
            "Kurma",
            "Loop",
            "Naga",
            "Parrot",
            "Peacock",
            "Tulsi",
        ]

        self.transform = transforms.Compose(
            [
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
                ),
            ]
        )

    def predict(self, image_path):
        image = Image.open(image_path).convert("RGB")
        image = self.transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            outputs = self.model(image)
            probabilities = torch.softmax(outputs, dim=1)
            confidence, predicted = torch.max(probabilities, 1)

        class_idx = predicted.item()
        all_probs = probabilities.squeeze().cpu().numpy()

        return {
            "class": self.classes[class_idx],
            "confidence": confidence.item(),
            "all_probabilities": {
                self.classes[i]: float(all_probs[i]) for i in range(len(self.classes))
            },
        }


def load_classifier():
    global _classifier
    if _classifier is None:
        _classifier = KolamClassifier("best_model.pth")
    return _classifier


def get_db() -> sqlite3.Connection:
    global _db_conn
    if _db_conn is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _db_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _db_conn.row_factory = sqlite3.Row
    return _db_conn


def init_db() -> None:
    conn = get_db()
    with _db_lock:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kolam_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT UNIQUE,
                image_hash TEXT,
                prompt TEXT,
                seed INTEGER,
                source TEXT NOT NULL DEFAULT 'generated',
                status TEXT NOT NULL DEFAULT 'pending',
                served_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                last_served_at TEXT,
                error_text TEXT,
                priority INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_kolam_status_priority ON kolam_images(status, priority, id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_kolam_hash_status ON kolam_images(image_hash, status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_kolam_source_status ON kolam_images(source, status, served_count)"
        )
        # Migrate existing DBs that lack the `source` column
        cols = [row[1] for row in conn.execute("PRAGMA table_info(kolam_images)").fetchall()]
        if "source" not in cols:
            conn.execute("ALTER TABLE kolam_images ADD COLUMN source TEXT NOT NULL DEFAULT 'generated'")
        conn.commit()


def compute_image_hash(file_path: Path) -> str:
    hasher = hashlib.sha256()
    with file_path.open("rb") as file:
        while chunk := file.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()


def register_fallback_images() -> int:
    """Scan fallback folder and register images in DB (source='fallback').
    Files stay in images_fallback; no copy needed."""
    if not FALLBACK_DIR.exists():
        return 0

    inserted = 0
    for img_path in FALLBACK_DIR.glob("*.png"):
        image_hash = compute_image_hash(img_path)
        conn = get_db()
        with _db_lock:
            existing = conn.execute(
                "SELECT id FROM kolam_images WHERE file_name = ?",
                (img_path.name,),
            ).fetchone()
            if existing:
                continue
            conn.execute(
                """
                INSERT INTO kolam_images(file_name, image_hash, prompt, seed, source, status, served_count, priority)
                VALUES (?, ?, ?, ?, 'fallback', 'ready', 0, 0)
                """,
                (img_path.name, image_hash, "fallback image", None),
            )
            conn.commit()
            inserted += 1

    return inserted


def reconcile_generated_dir() -> int:
    """Scan images_generated folder and register any untracked files."""
    conn = get_db()
    inserted = 0
    for file_path in GENERATED_DIR.glob("*.png"):
        image_hash = compute_image_hash(file_path)
        with _db_lock:
            existing = conn.execute(
                "SELECT id FROM kolam_images WHERE file_name = ?",
                (file_path.name,),
            ).fetchone()
            if existing:
                continue
            duplicate = conn.execute(
                "SELECT id FROM kolam_images WHERE image_hash = ? AND status = 'ready'",
                (image_hash,),
            ).fetchone()
            if duplicate:
                continue
            conn.execute(
                """
                INSERT INTO kolam_images(file_name, image_hash, prompt, seed, source, status, served_count, priority)
                VALUES (?, ?, ?, ?, 'generated', 'ready', 0, 0)
                """,
                (file_path.name, image_hash, "reconciled image", None),
            )
            conn.commit()
            inserted += 1
    return inserted


# ---------------------------------------------------------------------------
# Image generation helpers
# ---------------------------------------------------------------------------
def flood_fill(image, x, y, new_color):
    pixels = image.load()
    width, height = image.size
    target_color = pixels[x, y]
    if target_color == new_color:
        return
    if sum(target_color[:3]) > 600:
        return
    stack = [(x, y)]
    while stack:
        cx, cy = stack.pop()
        if 0 <= cx < width and 0 <= cy < height and pixels[cx, cy] == target_color:
            pixels[cx, cy] = new_color
            stack.extend([(cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)])


def generate_kolam_image(prompt=None, seed=None):
    if prompt is None:
        prompt = DEFAULT_PROMPT
    pipe = get_sd_pipe()
    generator = torch.Generator("cpu").manual_seed(seed) if seed is not None else None

    image = pipe(prompt, guidance_scale=7.5, generator=generator).images[0].convert("RGBA")
    width, height = image.size
    pixels = image.load()

    for x in range(width):
        for y in range(height):
            r, g, b, a = pixels[x, y]
            if r < 50 and g < 50 and b < 50:
                pixels[x, y] = (255, 255, 255, 255)

    palette = [
        (255, 0, 0, 255),
        (0, 150, 255, 255),
        (0, 200, 0, 255),
        (255, 165, 0, 255),
        (255, 20, 147, 255),
        (138, 43, 226, 255),
        (255, 255, 0, 255),
        (0, 255, 255, 255),
    ]
    for _ in range(60):
        rx, ry = random.randint(0, width - 1), random.randint(0, height - 1)
        r, g, b, a = pixels[rx, ry]
        if r < 200 and g < 200 and b < 200:
            flood_fill(image, rx, ry, random.choice(palette))

    return image


def enqueue_generation(prompt: str | None, seed: int | None, priority: int = 0) -> int:
    conn = get_db()
    with _db_lock:
        cursor = conn.execute(
            """
            INSERT INTO kolam_images(prompt, seed, status, served_count, priority)
            VALUES (?, ?, 'pending', 0, ?)
            """,
            (prompt or DEFAULT_PROMPT, seed, priority),
        )
        conn.commit()
        return int(cursor.lastrowid)


def claim_pending_job() -> dict[str, Any] | None:
    conn = get_db()
    with _db_lock:
        row = conn.execute(
            """
            SELECT id, prompt, seed
            FROM kolam_images
            WHERE status = 'pending'
            ORDER BY priority DESC, id ASC
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            return None

        conn.execute(
            "UPDATE kolam_images SET status = 'generating', error_text = NULL WHERE id = ?",
            (row["id"],),
        )
        conn.commit()

        return {"id": row["id"], "prompt": row["prompt"], "seed": row["seed"]}


def get_buffer_counts() -> dict[str, int]:
    conn = get_db()
    with _db_lock:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS count FROM kolam_images GROUP BY status"
        ).fetchall()
    counts = {"pending": 0, "generating": 0, "ready": 0, "failed": 0, "duplicate": 0}
    for row in rows:
        counts[row["status"]] = row["count"]
    return counts


def _mark_job_failed(job_id: int, message: str) -> None:
    conn = get_db()
    with _db_lock:
        conn.execute(
            "UPDATE kolam_images SET status = 'failed', error_text = ? WHERE id = ?",
            (message, job_id),
        )
        conn.commit()


def _mark_job_duplicate(job_id: int, file_name: str, image_hash: str, duplicate_id: int) -> None:
    conn = get_db()
    with _db_lock:
        conn.execute(
            """
            UPDATE kolam_images
            SET status = 'duplicate', file_name = ?, image_hash = ?, error_text = ?
            WHERE id = ?
            """,
            (file_name, image_hash, f"duplicate_of:{duplicate_id}", job_id),
        )
        conn.commit()


def _mark_job_ready(job_id: int, file_name: str, image_hash: str, seed: int, prompt: str) -> None:
    conn = get_db()
    with _db_lock:
        conn.execute(
            """
            UPDATE kolam_images
            SET status = 'ready', file_name = ?, image_hash = ?, seed = ?, prompt = ?, error_text = NULL
            WHERE id = ?
            """,
            (file_name, image_hash, seed, prompt, job_id),
        )
        conn.commit()


def process_generation_job(job: dict[str, Any]) -> None:
    job_id = int(job["id"])
    seed = int(job["seed"]) if job["seed"] is not None else random.randint(0, 10000)
    prompt = job["prompt"] or DEFAULT_PROMPT
    file_name = f"kolam_gen_{job_id}_{seed}.png"
    file_path = GENERATED_DIR / file_name

    try:
        image = generate_kolam_image(prompt=prompt, seed=seed)
        image.save(file_path, format="PNG")
        image_hash = compute_image_hash(file_path)

        conn = get_db()
        with _db_lock:
            duplicate = conn.execute(
                "SELECT id FROM kolam_images WHERE image_hash = ? AND status = 'ready' AND id != ?",
                (image_hash, job_id),
            ).fetchone()

        if duplicate is not None:
            if file_path.exists():
                file_path.unlink(missing_ok=True)
            _mark_job_duplicate(job_id, file_name, image_hash, int(duplicate["id"]))
            return

        _mark_job_ready(job_id, file_name, image_hash, seed, prompt)
    except Exception as error:
        traceback.print_exc()
        _mark_job_failed(job_id, str(error))


def worker_loop() -> None:
    while True:
        try:
            counts = get_buffer_counts()
            if counts["ready"] + counts["pending"] + counts["generating"] < BUFFER_TARGET_READY:
                enqueue_generation(DEFAULT_PROMPT, random.randint(0, 10000), priority=0)

            job = claim_pending_job()
            if job is not None:
                process_generation_job(job)
            else:
                time.sleep(WORKER_SLEEP_SECONDS)
        except Exception:
            traceback.print_exc()
            time.sleep(WORKER_SLEEP_SECONDS)


def ensure_worker_started() -> None:
    global _worker_thread, _worker_started
    if _worker_started and _worker_thread and _worker_thread.is_alive():
        return

    _worker_thread = threading.Thread(target=worker_loop, daemon=True, name="kolam-buffer-worker")
    _worker_thread.start()
    _worker_started = True


init_db()
register_fallback_images()
reconcile_generated_dir()


# ===================================================================
# LOCAL BUFFER ENDPOINTS
# ===================================================================

@app.route("/api/generate", methods=["POST"])
def enqueue_generate_kolam():
    ensure_worker_started()
    payload = request.get_json(silent=True) or {}

    prompt = payload.get("prompt") if isinstance(payload.get("prompt"), str) else None
    seed_value = payload.get("seed")
    seed: int | None = None
    if seed_value is not None:
        try:
            seed = int(seed_value)
        except (TypeError, ValueError):
            return jsonify({"error": "seed must be an integer"}), 400

    job_id = enqueue_generation(prompt, seed, priority=1)
    return jsonify({"status": "queued", "job_id": job_id}), 202


@app.route("/api/buffer/status", methods=["GET"])
def get_buffer_status():
    ensure_worker_started()
    counts = get_buffer_counts()
    conn = get_db()
    with _db_lock:
        newest = conn.execute(
            "SELECT file_name, created_at FROM kolam_images WHERE status = 'ready' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        oldest = conn.execute(
            "SELECT file_name, created_at FROM kolam_images WHERE status = 'ready' ORDER BY id ASC LIMIT 1"
        ).fetchone()

    return jsonify(
        {
            "target_ready": BUFFER_TARGET_READY,
            "counts": counts,
            "worker_alive": bool(_worker_thread and _worker_thread.is_alive()),
            "oldest_ready": dict(oldest) if oldest else None,
            "newest_ready": dict(newest) if newest else None,
            "state": "ready" if counts["ready"] > 0 else "warming",
        }
    )


@app.route("/api/sync_storage", methods=["POST"])
def sync_storage():
    fallback = register_fallback_images()
    generated = reconcile_generated_dir()
    return jsonify(
        {
            "message": "Local sync complete",
            "fallback_registered": fallback,
            "generated_reconciled": generated,
        }
    )


@app.route("/api/kolam/next", methods=["GET"])
def get_next_kolam():
    ensure_worker_started()
    conn = get_db()

    # Step 1: Try generated images first (least-served, then newest)
    with _db_lock:
        generated_rows = conn.execute(
            """
            SELECT id, file_name, served_count, source
            FROM kolam_images
            WHERE status = 'ready' AND source = 'generated'
            ORDER BY served_count ASC, id DESC
            LIMIT 20
            """
        ).fetchall()

    # Step 2: Fall back to fallback images only if no generated available
    if not generated_rows:
        with _db_lock:
            generated_rows = conn.execute(
                """
                SELECT id, file_name, served_count, source
                FROM kolam_images
                WHERE status = 'ready' AND source = 'fallback'
                ORDER BY served_count ASC, id DESC
                LIMIT 20
                """
            ).fetchall()

    if not generated_rows:
        return (
            jsonify(
                {
                    "error": "No images available. Try again shortly.",
                    "state": "warming",
                }
            ),
            503,
        )

    # Pick the least-served candidate to avoid repeats
    min_served = generated_rows[0]["served_count"]
    least_served = [r for r in generated_rows if r["served_count"] == min_served]
    candidate = random.choice(least_served)

    source_type = candidate["source"]
    if source_type == "generated":
        image_path = GENERATED_DIR / candidate["file_name"]
    else:
        image_path = FALLBACK_DIR / candidate["file_name"]

    if not image_path.exists():
        _mark_job_failed(int(candidate["id"]), "image file missing")
        return jsonify({"error": "Image file missing, retry"}), 503

    with _db_lock:
        conn.execute(
            """
            UPDATE kolam_images
            SET served_count = served_count + 1,
                last_served_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (candidate["id"],),
        )
        conn.commit()

    if source_type == "generated":
        url = f"/images-generated/{candidate['file_name']}"
    else:
        url = f"/images_fallback/{candidate['file_name']}"

    return jsonify(
        {
            "id": candidate["id"],
            "image_data": url,
            "source": source_type,
        }
    )


@app.route("/images-generated/<path:filename>", methods=["GET"])
def serve_generated_image(filename):
    return send_from_directory(str(GENERATED_DIR), filename)


# ===================================================================
# CLASSIFICATION ENDPOINTS
# ===================================================================

@app.route("/api/predict", methods=["POST"])
def predict_kolam():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        clf = load_classifier()
        result = clf.predict(filepath)
        return jsonify(result)
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@app.route("/api/classes")
def get_classes():
    classes = [
        "Butterfly",
        "Cow",
        "Creeper",
        "Fish",
        "Footprint",
        "Geometric",
        "Kamal",
        "Kurma",
        "Loop",
        "Naga",
        "Parrot",
        "Peacock",
        "Tulsi",
    ]
    descriptions = {
        "Butterfly": "Fertility and good fortune",
        "Cow": "Agricultural sustenance",
        "Creeper": "Family expansion",
        "Fish": "Divine blessing",
        "Footprint": "Sacred symbol",
        "Geometric": "Meditation and rituals",
        "Kamal": "Purity and enlightenment (Lotus)",
        "Kurma": "Ancient incarnation of Vishnu (Tortoise)",
        "Loop": "Mathematical patterns with knots",
        "Naga": "DNA-like structures",
        "Parrot": "Love and serenity",
        "Peacock": "National bird of India",
        "Tulsi": "Therapeutic properties (Basil)",
    }
    return jsonify({"classes": classes, "descriptions": descriptions})


# ===================================================================
# FRONTEND SERVING (production — serves built frontend dist/)
# ===================================================================

@app.route("/")
def serve_index():
    if FRONTEND_DIST.exists():
        return send_from_directory(str(FRONTEND_DIST), "index.html")
    return (
        "<h1>Build the frontend first</h1><p>Run <code>npm run build</code> in frontend/</p>",
        404,
    )


@app.route("/<path:path>")
def serve_frontend(path):
    file_path = FRONTEND_DIST / path
    if file_path.exists():
        return send_from_directory(str(FRONTEND_DIST), path)
    return send_from_directory(str(FRONTEND_DIST), "index.html")


if __name__ == "__main__":
    ensure_worker_started()
    app.run(debug=True, port=5000)
