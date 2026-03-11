import torch
from kolamnetv2 import KolamNetV2, get_data_loaders_single_folder

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Load the saved best model
model = KolamNetV2(num_classes=13)
checkpoint = torch.load('best_model.pth')
model.load_state_dict(checkpoint['model_state_dict'])

model.to(device)
model.eval()

# Get the test data loader
_, _, test_loader = get_data_loaders_single_folder('data/raw')

correct = 0
total = 0

with torch.no_grad():
    for images, labels, _ in test_loader:
        images = images.to(device)
        labels = labels.to(device)
        outputs = model(images)
        _, predicted = torch.max(outputs, 1)
        total += labels.size(0)
        correct += (predicted == labels).sum().item()

accuracy = 100 * correct / total
print(f"Test Accuracy: {accuracy:.2f}%")
