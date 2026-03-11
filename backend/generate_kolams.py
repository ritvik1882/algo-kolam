from diffusers import StableDiffusionPipeline
from PIL import Image
import random
import os
import sys

# -------------------------------
# Step 0: Output folder
# -------------------------------
output_folder = "generated_kolams"
os.makedirs(output_folder, exist_ok=True)

# -------------------------------
# Step 1: Load pipeline
# -------------------------------
pipe = StableDiffusionPipeline.from_pretrained(
    "runwayml/stable-diffusion-v1-5"
).to("cpu")  # change to "cuda" if you have GPU

# Disable safety checker
pipe.safety_checker = None

# -------------------------------
# Step 2: Prompt
# -------------------------------
prompt = sys.argv[1] if len(sys.argv) > 1 else "traditional kolam design"

# -------------------------------
# Step 3: Generate 1 image
# -------------------------------
image = pipe(prompt, num_inference_steps=15).images[0]  # use fewer steps if CPU is slow

# -------------------------------
# Step 4: Apply random colors
# -------------------------------
image = image.convert("RGB")

# Random RGB shift
r_shift = random.randint(-50, 50)
g_shift = random.randint(-50, 50)
b_shift = random.randint(-50, 50)

r, g, b = image.split()
r = r.point(lambda i: max(0, min(255, i + r_shift)))
g = g.point(lambda i: max(0, min(255, i + g_shift)))
b = b.point(lambda i: max(0, min(255, i + b_shift)))
colored_image = Image.merge("RGB", (r, g, b))

# -------------------------------
# Step 5: Save
# -------------------------------
image_name = f"kolam_colored.png"
colored_image.save(os.path.join(output_folder, image_name))
print(image_name)
