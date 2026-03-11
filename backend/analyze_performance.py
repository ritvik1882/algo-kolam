import torch
from torch.utils.data import DataLoader
from kolamnetv2 import KolamNetV2, SingleFolderKolamDataset
import pandas as pd
from sklearn.metrics import confusion_matrix, classification_report
import seaborn as sns
import matplotlib.pyplot as plt
from torchvision import transforms
import time
import os

# ---------------- Configuration ----------------
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
BATCH_SIZE = 4  # CPU-friendly batch size
MODEL_PATH = 'best_model.pth'
TEST_DATA_DIR = 'data/raw/test'
INTERMEDIATE_SAVE_FREQ = 100  # Save predictions every 100 batches
OUTPUT_DIR = 'results'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------- Load Dataset ----------------
test_dataset = SingleFolderKolamDataset(
    TEST_DATA_DIR,
    transform=transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])
    ]),
    csv_file=None
)

test_loader = DataLoader(
    test_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0  # Windows-safe
)

# ---------------- Load Model ----------------
model = KolamNetV2(num_classes=13)  # Update number of classes if needed
checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
model.load_state_dict(checkpoint['model_state_dict'])
model.to(DEVICE)
model.eval()

# ---------------- Evaluation ----------------
all_preds = []
all_labels = []

print(f"Starting evaluation on {len(test_dataset)} images...")

with torch.no_grad():
    for i, (images, labels, *rest) in enumerate(test_loader):
        start_time = time.time()

        images = images.to(DEVICE)
        labels = labels.to(DEVICE)

        outputs = model(images)
        _, preds = torch.max(outputs, 1)

        all_preds.extend(preds.cpu().numpy())
        all_labels.extend(labels.cpu().numpy())

        batch_time = time.time() - start_time
        print(f"Processed batch {i+1}/{len(test_loader)} in {batch_time:.2f}s")

        # Save intermediate results
        if (i + 1) % INTERMEDIATE_SAVE_FREQ == 0:
            df = pd.DataFrame({'Actual Label': all_labels, 'Predicted Label': all_preds})
            df.to_csv(os.path.join(OUTPUT_DIR, f'test_predictions_batch{i+1}.csv'), index=False)
            print(f"Saved intermediate predictions at batch {i+1}")

# ---------------- Classification Report ----------------
report = classification_report(all_labels, all_preds)
print("Classification Report:\n", report)

# ---------------- Confusion Matrix ----------------
cm = confusion_matrix(all_labels, all_preds)
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
plt.xlabel('Predicted')
plt.ylabel('Actual')
plt.title('Confusion Matrix')
plt.savefig(os.path.join(OUTPUT_DIR, 'confusion_matrix.png'))
print(f"Confusion matrix saved at {OUTPUT_DIR}/confusion_matrix.png")

# ---------------- Save Final Predictions ----------------
df = pd.DataFrame({'Actual Label': all_labels, 'Predicted Label': all_preds})
df.to_csv(os.path.join(OUTPUT_DIR, 'test_predictions.csv'), index=False)
print(f"Final predictions saved at {OUTPUT_DIR}/test_predictions.csv")

print("Evaluation completed successfully!")
