import numpy as np
from PIL import Image
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
from typing import List, Dict, Tuple, Optional, Any
import torch
try:
    from transformers import CLIPProcessor, CLIPModel
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False

class ImageAnalyzer:
    def __init__(self):
        # Color to scent mapping
        self.color_to_accords = {
            'dark': ['woody', 'amber', 'leather', 'oud', 'warm spicy'],
            'bright': ['citrus', 'fresh', 'fruity', 'aromatic'],
            'pastel': ['floral', 'sweet', 'white floral', 'powdery'],
            'neutral': ['clean', 'musky', 'soapy', 'fresh'],
            'rich': ['warm spicy', 'rose', 'vanilla', 'amber', 'sweet'],
            'cool': ['aquatic', 'fresh', 'ozonic', 'marine']
        }
        
        # Style to scent mapping
        self.style_to_accords = {
            'formal': ['powdery', 'white floral', 'woody'],
            'casual': ['fresh', 'citrus', 'clean'],
            'edgy': ['leather', 'oud', 'warm spicy'],
            'romantic': ['floral', 'rose', 'sweet']
        }
        
        # Occasion to scent mapping
        self.occasion_to_accords = {
            'work': ['clean', 'fresh', 'woody', 'powdery', 'white floral'],
            'casual': ['fresh', 'citrus', 'clean', 'fruity'],
            'formal': ['powdery', 'white floral', 'woody', 'amber'],
            'date': ['floral', 'rose', 'sweet', 'vanilla', 'warm spicy'],
            'party': ['fruity', 'sweet', 'warm spicy', 'amber', 'aromatic']
        }
        
        # Initialize CLIP model lazily (only when needed)
        self.clip_available = False
        self.clip_model = None
        self.clip_processor = None
        self._clip_loaded = False
    
    def extract_dominant_colors(self, image: Image.Image, k: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from image using K-means clustering"""
        # Convert PIL image to numpy array
        img_array = np.array(image)
        
        # Reshape to list of pixels
        pixels = img_array.reshape(-1, 3)
        
        if CV2_AVAILABLE:
            # Convert to float32 for K-means
            pixels = np.float32(pixels)
            
            # Apply K-means clustering
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
            _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # Convert back to uint8
            centers = np.uint8(centers)
            
            # Get color frequencies
            unique, counts = np.unique(labels, return_counts=True)
            color_freq = list(zip(centers[unique], counts))
            color_freq.sort(key=lambda x: x[1], reverse=True)
            
            return [tuple(color) for color, _ in color_freq]
        else:
            # Fallback: simple color extraction using sampling
            # Sample pixels and get most common colors
            if len(pixels) == 0:
                return [(128, 128, 128)] * k  # Return gray if no pixels
            
            sample_size = min(1000, len(pixels))
            if sample_size < k:
                # If image is very small, just use all pixels
                sampled = pixels
            else:
                indices = np.random.choice(len(pixels), sample_size, replace=False)
                sampled = pixels[indices]
            
            # Simple approach: get average colors from different regions
            colors = []
            region_size = max(1, len(sampled) // k)
            for i in range(k):
                start = i * region_size
                end = (i + 1) * region_size if i < k - 1 else len(sampled)
                if start < len(sampled):
                    region = sampled[start:end]
                    avg_color = tuple(map(int, region.mean(axis=0)))
                    colors.append(avg_color)
            
            # Fill remaining if needed
            while len(colors) < k:
                colors.append(colors[-1] if colors else (128, 128, 128))
            
            return colors[:k]
    
    def classify_color_category(self, rgb: Tuple[int, int, int]) -> str:
        """Classify color into category"""
        r, g, b = rgb
        
        # Calculate brightness
        brightness = (r + g + b) / 3
        
        # Calculate saturation
        max_val = max(r, g, b)
        min_val = min(r, g, b)
        saturation = (max_val - min_val) / max_val if max_val > 0 else 0
        
        # Classify
        if brightness < 85:
            return 'dark'
        elif brightness > 200:
            if saturation < 0.3:
                return 'neutral'
            else:
                return 'bright'
        elif saturation < 0.2:
            return 'neutral'
        elif r > 150 and g < 100 and b < 100:  # Red tones
            return 'rich'
        elif r < 100 and g > 150 and b < 100:  # Green tones
            return 'rich'
        elif r > 200 and g > 150 and b < 100:  # Yellow/Orange
            return 'bright'
        elif b > 150 and r < 100 and g < 150:  # Blue tones
            return 'cool'
        elif r > 150 and g > 100 and b > 150:  # Pastel tones
            return 'pastel'
        else:
            return 'neutral'
    
    def analyze_style(self, colors: List[Tuple[int, int, int]]) -> str:
        """Analyze style based on color palette"""
        if not colors:
            return 'casual'
        
        categories = [self.classify_color_category(c) for c in colors[:3]]
        
        # Count category frequencies
        category_counts = {}
        for cat in categories:
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        # Determine dominant style
        if category_counts.get('dark', 0) >= 2:
            return 'edgy'
        elif category_counts.get('pastel', 0) >= 2:
            return 'romantic'
        elif category_counts.get('neutral', 0) >= 2:
            return 'formal'
        else:
            return 'casual'
    
    def _load_clip_model(self):
        """Lazily load CLIP model only when needed"""
        if self._clip_loaded:
            return
        
        if not CLIP_AVAILABLE:
            self.clip_available = False
            return
        
        try:
            print("Loading CLIP model (lazy loading)...")
            # Use CPU to save memory
            self.clip_model = CLIPModel.from_pretrained(
                "openai/clip-vit-base-patch32",
                torch_dtype=torch.float32
            )
            # Move to CPU explicitly to save memory
            self.clip_model = self.clip_model.to('cpu')
            self.clip_model.eval()
            
            self.clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
            self.clip_available = True
            self._clip_loaded = True
            print("CLIP model loaded successfully")
        except Exception as e:
            print(f"Failed to load CLIP model: {e}")
            print("Falling back to rule-based occasion inference")
            self.clip_available = False
            self._clip_loaded = True  # Mark as attempted to avoid retrying
    
    def infer_occasion_clip(self, image: Image.Image) -> Optional[Dict[str, Any]]:
        """Infer occasion using CLIP zero-shot classification"""
        # Load model lazily if not already loaded
        if not self._clip_loaded:
            self._load_clip_model()
        
        if not self.clip_available:
            return None
        
        try:
            # Define text prompts for each occasion
            text_prompts = [
                "A photo of business attire",
                "A photo of casual clothes",
                "A photo of formal attire",
                "A photo of date night outfit",
                "A photo of party clothes"
            ]
            occasion_names = ["work", "casual", "formal", "date", "party"]
            
            # Preprocess image and text
            inputs = self.clip_processor(
                text=text_prompts,
                images=image,
                return_tensors="pt",
                padding=True
            )
            
            # Run CLIP model
            with torch.no_grad():
                outputs = self.clip_model(**inputs)
                logits_per_image = outputs.logits_per_image
            
            # Convert logits to probabilities using softmax
            probs = torch.nn.functional.softmax(logits_per_image, dim=-1)
            probs_list = probs[0].tolist()
            
            # Get top occasion
            max_prob_idx = probs_list.index(max(probs_list))
            top_occasion = occasion_names[max_prob_idx]
            confidence = probs_list[max_prob_idx]
            
            # Return top occasion with confidence and all probabilities
            return {
                'occasion': top_occasion,
                'confidence': float(confidence),
                'probabilities': {
                    name: float(prob) for name, prob in zip(occasion_names, probs_list)
                }
            }
        except Exception as e:
            print(f"Error in CLIP occasion inference: {e}")
            return None
    
    def map_to_accords(self, image: Image.Image) -> Tuple[List[str], Optional[Dict[str, Any]]]:
        """Map image to scent accords and infer occasion"""
        # Extract dominant colors
        colors = self.extract_dominant_colors(image)
        
        # Analyze style
        style = self.analyze_style(colors)
        
        # Get accords from color categories
        color_accords = set()
        for color in colors[:3]:  # Top 3 colors
            category = self.classify_color_category(color)
            color_accords.update(self.color_to_accords.get(category, []))
        
        # Get accords from style
        style_accords = set(self.style_to_accords.get(style, []))
        
        # Try to infer occasion using CLIP
        occasion_info = self.infer_occasion_clip(image)
        
        # Get accords from occasion if available
        occasion_accords = set()
        if occasion_info:
            occasion = occasion_info.get('occasion')
            if occasion:
                occasion_accords.update(self.occasion_to_accords.get(occasion, []))
        
        # Combine all accords
        all_accords = list(color_accords.union(style_accords).union(occasion_accords))
        
        return all_accords[:5], occasion_info  # Return top 5 accords and occasion info
