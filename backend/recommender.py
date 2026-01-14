from typing import List, Dict, Any, Tuple, Optional
from data_loader import DataLoader
from image_analyzer import ImageAnalyzer
from PIL import Image

class Recommender:
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader
        self.image_analyzer = ImageAnalyzer()
    
    def recommend_by_text(self, query: str, limit: int = 10, filter_collection: bool = False, collection_ids: List[int] = None) -> List[Dict[str, Any]]:
        """Recommend perfumes based on text query"""
        query_lower = query.lower().strip()
        
        if not query_lower:
            return []
        
        # Score each perfume
        scored_perfumes = []
        
        for perfume in self.data_loader.get_all_perfumes():
            score = 0
            
            # Exact name match (check both formatted and raw)
            name_raw = perfume.get('name_raw', perfume.get('name', '')).lower()
            name_formatted = perfume.get('name', '').lower()
            if query_lower in name_formatted or query_lower in name_raw:
                score += 10
            
            # Brand match (check both formatted and raw)
            brand_raw = perfume.get('brand_raw', perfume.get('brand', '')).lower()
            brand_formatted = perfume.get('brand', '').lower()
            if query_lower in brand_formatted or query_lower in brand_raw:
                score += 8
            
            # Accord matches
            for accord in perfume['accords']:
                if query_lower in accord.lower():
                    score += 5
                # Partial match
                if any(word in accord.lower() for word in query_lower.split() if len(word) > 3):
                    score += 2
            
            # Notes matches
            notes_text = f"{perfume['top_notes']} {perfume['middle_notes']} {perfume['base_notes']}".lower()
            if query_lower in notes_text:
                score += 3
            # Partial matches in notes
            for word in query_lower.split():
                if len(word) > 3 and word in notes_text:
                    score += 1
            
            # Searchable text match
            if query_lower in perfume['searchable_text']:
                score += 1
            
            if score > 0:
                perfume_copy = perfume.copy()
                perfume_copy['match_score'] = score
                scored_perfumes.append(perfume_copy)
        
        # Sort by score
        scored_perfumes.sort(key=lambda x: x['match_score'], reverse=True)
        
        # Filter by collection if requested
        if filter_collection and collection_ids:
            collection_set = set(int(cid) for cid in collection_ids)
            scored_perfumes = [p for p in scored_perfumes if int(p['id']) in collection_set]
        
        return scored_perfumes[:limit]
    
    def recommend_similar(self, perfume_id: int, limit: int = 5, filter_collection: bool = False, collection_ids: List[int] = None) -> List[Dict[str, Any]]:
        """Recommend similar perfumes based on a source perfume's accords and notes"""
        source_perfume = self.data_loader.get_perfume_by_id(perfume_id)
        if not source_perfume:
            return []
        
        source_accords = set(a.lower() for a in source_perfume.get('accords', []))
        source_notes = set()
        for note_type in ['top_notes', 'middle_notes', 'base_notes']:
            notes = source_perfume.get(note_type, '')
            if notes:
                source_notes.update(n.strip().lower() for n in notes.split(',') if n.strip())
        
        # Score each perfume
        scored_perfumes = []
        
        for perfume in self.data_loader.get_all_perfumes():
            # Skip the source perfume
            if perfume['id'] == perfume_id:
                continue
            
            score = 0
            matched_accords = []
            matched_notes = []
            
            # Accord matching (most important)
            perfume_accords = set(a.lower() for a in perfume.get('accords', []))
            common_accords = source_accords & perfume_accords
            score += len(common_accords) * 5
            matched_accords = list(common_accords)
            
            # Notes matching
            perfume_notes = set()
            for note_type in ['top_notes', 'middle_notes', 'base_notes']:
                notes = perfume.get(note_type, '')
                if notes:
                    perfume_notes.update(n.strip().lower() for n in notes.split(',') if n.strip())
            
            common_notes = source_notes & perfume_notes
            score += len(common_notes) * 2
            matched_notes = list(common_notes)[:5]  # Limit matched notes for display
            
            # Bonus for same brand
            if perfume.get('brand', '').lower() == source_perfume.get('brand', '').lower():
                score += 3
            
            # Bonus for same gender
            if perfume.get('gender', '').lower() == source_perfume.get('gender', '').lower():
                score += 1
            
            perfume_copy = perfume.copy()
            perfume_copy['match_score'] = score
            perfume_copy['matched_accords'] = matched_accords
            perfume_copy['matched_notes'] = matched_notes
            scored_perfumes.append(perfume_copy)
        
        # Sort by score (descending)
        scored_perfumes.sort(key=lambda x: x['match_score'], reverse=True)
        
        # Filter by collection if requested
        if filter_collection and collection_ids:
            collection_set = set(int(cid) for cid in collection_ids)
            scored_perfumes = [p for p in scored_perfumes if int(p['id']) in collection_set]
        
        # Always return top results
        return scored_perfumes[:limit]
    
    def recommend_by_image(self, image: Image.Image, limit: int = 10, filter_collection: bool = False, collection_ids: List[int] = None) -> Tuple[List[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """Recommend perfumes based on image analysis"""
        # Map image to accords and get occasion info
        target_accords, occasion_info = self.image_analyzer.map_to_accords(image)
        
        if not target_accords:
            return [], occasion_info
        
        # Score each perfume
        scored_perfumes = []
        
        for perfume in self.data_loader.get_all_perfumes():
            score = 0
            
            # Match accords
            perfume_accords = [a.lower() for a in perfume['accords']]
            target_accords_lower = [a.lower() for a in target_accords]
            
            # Exact accord matches
            for target_accord in target_accords_lower:
                if target_accord in perfume_accords:
                    score += 5
                # Partial matches
                for perfume_accord in perfume_accords:
                    if target_accord in perfume_accord or perfume_accord in target_accord:
                        score += 2
            
            if score > 0:
                perfume_copy = perfume.copy()
                perfume_copy['match_score'] = score
                perfume_copy['matched_accords'] = [a for a in target_accords_lower if any(a in pa or pa in a for pa in perfume_accords)]
                scored_perfumes.append(perfume_copy)
        
        # Sort by score
        scored_perfumes.sort(key=lambda x: x['match_score'], reverse=True)
        
        # Filter by collection if requested
        if filter_collection and collection_ids:
            collection_set = set(int(cid) for cid in collection_ids)
            scored_perfumes = [p for p in scored_perfumes if int(p['id']) in collection_set]
        
        return scored_perfumes[:limit], occasion_info
