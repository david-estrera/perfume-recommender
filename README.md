# Perfume Recommender

A modern web application for discovering perfumes based on your favorite scents, similar fragrances, or your outfit of the day (OOTD) via AI-powered image analysis.

## Features

- **Text-based Recommendations**: Describe your favorite scent notes and get personalized perfume recommendations
- **Find Similar Fragrances**: Select a perfume you love and discover similar fragrances based on accord and note matching
- **AI Outfit Analysis**: Upload your outfit photo and get recommendations using CLIP zero-shot classification for occasion inference
- **Collection Management**: Build and manage your personal perfume collection
- **Smart Filtering**: Filter recommendations to show only perfumes from your collection
- **Perfume Images**: Automatic image fetching from Fragrantica

## Screenshots

The app features three main tabs:
- **By Favorite Scent**: Search by notes/accords or find similar fragrances
- **By Outfit (OOTD)**: Upload outfit images for AI-powered occasion detection
- **My Collection**: Manage your personal fragrance collection

## Tech Stack

### Backend
- **FastAPI** - Modern Python web framework
- **CLIP (OpenAI)** - Zero-shot image classification for occasion inference
- **Transformers** - Hugging Face library for AI models
- **Pandas** - Data processing
- **Cloudscraper** - Web scraping with Cloudflare bypass

### Frontend
- **Vanilla JavaScript** - No framework dependencies
- **Modern CSS** - Responsive design with CSS variables

## Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- ~2GB disk space (for AI models)

### Quick Start

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/perfume-recommender.git
cd perfume-recommender
```

2. **Create a virtual environment** (recommended):
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

3. **Install dependencies**:
```bash
cd backend
pip install -r requirements.txt
```

4. **Ensure dataset is present**:
   - Place `fra_cleaned.csv` in the `data/` folder

5. **Start the backend server**:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

6. **Open the frontend**:
   - Open `frontend/index.html` in your browser
   - Or serve it with: `python -m http.server 3000` (in the frontend directory)

## Usage

### Find by Scent Description
1. Go to "By Favorite Scent" tab
2. Enter scent keywords (e.g., "woody vanilla", "fresh citrus", "floral rose")
3. Click "Find Recommendations"

### Find Similar Fragrances
1. Go to "By Favorite Scent" tab
2. Use the search dropdown to find and select a specific perfume
3. Click "Find Recommendations" to see similar fragrances

### Find by Outfit
1. Go to "By Outfit (OOTD)" tab
2. Upload a photo of your outfit
3. The AI will detect the occasion (casual, formal, romantic, etc.)
4. Get perfume recommendations matching the detected occasion

### Manage Collection
1. Click the **+** button on any perfume card to add to collection
2. Go to "My Collection" tab to view saved perfumes
3. Use the search bar to add more fragrances
4. Check "Show only from my collection" to filter recommendations

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/recommend/text` | POST | Get recommendations by scent description |
| `/recommend/similar/{id}` | GET | Find similar fragrances |
| `/recommend/image` | POST | Get recommendations by outfit image |
| `/perfumes` | GET | List all perfumes (with search) |
| `/perfumes/{id}` | GET | Get perfume details |
| `/perfumes/{id}/refresh-image` | POST | Fetch perfume image from web |
| `/collection` | GET | Get user's collection |
| `/collection` | POST | Add perfume to collection |
| `/collection/{id}` | DELETE | Remove from collection |

## Deployment

### Deploy Backend (Render, Railway, or VPS)

1. **Environment Variables** (if needed):
```
PORT=8000
```

2. **Procfile** (for Render/Heroku):
```
web: cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```

3. **Deploy to Render**:
   - Connect your GitHub repo
   - **Root Directory**: `backend`
   - **Build Command**: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu && pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type**: Use at least **Starter ($7/month)** - Free tier (512MB) is insufficient for CLIP model
   - **Note**: CLIP model loads lazily (only when image analysis is needed) to save memory

### Deploy Frontend (GitHub Pages, Netlify, Vercel)

1. Update `API_BASE_URL` in `frontend/app.js`:
```javascript
const API_BASE_URL = 'https://your-backend-url.com';
```

2. **GitHub Pages**:
   - Go to repo Settings → Pages
   - Set source to `main` branch, `/frontend` folder

3. **Netlify/Vercel**:
   - Connect repo and set publish directory to `frontend`

### Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY data/ ./data/

WORKDIR /app/backend
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t perfume-recommender .
docker run -p 8000:8000 perfume-recommender
```

## Project Structure

```
perfume-recommender/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── recommender.py       # Recommendation logic
│   ├── data_loader.py       # CSV data loading & image fetching
│   ├── image_analyzer.py    # CLIP-based occasion inference
│   ├── collection_manager.py # User collection management
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── index.html           # Main HTML
│   ├── app.js               # JavaScript application
│   └── styles.css           # Styling
├── data/
│   ├── fra_cleaned.csv      # Perfume dataset
│   └── user_collection.json # User's saved perfumes
└── README.md
```

## Occasion-to-Scent Mapping

The AI maps detected occasions to scent profiles:

| Occasion | Recommended Accords |
|----------|---------------------|
| Casual | Fresh, Citrus, Aquatic, Clean |
| Formal/Business | Woody, Aromatic, Leather, Amber |
| Romantic/Date | Floral, Rose, Vanilla, Musk |
| Party/Night Out | Sweet, Gourmand, Spicy, Oud |
| Outdoor/Sport | Fresh, Green, Citrus, Ozonic |
| Beach/Summer | Aquatic, Coconut, Citrus, Solar |

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -m "Add feature"`
4. Push to branch: `git push origin feature-name`
5. Open a Pull Request

## License

This project is for personal and educational use.

## Acknowledgments

- Perfume data sourced from Fragrantica
- AI models from Hugging Face (CLIP)
