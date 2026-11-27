import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class UserStorageConfig:
    """Configuration for user-specific storage"""
    user_id: str
    session_id: Optional[str] = None
    storage_base: str = "user_storage"
    enable_session_storage: bool = True
    cleanup_old_sessions: bool = True
    max_session_age_hours: int = 24

@dataclass
class StoragePath:
    """Storage path information"""
    user_dir: str
    session_dir: str
    upload_dir: str
    output_dir: str
    temp_dir: str
    cache_dir: str

class UserStorageService:
    """Service for managing user-specific storage directories"""
    
    def __init__(self, config: UserStorageConfig):
        self.config = config
        self.storage_paths = self._create_storage_paths()
        self._ensure_directories()
    
    def _create_storage_paths(self) -> StoragePath:
        """Create storage paths for the user"""
        # Create user-specific base directory
        user_base = os.path.join(self.config.storage_base, f"user_{self.config.user_id}")
        
        # Create session-specific directory if enabled
        if self.config.enable_session_storage and self.config.session_id:
            session_base = os.path.join(user_base, f"session_{self.config.session_id}")
        else:
            session_base = user_base
        
        return StoragePath(
            user_dir=user_base,
            session_dir=session_base,
            upload_dir=os.path.join(session_base, "uploads"),
            output_dir=os.path.join(session_base, "output"),
            temp_dir=os.path.join(session_base, "temp"),
            cache_dir=os.path.join(session_base, "cache")
        )
    
    def _ensure_directories(self):
        """Ensure all required directories exist"""
        directories = [
            self.storage_paths.user_dir,
            self.storage_paths.session_dir,
            self.storage_paths.upload_dir,
            self.storage_paths.output_dir,
            self.storage_paths.temp_dir,
            self.storage_paths.cache_dir
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            logger.info(f"Created user storage directory: {directory}")
    
    def get_upload_path(self, filename: str) -> str:
        """Get path for uploaded files"""
        return os.path.join(self.storage_paths.upload_dir, filename)
    
    def get_output_path(self, filename: str) -> str:
        """Get path for output files (videos, etc.)"""
        return os.path.join(self.storage_paths.output_dir, filename)
    
    def get_temp_path(self, filename: str) -> str:
        """Get path for temporary files"""
        return os.path.join(self.storage_paths.temp_dir, filename)
    
    def get_cache_path(self, filename: str) -> str:
        """Get path for cache files"""
        return os.path.join(self.storage_paths.cache_dir, filename)
    
    def create_temp_file(self, suffix: str = "", prefix: str = "temp_") -> str:
        """Create a temporary file in user's temp directory"""
        temp_file = tempfile.NamedTemporaryFile(
            dir=self.storage_paths.temp_dir,
            suffix=suffix,
            prefix=prefix,
            delete=False
        )
        temp_file.close()
        return temp_file.name
    
    def move_to_output(self, source_path: str, filename: str) -> str:
        """Move a file to the user's output directory"""
        destination = self.get_output_path(filename)
        shutil.move(source_path, destination)
        logger.info(f"Moved file to user output: {source_path} -> {destination}")
        return destination
    
    def copy_to_output(self, source_path: str, filename: str) -> str:
        """Copy a file to the user's output directory"""
        destination = self.get_output_path(filename)
        shutil.copy2(source_path, destination)
        logger.info(f"Copied file to user output: {source_path} -> {destination}")
        return destination
    
    def cleanup_temp_files(self, max_age_hours: Optional[int] = None):
        """Clean up old temporary files"""
        if max_age_hours is None:
            max_age_hours = self.config.max_session_age_hours
        
        import time
        current_time = time.time()
        cutoff_time = current_time - (max_age_hours * 3600)
        
        cleaned_count = 0
        for root, dirs, files in os.walk(self.storage_paths.temp_dir):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    if os.path.getmtime(file_path) < cutoff_time:
                        os.remove(file_path)
                        cleaned_count += 1
                except (OSError, FileNotFoundError):
                    pass
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} old temporary files")
    
    def cleanup_old_sessions(self):
        """Clean up old user sessions"""
        if not self.config.cleanup_old_sessions:
            return
        
        import time
        current_time = time.time()
        cutoff_time = current_time - (self.config.max_session_age_hours * 3600)
        
        cleaned_count = 0
        user_base = Path(self.storage_paths.user_dir)
        
        if user_base.exists():
            for session_dir in user_base.iterdir():
                if session_dir.is_dir() and session_dir.name.startswith("session_"):
                    try:
                        if session_dir.stat().st_mtime < cutoff_time:
                            shutil.rmtree(session_dir)
                            cleaned_count += 1
                    except (OSError, FileNotFoundError):
                        pass
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} old user sessions")
    
    def get_storage_info(self) -> Dict[str, Any]:
        """Get information about user storage usage"""
        info = {
            'user_id': self.config.user_id,
            'session_id': self.config.session_id,
            'paths': {
                'user_dir': self.storage_paths.user_dir,
                'session_dir': self.storage_paths.session_dir,
                'upload_dir': self.storage_paths.upload_dir,
                'output_dir': self.storage_paths.output_dir,
                'temp_dir': self.storage_paths.temp_dir,
                'cache_dir': self.storage_paths.cache_dir
            },
            'usage': {}
        }
        
        # Calculate directory sizes
        for dir_name, dir_path in info['paths'].items():
            try:
                total_size = 0
                file_count = 0
                for root, dirs, files in os.walk(dir_path):
                    for file in files:
                        try:
                            file_path = os.path.join(root, file)
                            total_size += os.path.getsize(file_path)
                            file_count += 1
                        except (OSError, FileNotFoundError):
                            pass
                info['usage'][dir_name] = {
                    'size_bytes': total_size,
                    'size_mb': round(total_size / (1024 * 1024), 2),
                    'file_count': file_count
                }
            except (OSError, FileNotFoundError):
                info['usage'][dir_name] = {'size_bytes': 0, 'size_mb': 0, 'file_count': 0}
        
        return info
    
    def list_output_files(self) -> List[str]:
        """List all files in the user's output directory"""
        files = []
        if os.path.exists(self.storage_paths.output_dir):
            for file in os.listdir(self.storage_paths.output_dir):
                file_path = os.path.join(self.storage_paths.output_dir, file)
                if os.path.isfile(file_path):
                    files.append(file_path)
        return files
    
    def delete_file(self, file_path: str) -> bool:
        """Delete a file from user storage"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Deleted user file: {file_path}")
                return True
        except (OSError, FileNotFoundError) as e:
            logger.error(f"Failed to delete file {file_path}: {e}")
        return False

# Global user storage manager
_user_storage_services: Dict[str, UserStorageService] = {}

def get_user_storage_service(user_id: str, session_id: Optional[str] = None) -> UserStorageService:
    """Get or create a user storage service for the given user"""
    key = f"{user_id}_{session_id}" if session_id else user_id
    
    if key not in _user_storage_services:
        config = UserStorageConfig(
            user_id=user_id,
            session_id=session_id
        )
        _user_storage_services[key] = UserStorageService(config)
    
    return _user_storage_services[key]

def cleanup_all_user_storage():
    """Clean up all user storage services"""
    for service in _user_storage_services.values():
        service.cleanup_temp_files()
        service.cleanup_old_sessions()

def get_user_storage_info(user_id: str, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Get storage information for a user"""
    service = get_user_storage_service(user_id, session_id)
    return service.get_storage_info() 