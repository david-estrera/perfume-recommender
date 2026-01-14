from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
import os
from PIL import Image
import io

from data_loader import DataLoader
from recommender import Recommender
from collection_manager import CollectionManager

app = FastAPI(title="Perfume Recommender API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "fra_cleaned.csv")
COLLECTION_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "user_collection.json")

data_loader = DataLoader(DATA_PATH)
data_loader.load_data()

recommender = Recommender(data_loader)
collection_manager = CollectionManager(COLLECTION_PATH)

# Request models
class TextRecommendationRequest(BaseModel):
    query: str
    limit: Optional[int] = 10
    filter_collection: Optional[bool] = False

class ImageRecommendationRequest(BaseModel):
    limit: Optional[int] = 10
    filter_collection: Optional[bool] = False

# Endpoints
@app.get("/")
async def root():
    return {"message": "Perfume Recommender API", "total_perfumes": len(data_loader.get_all_perfumes())}

@app.post("/recommend/text")
async def recommend_by_text(request: TextRecommendationRequest):
    """Get recommendations based on text query"""
    try:
        collection_ids = None
        if request.filter_collection:
            collection_ids = collection_manager.get_collection()
        
        recommendations = recommender.recommend_by_text(
            query=request.query,
            limit=request.limit,
            filter_collection=request.filter_collection,
            collection_ids=collection_ids
        )
        
        # Add collection status to each recommendation
        for rec in recommendations:
            rec['in_collection'] = collection_manager.is_in_collection(rec['id'])
        
        return {"recommendations": recommendations, "count": len(recommendations)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/recommend/image")
async def recommend_by_image(
    file: UploadFile = File(...),
    limit: int = Form(10),
    filter_collection: str = Form("false")
):
    """Get recommendations based on uploaded image"""
    try:
        # Convert filter_collection string to boolean
        filter_collection_bool = filter_collection.lower() == 'true'
        
        # Read image file
        image_data = await file.read()
        image = Image.open(io.BytesIO(image_data))
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        collection_ids = None
        if filter_collection_bool:
            collection_ids = collection_manager.get_collection()
        
        recommendations, occasion_info = recommender.recommend_by_image(
            image=image,
            limit=limit,
            filter_collection=filter_collection_bool,
            collection_ids=collection_ids
        )
        
        # Add collection status to each recommendation
        for rec in recommendations:
            rec['in_collection'] = collection_manager.is_in_collection(rec['id'])
        
        response = {
            "recommendations": recommendations,
            "count": len(recommendations)
        }
        
        # Add occasion information if available
        if occasion_info:
            response["occasion"] = occasion_info.get('occasion')
            response["occasion_confidence"] = occasion_info.get('confidence')
            response["occasion_probabilities"] = occasion_info.get('probabilities', {})
        
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/recommend/similar/{perfume_id}")
async def recommend_similar(perfume_id: int, limit: int = 5, filter_collection: bool = False):
    """Get similar perfumes based on a source perfume"""
    try:
        collection_ids = None
        if filter_collection:
            collection_ids = collection_manager.get_collection()
        
        recommendations = recommender.recommend_similar(
            perfume_id=perfume_id,
            limit=limit,
            filter_collection=filter_collection,
            collection_ids=collection_ids
        )
        
        # Add collection status to each recommendation
        for rec in recommendations:
            rec['in_collection'] = collection_manager.is_in_collection(rec['id'])
        
        # Get source perfume info
        source_perfume = data_loader.get_perfume_by_id(perfume_id)
        
        return {
            "recommendations": recommendations,
            "count": len(recommendations),
            "source_perfume": {
                "id": source_perfume['id'],
                "name": source_perfume['name'],
                "brand": source_perfume['brand']
            } if source_perfume else None
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/perfumes")
async def get_perfumes(search: Optional[str] = Query(None, description="Search perfumes by name or brand")):
    """Get all available perfumes, optionally filtered by search query"""
    try:
        all_perfumes = data_loader.get_all_perfumes()
        
        # Filter by search query if provided
        if search:
            search_lower = search.lower()
            filtered_perfumes = []
            for perfume in all_perfumes:
                # Search in both formatted and raw names for better matching
                name_match = (search_lower in perfume.get('name', '').lower() or 
                             search_lower in perfume.get('name_raw', '').lower())
                brand_match = (search_lower in perfume.get('brand', '').lower() or 
                              search_lower in perfume.get('brand_raw', '').lower())
                
                if name_match or brand_match:
                    filtered_perfumes.append({
                        'id': perfume['id'],
                        'name': perfume['name'],
                        'brand': perfume['brand']
                    })
            return {"perfumes": filtered_perfumes, "count": len(filtered_perfumes)}
        else:
            # Return simplified list for dropdown
            simplified_perfumes = [
                {
                    'id': perfume['id'],
                    'name': perfume['name'],
                    'brand': perfume['brand']
                }
                for perfume in all_perfumes
            ]
            return {"perfumes": simplified_perfumes, "count": len(simplified_perfumes)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/perfumes/{perfume_id}")
async def get_perfume(perfume_id: int):
    """Get perfume details by ID"""
    perfume = data_loader.get_perfume_by_id(perfume_id)
    if not perfume:
        raise HTTPException(status_code=404, detail="Perfume not found")
    
    perfume['in_collection'] = collection_manager.is_in_collection(perfume_id)
    return perfume

@app.post("/perfumes/{perfume_id}/refresh-image")
async def refresh_perfume_image(perfume_id: int):
    """Fetch and update the image URL for a perfume from Google Images search"""
    try:
        image_url = data_loader.refresh_perfume_image(perfume_id)
        if image_url:
            return {"message": "Image URL updated", "perfume_id": perfume_id, "image_url": image_url}
        else:
            return {"message": "Could not fetch image URL", "perfume_id": perfume_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/collection")
async def get_collection():
    """Get user's perfume collection"""
    collection_ids = collection_manager.get_collection()
    perfumes = data_loader.get_perfumes_by_ids(collection_ids)
    return {"perfumes": perfumes, "count": len(perfumes)}

class AddToCollectionRequest(BaseModel):
    perfume_id: int

@app.post("/collection")
async def add_to_collection(request: AddToCollectionRequest):
    """Add perfume to collection"""
    perfume = data_loader.get_perfume_by_id(request.perfume_id)
    if not perfume:
        raise HTTPException(status_code=404, detail="Perfume not found")
    
    collection_manager.add_perfume(request.perfume_id)
    return {"message": "Perfume added to collection", "perfume_id": request.perfume_id}

@app.delete("/collection/{perfume_id}")
async def remove_from_collection(perfume_id: int):
    """Remove perfume from collection"""
    success = collection_manager.remove_perfume(perfume_id)
    if not success:
        raise HTTPException(status_code=404, detail="Perfume not found in collection")
    
    return {"message": "Perfume removed from collection", "perfume_id": perfume_id}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
