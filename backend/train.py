import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import ReduceLROnPlateau
from tqdm import tqdm
import json
import argparse

# Import the modified data loader
from kolamnetv2 import KolamNetV2, get_data_loaders_single_folder, create_label_csv

def train_model(model, train_loader, val_loader, device='cuda', num_epochs=100):
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-4)
    scheduler = ReduceLROnPlateau(optimizer, mode='min', factor=0.1, patience=5)

    
    best_acc = 0.0
    history = {'train_loss': [], 'val_loss': [], 'train_acc': [], 'val_acc': []}
    
    for epoch in range(num_epochs):
        # Training phase
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0
        
        train_bar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{num_epochs} [Train]')
        for inputs, labels, _ in train_bar:  # Ignore image paths
            inputs, labels = inputs.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            running_loss += loss.item()
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()
            
            train_bar.set_postfix(loss=running_loss/(train_bar.n+1), acc=100.*correct/total)
        
        train_loss = running_loss / len(train_loader)
        train_acc = 100. * correct / total
        history['train_loss'].append(train_loss)
        history['train_acc'].append(train_acc)
        
        # Validation phase
        model.eval()
        val_loss = 0.0
        correct = 0
        total = 0
        
        with torch.no_grad():
            val_bar = tqdm(val_loader, desc=f'Epoch {epoch+1}/{num_epochs} [Val]')
            for inputs, labels, _ in val_bar:  # Ignore image paths
                inputs, labels = inputs.to(device), labels.to(device)
                
                outputs = model(inputs)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = outputs.max(1)
                total += labels.size(0)
                correct += predicted.eq(labels).sum().item()
                
                val_bar.set_postfix(loss=val_loss/(val_bar.n+1), acc=100.*correct/total)
        
        val_loss = val_loss / len(val_loader)
        val_acc = 100. * correct / total
        history['val_loss'].append(val_loss)
        history['val_acc'].append(val_acc)
        
        # Update learning rate
        scheduler.step(val_loss)
        
        # Save best model
        if val_acc > best_acc:
            best_acc = val_acc
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'best_acc': best_acc,
                'history': history
            }, 'best_model.pth')
            print(f'New best model saved with validation accuracy: {best_acc:.2f}%')
        
        print(f'Epoch {epoch+1}/{num_epochs}: '
              f'Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%, '
              f'Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.2f}%')
    
    # Save training history
    with open('training_history.json', 'w') as f:
        json.dump(history, f)
    
    return history

def main():
    parser = argparse.ArgumentParser(description='Train KolamNetV2 on single folder of images')
    parser.add_argument('--data_dir', type=str, default='data/raw', help='Directory with all images')
    parser.add_argument('--csv_file', type=str, default=None, help='CSV file with labels (optional)')
    parser.add_argument('--create_csv', action='store_true', help='Create a template CSV file for labels')
    args = parser.parse_args()
    
    # Create label CSV template if requested
    if args.create_csv:
        create_label_csv(args.data_dir, 'labels.csv')
        return
    
    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f'Using device: {device}')
    
    # Create model
    model = KolamNetV2(num_classes=13)
    model = model.to(device)
    
    # Data loaders
    print("Loading data...")
    train_loader, val_loader, test_loader = get_data_loaders_single_folder(
        args.data_dir, 
        batch_size=8, 
        csv_file=args.csv_file
    )
    
    # Train the model
    print("Starting training...")
    history = train_model(model, train_loader, val_loader, device=device, num_epochs=50)
    
    print('Training completed!')

if __name__ == '__main__':
    main()
    data_dir = 'data/raw'   # or get from argument: --data_dir
csv_file = None         # Or path to your label CSV if available

train_loader, val_loader, test_loader = get_data_loaders_single_folder(data_dir, csv_file=csv_file)
model = KolamNetV2(num_classes=13).to(torch.device('cuda' if torch.cuda.is_available() else 'cpu'))
train_model(model, train_loader, val_loader, device=model.device, num_epochs=50)
import argparse
from kolamnetv2 import KolamNetV2, get_data_loaders_single_folder, create_label_csv

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data_dir', type=str, required=True)
    parser.add_argument('--csv_file', type=str, default=None)
    args = parser.parse_args()

    data_dir = args.data_dir
    csv_file = args.csv_file

    train_loader, val_loader, test_loader = get_data_loaders_single_folder(
        data_dir=data_dir,
        csv_file=csv_file,
        batch_size=16
    )
    
    # Continue training...
    print(f"Loaded {len(train_loader.dataset)} training samples")

import torch
import torch.nn as nn
import torch.optim as optim
from kolamnetv2 import KolamNetV2, get_data_loaders_single_folder

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

data_dir = "data/raw"       # Path to your images
csv_file = None             # Use only if you have a CSV with labels
batch_size = 16
num_epochs = 50
learning_rate = 1e-4
img_size = 224

train_loader, val_loader, test_loader = get_data_loaders_single_folder(
    data_dir=data_dir,
    batch_size=batch_size,
    img_size=img_size,
    csv_file=csv_file
)

model = KolamNetV2(num_classes=13).to(device)
criterion = nn.CrossEntropyLoss()
optimizer = optim.Adam(model.parameters(), lr=learning_rate)
scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.1, patience=5)

for epoch in range(num_epochs):
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for images, labels, _ in train_loader:  # ignore image paths
        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item()
        _, predicted = torch.max(outputs.data, 1)
        total += labels.size(0)
        correct += (predicted == labels).sum().item()

    train_loss = running_loss / len(train_loader)
    train_acc = correct / total

    # Validation
    model.eval()
    val_loss = 0.0
    val_correct = 0
    val_total = 0
    with torch.no_grad():
        for images, labels, _ in val_loader:
            images = images.to(device)
            labels = labels.to(device)
            outputs = model(images)
            loss = criterion(outputs, labels)
            val_loss += loss.item()
            _, predicted = torch.max(outputs.data, 1)
            val_total += labels.size(0)
            val_correct += (predicted == labels).sum().item()

    val_loss /= len(val_loader)
    val_acc = val_correct / val_total

    print(f"Epoch [{epoch+1}/{num_epochs}], "
          f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.4f}, "
          f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}")

    scheduler.step(val_loss)

model.eval()
test_correct = 0
test_total = 0
with torch.no_grad():
    for images, labels, _ in test_loader:
        images = images.to(device)
        labels = labels.to(device)
        outputs = model(images)
        _, predicted = torch.max(outputs.data, 1)
        test_total += labels.size(0)
        test_correct += (predicted == labels).sum().item()

print(f"Test Accuracy: {test_correct / test_total:.4f}")

torch.save(model.state_dict(), "kolamnetv2.pth")

from kolamnetv2 import get_prediction_loader
predict_loader = get_prediction_loader("data/new_images")
model.eval()
predictions = []
with torch.no_grad():
    for images, _, paths in predict_loader:
        images = images.to(device)
        outputs = model(images)
        _, preds = torch.max(outputs.data, 1)
        predictions.extend(zip(paths, preds.cpu().numpy()))

if __name__ == '__main__':
    main()
        