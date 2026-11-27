import os
import uuid
import hashlib
import mimetypes
from typing import Optional, Dict, Any, Tuple, BinaryIO
from pathlib import Path
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
import boto3
from botocore.exceptions import ClientError
import cloudinary
import cloudinary.uploader
from PIL import Image
import io

logger = logging.getLogger(__name__)

@dataclass
class FileUploadResult:
    """Result of a file upload operation"""
    file_id: str
    file_url: str
    file_name: str
    file_type: str
    file_size: int
    file_category: str
    storage_provider: str
    metadata: Dict[str, Any]

@dataclass
class FileValidationResult:
    """Result of file validation"""
    is_valid: bool
    error_message: Optional[str] = None
    file_category: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class FileStorageService:
    """Service for handling file uploads, storage, and processing"""
    
    # Supported file types and their categories
    SUPPORTED_IMAGE_TYPES = {
        'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 
        'image/webp', 'image/svg+xml'
    }
    
    SUPPORTED_PDF_TYPES = {
        'application/pdf'
    }
    
    SUPPORTED_DOCUMENT_TYPES = {
        'text/plain', 'text/csv', 'application/rtf',
        'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    }
    
    # File size limits (in bytes)
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
    MAX_PDF_SIZE = 25 * 1024 * 1024    # 25MB
    MAX_DOCUMENT_SIZE = 5 * 1024 * 1024  # 5MB
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.storage_provider = config.get('storage_provider', 'local')
        self.local_storage_path = config.get('local_storage_path', 'user_storage/uploads')
        self.s3_bucket = config.get('s3_bucket')
        self.cloudinary_config = config.get('cloudinary', {})
        
        # Initialize storage providers
        self._init_storage_providers()
        
        # Ensure local storage directory exists
        if self.storage_provider == 'local':
            os.makedirs(self.local_storage_path, exist_ok=True)
    
    def _init_storage_providers(self):
        """Initialize storage providers based on configuration"""
        if self.storage_provider == 's3':
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=self.config.get('aws_access_key_id'),
                aws_secret_access_key=self.config.get('aws_secret_access_key'),
                region_name=self.config.get('aws_region', 'us-east-1')
            )
        elif self.storage_provider == 'cloudinary':
            cloudinary.config(
                cloud_name=self.cloudinary_config.get('cloud_name'),
                api_key=self.cloudinary_config.get('api_key'),
                api_secret=self.cloudinary_config.get('api_secret')
            )
    
    def validate_file(self, file_data: bytes, filename: str, content_type: str) -> FileValidationResult:
        """Validate uploaded file for type, size, and security"""
        try:
            # Check file size
            file_size = len(file_data)
            
            # Determine file category and validate
            if content_type in self.SUPPORTED_IMAGE_TYPES:
                if file_size > self.MAX_IMAGE_SIZE:
                    return FileValidationResult(
                        is_valid=False,
                        error_message=f"Image file too large. Maximum size is {self.MAX_IMAGE_SIZE // (1024*1024)}MB"
                    )
                
                # Additional image validation
                try:
                    image = Image.open(io.BytesIO(file_data))
                    metadata = {
                        'width': image.width,
                        'height': image.height,
                        'format': image.format,
                        'mode': image.mode
                    }
                    return FileValidationResult(
                        is_valid=True,
                        file_category='image',
                        metadata=metadata
                    )
                except Exception as e:
                    return FileValidationResult(
                        is_valid=False,
                        error_message=f"Invalid image file: {str(e)}"
                    )
            
            elif content_type in self.SUPPORTED_PDF_TYPES:
                if file_size > self.MAX_PDF_SIZE:
                    return FileValidationResult(
                        is_valid=False,
                        error_message=f"PDF file too large. Maximum size is {self.MAX_PDF_SIZE // (1024*1024)}MB"
                    )
                
                # Basic PDF validation (check PDF header)
                if not file_data.startswith(b'%PDF-'):
                    return FileValidationResult(
                        is_valid=False,
                        error_message="Invalid PDF file format"
                    )
                
                return FileValidationResult(
                    is_valid=True,
                    file_category='pdf',
                    metadata={'page_count': None}  # Will be determined during processing
                )
            
            elif content_type in self.SUPPORTED_DOCUMENT_TYPES:
                if file_size > self.MAX_DOCUMENT_SIZE:
                    return FileValidationResult(
                        is_valid=False,
                        error_message=f"Document file too large. Maximum size is {self.MAX_DOCUMENT_SIZE // (1024*1024)}MB"
                    )
                
                return FileValidationResult(
                    is_valid=True,
                    file_category='document',
                    metadata={}
                )
            
            else:
                return FileValidationResult(
                    is_valid=False,
                    error_message=f"Unsupported file type: {content_type}"
                )
        
        except Exception as e:
            logger.error(f"File validation error: {str(e)}")
            return FileValidationResult(
                is_valid=False,
                error_message=f"File validation failed: {str(e)}"
            )
    
    def generate_unique_filename(self, original_filename: str) -> str:
        """Generate a unique filename to prevent conflicts"""
        # Get file extension
        file_ext = Path(original_filename).suffix.lower()
        
        # Generate unique identifier
        unique_id = str(uuid.uuid4())
        
        # Create hash of original filename for additional uniqueness
        filename_hash = hashlib.md5(original_filename.encode()).hexdigest()[:8]
        
        return f"{unique_id}_{filename_hash}{file_ext}"
    
    def upload_file(self, file_data: bytes, filename: str, content_type: str, 
                   user_id: str, session_id: str) -> FileUploadResult:
        """Upload file to storage provider and return upload result"""
        try:
            # Validate file first
            validation = self.validate_file(file_data, filename, content_type)
            if not validation.is_valid:
                raise ValueError(validation.error_message)
            
            # Generate unique filename
            unique_filename = self.generate_unique_filename(filename)
            
            # Upload to storage provider
            if self.storage_provider == 'local':
                file_url = self._upload_to_local(file_data, unique_filename)
            elif self.storage_provider == 's3':
                file_url = self._upload_to_s3(file_data, unique_filename, content_type)
            elif self.storage_provider == 'cloudinary':
                file_url = self._upload_to_cloudinary(file_data, unique_filename, content_type)
            else:
                raise ValueError(f"Unsupported storage provider: {self.storage_provider}")
            
            # Create file ID
            file_id = str(uuid.uuid4())
            
            # Prepare metadata
            metadata = validation.metadata or {}
            metadata.update({
                'original_filename': filename,
                'upload_timestamp': datetime.utcnow().isoformat(),
                'user_id': user_id,
                'session_id': session_id
            })
            
            return FileUploadResult(
                file_id=file_id,
                file_url=file_url,
                file_name=filename,
                file_type=content_type,
                file_size=len(file_data),
                file_category=validation.file_category,
                storage_provider=self.storage_provider,
                metadata=metadata
            )
        
        except Exception as e:
            logger.error(f"File upload error: {str(e)}")
            raise
    
    def _upload_to_local(self, file_data: bytes, filename: str) -> str:
        """Upload file to local storage"""
        file_path = os.path.join(self.local_storage_path, filename)
        
        with open(file_path, 'wb') as f:
            f.write(file_data)
        
        # Return relative URL for local files
        return f"/uploads/{filename}"
    
    def _upload_to_s3(self, file_data: bytes, filename: str, content_type: str) -> str:
        """Upload file to AWS S3"""
        try:
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=filename,
                Body=file_data,
                ContentType=content_type,
                ACL='private'  # Make files private by default
            )
            
            # Return S3 URL
            return f"https://{self.s3_bucket}.s3.amazonaws.com/{filename}"
        
        except ClientError as e:
            logger.error(f"S3 upload error: {str(e)}")
            raise
    
    def _upload_to_cloudinary(self, file_data: bytes, filename: str, content_type: str) -> str:
        """Upload file to Cloudinary"""
        try:
            # Determine resource type based on content type
            if content_type.startswith('image/'):
                resource_type = 'image'
            elif content_type == 'application/pdf':
                resource_type = 'raw'
            else:
                resource_type = 'raw'
            
            result = cloudinary.uploader.upload(
                file_data,
                public_id=filename,
                resource_type=resource_type,
                folder='chat_attachments'
            )
            
            return result['secure_url']
        
        except Exception as e:
            logger.error(f"Cloudinary upload error: {str(e)}")
            raise
    
    def get_file_url(self, file_id: str, user_id: str) -> Optional[str]:
        """Get secure file URL for a given file ID"""
        # This would typically query the database to get file info
        # For now, return None as this should be implemented with database integration
        return None
    
    def delete_file(self, file_id: str, user_id: str) -> bool:
        """Delete file from storage"""
        # This would typically query the database to get file info and delete from storage
        # For now, return False as this should be implemented with database integration
        return False
    
    def compress_image(self, file_data: bytes, max_width: int = 1920, 
                      max_height: int = 1080, quality: int = 85) -> bytes:
        """Compress image while maintaining quality"""
        try:
            image = Image.open(io.BytesIO(file_data))
            
            # Convert to RGB if necessary (for JPEG)
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            # Resize if too large
            if image.width > max_width or image.height > max_height:
                image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
            # Compress
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=quality, optimize=True)
            
            return output.getvalue()
        
        except Exception as e:
            logger.error(f"Image compression error: {str(e)}")
            return file_data  # Return original if compression fails
