import json
import os
from typing import List, Set

class CollectionManager:
    def __init__(self, collection_file: str = "data/user_collection.json"):
        self.collection_file = collection_file
        self.collection: Set[int] = set()
        self._ensure_collection_file()
        self.load_collection()
    
    def _ensure_collection_file(self):
        """Ensure the collection file and directory exist"""
        dir_path = os.path.dirname(self.collection_file)
        if dir_path:  # Only create directory if path has a directory component
            os.makedirs(dir_path, exist_ok=True)
        if not os.path.exists(self.collection_file):
            self.save_collection()
    
    def load_collection(self) -> Set[int]:
        """Load user collection from JSON file"""
        try:
            if os.path.exists(self.collection_file):
                with open(self.collection_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.collection = set(data.get('perfume_ids', []))
            else:
                self.collection = set()
        except (json.JSONDecodeError, FileNotFoundError):
            self.collection = set()
        return self.collection
    
    def save_collection(self):
        """Save user collection to JSON file"""
        data = {'perfume_ids': list(self.collection)}
        with open(self.collection_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    def add_perfume(self, perfume_id: int) -> bool:
        """Add perfume to collection"""
        self.collection.add(perfume_id)
        self.save_collection()
        return True
    
    def remove_perfume(self, perfume_id: int) -> bool:
        """Remove perfume from collection"""
        if perfume_id in self.collection:
            self.collection.remove(perfume_id)
            self.save_collection()
            return True
        return False
    
    def get_collection(self) -> List[int]:
        """Get list of perfume IDs in collection"""
        return list(self.collection)
    
    def is_in_collection(self, perfume_id: int) -> bool:
        """Check if perfume is in collection"""
        return perfume_id in self.collection
    
    def filter_by_collection(self, perfume_list: List[dict]) -> List[dict]:
        """Filter perfume list to only include items in collection"""
        return [p for p in perfume_list if p.get('id') in self.collection]
