import os
import random
from io import BytesIO
from pathlib import Path

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from supabase import create_client, Client
import torch
from torchvision import transforms
from PIL import Image
import traceback

from kolamnetv2 import KolamNetV2

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# During development, run `npm run dev` in the frontend folder.

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
UPLOAD_DIR = BASE_DIR / "uploads"

# Supabase credentials — set via env vars or fall back to defaults
SUPABASE_URL = os.environ.get(
    "SUPABASE_URL",
    "https://qgfbkuokmftfimnyzzmj.supabase.co",
)
SUPABASE_KEY = os.environ.get(
    "SUPABASE_KEY",
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InFnZmJrdW9rbWZ0Zmltbnl6em1qIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTgyMDUxMzIsImV4cCI6MjA3Mzc4MTEzMn0.fIr0G97tUiZdumGMMk1xQ07dmgcFTNTXH1nG7i1Fr54",
)

# ---------------------------------------------------------------------------
# Flask App
# ---------------------------------------------------------------------------
app = Flask(__name__, static_folder=str(FRONTEND_DIST), static_url_path="")
CORS(app)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# ---------------------------------------------------------------------------
# Supabase client (lazy — only created when generation endpoints are hit)
# ---------------------------------------------------------------------------
_supabase: Client | None = None


def get_supabase() -> Client:
    global _supabase
    if _supabase is None:
        _supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _supabase


# ---------------------------------------------------------------------------
# Stable Diffusion pipeline (lazy-loaded, heavy model)
# ---------------------------------------------------------------------------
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
            "Butterfly", "Cow", "Creeper", "Fish", "Footprint",
            "Geometric", "Kamal", "Kurma", "Loop", "Naga",
            "Parrot", "Peacock", "Tulsi",
        ]

        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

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
        prompt = "Kolam pattern with traditional Indian rangoli design, colorful, no black background"
    pipe = get_sd_pipe()
    generator = torch.Generator("cpu").manual_seed(seed) if seed is not None else None

    image = pipe(prompt, guidance_scale=7.5, generator=generator).images[0].convert("RGBA")
    width, height = image.size
    pixels = image.load()

    # Replace dark pixels with white
    for x in range(width):
        for y in range(height):
            r, g, b, a = pixels[x, y]
            if r < 50 and g < 50 and b < 50:
                pixels[x, y] = (255, 255, 255, 255)

    # Flood-fill random regions with vibrant colors
    palette = [
        (255, 0, 0, 255), (0, 150, 255, 255), (0, 200, 0, 255),
        (255, 165, 0, 255), (255, 20, 147, 255), (138, 43, 226, 255),
        (255, 255, 0, 255), (0, 255, 255, 255),
    ]
    for _ in range(60):
        rx, ry = random.randint(0, width - 1), random.randint(0, height - 1)
        r, g, b, a = pixels[rx, ry]
        if r < 200 and g < 200 and b < 200:
            flood_fill(image, rx, ry, random.choice(palette))

    return image


# ===================================================================
# GENERATION ENDPOINTS (from image-generation-backend/app.py)
# ===================================================================

@app.route("/api/generate", methods=["POST"])
def generate_and_store_kolam():
    try:
        seed = random.randint(0, 10000)
        kolam_img = generate_kolam_image(seed=seed)

        buffered = BytesIO()
        kolam_img.save(buffered, format="PNG")
        image_bytes = buffered.getvalue()

        file_path = f"kolam_{seed}.png"
        supabase = get_supabase()
        supabase.storage.from_("kolam_images").upload(
            file_path, image_bytes, {"content-type": "image/png"}
        )
        public_url = supabase.storage.from_("kolam_images").get_public_url(file_path)
        supabase.table("kolams").insert({"image_data": public_url}).execute()

        return jsonify({"image_data": public_url})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/sync_storage", methods=["POST"])
def sync_storage():
    try:
        supabase = get_supabase()
        db_res = supabase.table("kolams").select("image_data", count="exact").execute()
        existing_urls = {item["image_data"] for item in db_res.data}

        storage_files = supabase.storage.from_("kolam_images").list()
        if not storage_files:
            return jsonify({"message": "No files found in storage bucket."})

        new_kolams = []
        for file_obj in storage_files:
            file_name = file_obj.get("name")
            if not file_name or file_name == ".emptyFolderPlaceholder":
                continue
            public_url = supabase.storage.from_("kolam_images").get_public_url(file_name)
            if public_url not in existing_urls:
                new_kolams.append({"image_data": public_url})

        if new_kolams:
            supabase.table("kolams").insert(new_kolams).execute()
            return jsonify({"message": f"Successfully synced {len(new_kolams)} new images."})

        return jsonify({"message": "Database is already up to date."})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/kolam/next", methods=["GET"])
def get_next_kolam():
    try:
        supabase = get_supabase()
        data, count = supabase.table("kolams").select("id, image_data").execute()
        if not data[1]:
            return jsonify({"error": "No images in database. Sync storage or generate an image first."}), 404
        return jsonify(random.choice(data[1]))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ===================================================================
# CLASSIFICATION ENDPOINTS (from src/app.py)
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
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/classes")
def get_classes():
    classes = [
        "Butterfly", "Cow", "Creeper", "Fish", "Footprint",
        "Geometric", "Kamal", "Kurma", "Loop", "Naga",
        "Parrot", "Peacock", "Tulsi",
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
    return "<h1>Build the frontend first</h1><p>Run <code>npm run build</code> in frontend/</p>", 404


@app.route("/<path:path>")
def serve_frontend(path):
    """Serve frontend static assets; fall back to index.html for SPA routing."""
    file_path = FRONTEND_DIST / path
    if file_path.exists():
        return send_from_directory(str(FRONTEND_DIST), path)
    # SPA fallback
    return send_from_directory(str(FRONTEND_DIST), "index.html")


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, port=5000)
