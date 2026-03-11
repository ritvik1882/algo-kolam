import torch
import torch.nn as nn
from torchvision import transforms
from torch.utils.data import Dataset, DataLoader, random_split
from PIL import Image
import os
import pandas as pd
import random

try:
    from efficientnet_pytorch import EfficientNet
except ImportError:
    print("Please install efficientnet-pytorch: pip install efficientnet-pytorch")
    exit()

# -------------------------------
# Attention Modules
# -------------------------------
class DenseChannelAttentionModule(nn.Module):
    def __init__(self, in_channels, reduction_ratio=16):
        super(DenseChannelAttentionModule, self).__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.max_pool = nn.AdaptiveMaxPool2d(1)
        self.fc = nn.Sequential(
            nn.Linear(in_channels, in_channels // reduction_ratio),
            nn.ReLU(inplace=True),
            nn.Linear(in_channels // reduction_ratio, in_channels)
        )

    def forward(self, x):
        batch_size, channels, _, _ = x.size()
        avg_out = self.fc(self.avg_pool(x).view(batch_size, channels))
        max_out = self.fc(self.max_pool(x).view(batch_size, channels))
        out = torch.sigmoid(avg_out + max_out).view(batch_size, channels, 1, 1)
        return x * out

class ParallelSpatialChannelModule(nn.Module):
    def __init__(self, in_channels):
        super(ParallelSpatialChannelModule, self).__init__()
        self.channel_attention = DenseChannelAttentionModule(in_channels)
        self.spatial_attention = nn.Sequential(
            nn.Conv2d(2, 1, kernel_size=7, padding=3),
            nn.Sigmoid()
        )

    def forward(self, x):
        channel_out = self.channel_attention(x)
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        spatial_out = torch.cat([avg_out, max_out], dim=1)
        spatial_out = self.spatial_attention(spatial_out)
        out = channel_out * spatial_out
        return out

# -------------------------------
# KolamNetV2 Model
# -------------------------------
class KolamNetV2(nn.Module):
    def __init__(self, num_classes=13):
        super(KolamNetV2, self).__init__()
        self.backbone = EfficientNet.from_pretrained('efficientnet-b4')
        in_features = self.backbone._fc.in_features
        self.backbone._fc = nn.Identity()

        self.dcam1 = DenseChannelAttentionModule(in_features)
        self.dcam2 = DenseChannelAttentionModule(in_features)
        self.pscm = ParallelSpatialChannelModule(in_features)

        self.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(in_features, 512),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(512, num_classes)
        )

    def forward(self, x):
        features = self.backbone(x)
        features = features.unsqueeze(-1).unsqueeze(-1)
        features = self.dcam1(features)
        features = self.dcam2(features)
        features = self.pscm(features)
        features = features.view(features.size(0), -1)
        output = self.classifier(features)
        return output

# -------------------------------
# Dataset for Single Folder
# -------------------------------
class SingleFolderKolamDataset(Dataset):
    def __init__(self, root_dir, transform=None, csv_file=None):
        self.root_dir = root_dir
        self.transform = transform
        self.image_paths = []
        for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
            self.image_paths.extend([os.path.join(root_dir, f) for f in os.listdir(root_dir) if f.lower().endswith(ext)])
        
        self.labels = None
        if csv_file and os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
            self.labels = {row['filename']: row['label'] for _, row in df.iterrows()}

        print(f"Loaded {len(self.image_paths)} images from {root_dir}")

    def __len__(self):
        return len(self.image_paths)

    def __getitem__(self, idx):
        img_path = self.image_paths[idx]
        try:
            image = Image.open(img_path).convert('RGB')
        except:
            # Fallback to random image if error occurs
            idx = random.randint(0, len(self.image_paths)-1)
            img_path = self.image_paths[idx]
            image = Image.open(img_path).convert('RGB')

        if self.labels:
            filename = os.path.basename(img_path)
            label = self.labels.get(filename, 0)
        else:
            label = 0  # dummy label for prediction

        if self.transform:
            image = self.transform(image)

        return image, label, img_path

# -------------------------------
# CSV Template Creator
# -------------------------------
def create_label_csv(image_dir, csv_path):
    image_files = []
    for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
        image_files.extend([f for f in os.listdir(image_dir) if f.lower().endswith(ext)])
    df = pd.DataFrame({'filename': image_files, 'label': [-1]*len(image_files)})
    df.to_csv(csv_path, index=False)
    print(f"Created CSV template at {csv_path}. Edit labels (0-{len(image_files)-1}).")

# -------------------------------
# Data Loaders
# -------------------------------
def get_data_loaders_single_folder(data_dir, batch_size=16, img_size=224, train_ratio=0.7, val_ratio=0.15, csv_file=None):
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(img_size),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485,0.456,0.406], std=[0.229,0.224,0.225])
    ])
    val_transform = transforms.Compose([
        transforms.Resize((img_size,img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485,0.456,0.406], std=[0.229,0.224,0.225])
    ])

    full_dataset = SingleFolderKolamDataset(data_dir, transform=None, csv_file=csv_file)
    if len(full_dataset)==0:
        raise ValueError(f"No images found in {data_dir}!")

    dataset_size = len(full_dataset)
    train_size = int(train_ratio*dataset_size)
    val_size = int(val_ratio*dataset_size)
    test_size = dataset_size - train_size - val_size

    train_subset, val_subset, test_subset = random_split(full_dataset, [train_size, val_size, test_size])

    # Assign transforms
    train_subset.dataset.transform = train_transform
    val_subset.dataset.transform   = val_transform
    test_subset.dataset.transform  = val_transform

    train_loader = DataLoader(train_subset, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader   = DataLoader(val_subset, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader  = DataLoader(test_subset, batch_size=batch_size, shuffle=False, num_workers=0)

    print(f"Training samples: {len(train_loader.dataset)}")
    print(f"Validation samples: {len(val_loader.dataset)}")
    print(f"Test samples: {len(test_loader.dataset)}")

    return train_loader, val_loader, test_loader
