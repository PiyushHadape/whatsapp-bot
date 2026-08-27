from typing import Optional, Any, Dict, List
from sqlalchemy.orm import Session
from datetime import datetime
import json

from ..models.conversation import UserMemory


class MemoryService:
    def get_memory(self, db: Session, user_id: int, bot_type: str, key: str) -> Optional[Any]:
        """Get a specific memory value"""
        memory = db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.bot_type == bot_type,
            UserMemory.memory_key == key
        ).first()
        
        return memory.memory_value if memory else None
    
    def set_memory(self, db: Session, user_id: int, bot_type: str, key: str, value: Any):
        """Set a memory value"""
        memory = db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.bot_type == bot_type,
            UserMemory.memory_key == key
        ).first()
        
        if memory:
            memory.memory_value = value
            memory.updated_at = datetime.utcnow()
        else:
            memory = UserMemory(
                user_id=user_id,
                bot_type=bot_type,
                memory_key=key,
                memory_value=value,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(memory)
        
        db.commit()
    
    def delete_memory(self, db: Session, user_id: int, bot_type: str, key: str) -> bool:
        """Delete a specific memory"""
        memory = db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.bot_type == bot_type,
            UserMemory.memory_key == key
        ).first()
        
        if memory:
            db.delete(memory)
            db.commit()
            return True
        return False
    
    def get_all_memories(self, db: Session, user_id: int, bot_type: str) -> Dict[str, Any]:
        """Get all memories for a user-bot combination"""
        memories = db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.bot_type == bot_type
        ).all()
        
        return {m.memory_key: m.memory_value for m in memories}
    
    def clear_memories(self, db: Session, user_id: int, bot_type: str):
        """Clear all memories for a user-bot combination"""
        db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.bot_type == bot_type
        ).delete()
        db.commit()
    
    # Convenience methods for common memory operations
    def remember_preference(self, db: Session, user_id: int, bot_type: str, 
                           preference_type: str, value: Any):
        """Remember a user preference"""
        key = f"preference_{preference_type}"
        self.set_memory(db, user_id, bot_type, key, value)
    
    def get_preference(self, db: Session, user_id: int, bot_type: str, 
                      preference_type: str) -> Optional[Any]:
        """Get a user preference"""
        key = f"preference_{preference_type}"
        return self.get_memory(db, user_id, bot_type, key)
    
    def add_to_history(self, db: Session, user_id: int, bot_type: str, 
                      history_type: str, item: Any, max_items: int = 10):
        """Add an item to a history list"""
        key = f"history_{history_type}"
        history = self.get_memory(db, user_id, bot_type, key) or []
        
        # Ensure it's a list
        if not isinstance(history, list):
            history = []
        
        # Add new item
        history.append(item)
        
        # Keep only recent items
        if len(history) > max_items:
            history = history[-max_items:]
        
        self.set_memory(db, user_id, bot_type, key, history)
    
    def get_history(self, db: Session, user_id: int, bot_type: str, 
                   history_type: str) -> List[Any]:
        """Get history list"""
        key = f"history_{history_type}"
        return self.get_memory(db, user_id, bot_type, key) or []


# Singleton
_memory_service = None

def get_memory_service() -> MemoryService:
    global _memory_service
    if _memory_service is None:
        _memory_service = MemoryService()
    return _memory_service
