import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image
import numpy as np
import os
import json

# Import from the same file
from kolamnetv2 import KolamNetV2

class KolamClassifier:
    def __init__(self, model_path='best_model.pth'):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = KolamNetV2(num_classes=13)
        
        # Load trained weights
        checkpoint = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model = self.model.to(self.device)
        self.model.eval()
        
        # Class names
        self.classes = [
            'Butterfly', 'Cow', 'Creeper', 'Fish', 'Footprint', 
            'Geometric', 'Kamal', 'Kurma', 'Loop', 'Naga', 
            'Parrot', 'Peacock', 'Tulsi'
        ]
        
        # Image transformation
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
    
    def predict(self, image_path):
        # Load and preprocess image
        image = Image.open(image_path).convert('RGB')
        image = self.transform(image).unsqueeze(0).to(self.device)
        
        # Make prediction
        with torch.no_grad():
            outputs = self.model(image)
            probabilities = torch.softmax(outputs, dim=1)
            confidence, predicted = torch.max(probabilities, 1)
        
        # Get results
        class_idx = predicted.item()
        class_name = self.classes[class_idx]
        confidence = confidence.item()
        
        # Get all probabilities
        all_probs = probabilities.squeeze().cpu().numpy()
        results = {self.classes[i]: float(all_probs[i]) for i in range(len(self.classes))}
        
        return {
            'class': class_name,
            'confidence': confidence,
            'all_probabilities': results
        }

def main():
    classifier = KolamClassifier()
    
    # Example prediction
    image_path = 'test_image.jpg'  # Replace with your image path
    if os.path.exists(image_path):
        result = classifier.predict(image_path)
        
        print(f"Predicted class: {result['class']}")
        print(f"Confidence: {result['confidence']:.4f}")
        print("\nAll probabilities:")
        for class_name, prob in result['all_probabilities'].items():
            print(f"{class_name}: {prob:.4f}")
    else:
        print(f"Image not found: {image_path}")
        print("Please provide a valid image path.")

if __name__ == '__main__':
    main()