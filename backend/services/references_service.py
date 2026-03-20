"""
Сервис для управления референсами
"""
import json
import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from backend.config import settings
from backend.models.schemas import ReferenceItem

logger = logging.getLogger("competitor_monitor.references")

REFERENCES_DIR = Path("references")
MAX_REFERENCES = 5


class ReferencesService:
    """Управление референсами"""
    
    def __init__(self):
        logger.info("=" * 50)
        logger.info("Initializing References Service")
        
        self.references_dir = REFERENCES_DIR
        self.max_items = MAX_REFERENCES
        
        # Create directories
        self.text_dir = self.references_dir / "text"
        self.image_dir = self.references_dir / "images"
        self.website_dir = self.references_dir / "websites"
        
        self._ensure_directories_exist()
        
        # Load existing references
        self.references = self._load_references()
        logger.info(f"  Total references: {len(self.references)}")
        logger.info("References Service initialized")
        logger.info("=" * 50)
    
    def _ensure_directories_exist(self):
        """Create directories if they don't exist"""
        for directory in [self.text_dir, self.image_dir, self.website_dir]:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Directory ensured: {directory}")
    
    def _load_references(self) -> List[dict]:
        """Load references from index file"""
        index_file = self.references_dir / "index.json"
        
        if not index_file.exists():
            return []
        
        try:
            content = index_file.read_text(encoding="utf-8")
            return json.loads(content)
        except (json.JSONDecodeError, FileNotFoundError) as e:
            logger.warning(f"Error loading references index: {e}")
            return []
    
    def _save_references(self):
        """Save references to index file"""
        index_file = self.references_dir / "index.json"
        index_file.write_text(
            json.dumps(self.references, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8"
        )
        logger.debug(f"Saved {len(self.references)} references to index")
    
    def _check_limit(self) -> bool:
        """Check if references limit is reached"""
        if len(self.references) >= self.max_items:
            logger.warning(f"References limit reached ({self.max_items})")
            return True
        return False
    
    def add_text_reference(self, name: str, content: str) -> ReferenceItem:
        """Add text reference"""
        logger.info("=" * 50)
        logger.info(f"Adding text reference: {name}")
        logger.info(f"  Content length: {len(content)} chars")
        
        if self._check_limit():
            raise ValueError(f"Maximum references limit ({self.max_items}) reached. Delete some references first.")
        
        # Create file
        ref_id = str(uuid.uuid4())
        file_path = self.text_dir / f"{ref_id}.txt"
        file_path.write_text(content, encoding="utf-8")
        
        # Add to index
        ref_data = {
            "id": ref_id,
            "name": name,
            "reference_type": "text",
            "file_path": str(file_path),
            "created_at": datetime.now().isoformat()
        }
        
        self.references.insert(0, ref_data)
        self._save_references()
        
        logger.info(f"  Reference added: {ref_id}")
        logger.info("=" * 50)
        
        return ReferenceItem(
            id=ref_data["id"],
            name=ref_data["name"],
            reference_type=ref_data["reference_type"],
            content=content[:200] + "..." if len(content) > 200 else content,
            created_at=datetime.fromisoformat(ref_data["created_at"])
        )
    
    def add_image_reference(self, name: str, image_base64: str) -> ReferenceItem:
        """Add image reference"""
        logger.info("=" * 50)
        logger.info(f"Adding image reference: {name}")
        logger.info(f"  Image size: {len(image_base64)} chars")
        
        if self._check_limit():
            raise ValueError(f"Maximum references limit ({self.max_items}) reached. Delete some references first.")
        
        # Create file
        ref_id = str(uuid.uuid4())
        file_path = self.image_dir / f"{ref_id}.txt"
        file_path.write_text(image_base64, encoding="utf-8")
        
        # Add to index
        ref_data = {
            "id": ref_id,
            "name": name,
            "reference_type": "image",
            "file_path": str(file_path),
            "created_at": datetime.now().isoformat()
        }
        
        self.references.insert(0, ref_data)
        self._save_references()
        
        logger.info(f"  Reference added: {ref_id}")
        logger.info("=" * 50)
        
        return ReferenceItem(
            id=ref_data["id"],
            name=ref_data["name"],
            reference_type=ref_data["reference_type"],
            content=image_base64[:100] + "...",
            created_at=datetime.fromisoformat(ref_data["created_at"])
        )
    
    def add_website_reference(self, name: str, url: str) -> ReferenceItem:
        """Add website reference"""
        logger.info("=" * 50)
        logger.info(f"Adding website reference: {name}")
        logger.info(f"  URL: {url}")
        
        if self._check_limit():
            raise ValueError(f"Maximum references limit ({self.max_items}) reached. Delete some references first.")
        
        # Create file with URL
        ref_id = str(uuid.uuid4())
        file_path = self.website_dir / f"{ref_id}.txt"
        file_path.write_text(url, encoding="utf-8")
        
        # Add to index
        ref_data = {
            "id": ref_id,
            "name": name,
            "reference_type": "website",
            "file_path": str(file_path),
            "url": url,
            "created_at": datetime.now().isoformat()
        }
        
        self.references.insert(0, ref_data)
        self._save_references()
        
        logger.info(f"  Reference added: {ref_id}")
        logger.info("=" * 50)
        
        return ReferenceItem(
            id=ref_data["id"],
            name=ref_data["name"],
            reference_type=ref_data["reference_type"],
            url=url,
            created_at=datetime.fromisoformat(ref_data["created_at"])
        )
    
    def get_references(self) -> List[ReferenceItem]:
        """Get all references"""
        logger.info("Getting all references")
        logger.info(f"  Total: {len(self.references)}")
        
        result = []
        for ref in self.references:
            file_path = Path(ref["file_path"])
            content = None
            url = None
            
            if ref["reference_type"] == "text" and file_path.exists():
                content = file_path.read_text(encoding="utf-8")
            elif ref["reference_type"] == "image" and file_path.exists():
                content = file_path.read_text(encoding="utf-8")
            elif ref["reference_type"] == "website":
                url = ref.get("url", "")
            
            result.append(ReferenceItem(
                id=ref["id"],
                name=ref["name"],
                reference_type=ref["reference_type"],
                content=content,
                url=url,
                created_at=datetime.fromisoformat(ref["created_at"])
            ))
        
        return result
    
    def get_reference_by_id(self, ref_id: str) -> Optional[ReferenceItem]:
        """Get reference by ID"""
        for ref in self.references:
            if ref["id"] == ref_id:
                file_path = Path(ref["file_path"])
                content = None
                url = None
                
                if ref["reference_type"] in ["text", "image"] and file_path.exists():
                    content = file_path.read_text(encoding="utf-8")
                elif ref["reference_type"] == "website":
                    url = ref.get("url", "")
                
                return ReferenceItem(
                    id=ref["id"],
                    name=ref["name"],
                    reference_type=ref["reference_type"],
                    content=content,
                    url=url,
                    created_at=datetime.fromisoformat(ref["created_at"])
                )
        
        return None
    
    def get_references_by_ids(self, ref_ids: List[str]) -> List[ReferenceItem]:
        """Get multiple references by IDs"""
        result = []
        for ref_id in ref_ids:
            ref = self.get_reference_by_id(ref_id)
            if ref:
                result.append(ref)
        return result
    
    def delete_reference(self, ref_id: str) -> bool:
        """Delete reference by ID"""
        logger.info("=" * 50)
        logger.info(f"Deleting reference: {ref_id}")
        
        for i, ref in enumerate(self.references):
            if ref["id"] == ref_id:
                # Delete file
                file_path = Path(ref["file_path"])
                if file_path.exists():
                    file_path.unlink()
                    logger.info(f"  File deleted: {file_path}")
                
                # Remove from list
                del self.references[i]
                self._save_references()
                
                logger.info(f"  Reference deleted: {ref_id}")
                logger.info("=" * 50)
                return True
        
        logger.warning(f"  Reference not found: {ref_id}")
        logger.info("=" * 50)
        return False


# Global instance
logger.info("Creating global ReferencesService instance...")
references_service = ReferencesService()