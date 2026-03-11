import os
import random
from diffusers import StableDiffusionPipeline
import torch
from PIL import Image

# -------------------------------
# Step 0: Setup output folder
# -------------------------------
output_folder = "generated_kolams"
os.makedirs(output_folder, exist_ok=True)

# -------------------------------
# Step 1: Load Stable Diffusion (CPU mode, no safety checker)
# -------------------------------
pipe = StableDiffusionPipeline.from_pretrained(
    "CompVis/stable-diffusion-v1-4",
    safety_checker=None
).to("cpu")

# -------------------------------
# Step 2: Flood-fill helper function
# -------------------------------
def flood_fill(image, x, y, new_color):
    """Fill a connected dark region with new_color"""
    pixels = image.load()
    width, height = image.size
    target_color = pixels[x, y]

    if target_color == new_color:
        return

    # Only fill dark areas (black/grey lines)
    if sum(target_color[:3]) > 600:  # too bright, skip
        return

    stack = [(x, y)]
    while stack:
        cx, cy = stack.pop()
        if 0 <= cx < width and 0 <= cy < height:
            if pixels[cx, cy] == target_color:
                pixels[cx, cy] = new_color
                stack.extend([
                    (cx + 1, cy), (cx - 1, cy),
                    (cx, cy + 1), (cx, cy - 1)
                ])

# -------------------------------
# Step 3: Generate Kolam image
# -------------------------------
def generate_kolam_image(prompt="Kolam pattern with traditional Indian rangoli design, colorful, no black background", seed=None):
    if seed is not None:
        generator = torch.Generator("cpu").manual_seed(seed)
    else:
        generator = None

    # Generate base image
    image = pipe(prompt, guidance_scale=7.5, generator=generator).images[0].convert("RGBA")

    width, height = image.size
    pixels = image.load()

    # Make sure background is white
    for x in range(width):
        for y in range(height):
            r, g, b, a = pixels[x, y]
            if r < 50 and g < 50 and b < 50:  # very dark (blackish)
                pixels[x, y] = (255, 255, 255, 255)

    # Create a palette of bright rangoli-like colors
    palette = [
        (255, 0, 0, 255),      # Red
        (0, 150, 255, 255),    # Blue
        (0, 200, 0, 255),      # Green
        (255, 165, 0, 255),    # Orange
        (255, 20, 147, 255),   # Pink
        (138, 43, 226, 255),   # Violet
        (255, 255, 0, 255),    # Yellow
        (0, 255, 255, 255)     # Cyan
    ]

    # Fill regions with consistent bright colors
    for _ in range(60):  # try 60 random points
        x, y = random.randint(0, width - 1), random.randint(0, height - 1)
        r, g, b, a = pixels[x, y]
        if r < 200 and g < 200 and b < 200:  # only color dark parts of design
            color = random.choice(palette)
            flood_fill(image, x, y, color)

    return image

# -------------------------------
# Step 4: Save multiple images
# -------------------------------
num_images = 5
for i in range(num_images):
    seed = random.randint(0, 10000)
    kolam_img = generate_kolam_image(seed=seed)
    filename = os.path.join(output_folder, f"kolam_colored_{seed}.png")
    kolam_img.save(filename)
    print(f"[SUCCESS] Colored Kolam saved at: {filename}")
