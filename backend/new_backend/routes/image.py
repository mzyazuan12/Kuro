from flask import Blueprint, request, send_from_directory
from ..utils import create_success_response, create_error_response, get_user_id
from backend.supabase_service import supabase_service
from ..services.file_storage_service import FileStorageService
from ..services.image_processing_service import ImageProcessingService
from ..services.pdf_processing_service import PDFProcessingService
import os
from pathlib import Path


image_bp = Blueprint("image", __name__)


def _storage_service() -> FileStorageService:
    # Local storage under user_storage/uploads; ensure folder exists
    base_dir = Path(os.getenv("LOCAL_UPLOAD_DIR", "user_storage/uploads")).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    return FileStorageService({
        "storage_provider": os.getenv("STORAGE_PROVIDER", "local"),
        "local_storage_path": str(base_dir),
        "s3_bucket": os.getenv("S3_BUCKET"),
        "aws_access_key_id": os.getenv("AWS_ACCESS_KEY_ID"),
        "aws_secret_access_key": os.getenv("AWS_SECRET_ACCESS_KEY"),
        "aws_region": os.getenv("AWS_REGION", "us-east-1"),
        "cloudinary": {
            "cloud_name": os.getenv("CLOUDINARY_CLOUD_NAME"),
            "api_key": os.getenv("CLOUDINARY_API_KEY"),
            "api_secret": os.getenv("CLOUDINARY_API_SECRET"),
        },
    })


@image_bp.post("/upload")
def upload_file():
    try:
        if "file" not in request.files:
            return create_error_response("file is required (multipart/form-data)", 400)
        upl = request.files["file"]
        filename = upl.filename or "upload.bin"
        content_type = upl.mimetype or "application/octet-stream"
        file_data = upl.read() or b""
        if not file_data:
            return create_error_response("empty file", 400)

        session_id = request.form.get("session_id") or request.args.get("session_id") or None
        user_id = get_user_id()

        storage = _storage_service()
        # Validate and upload
        result = storage.upload_file(file_data, filename, content_type, user_id, session_id or "")

        # Lightweight processing/summary for LLM context
        summary = ""
        metadata = dict(result.metadata)
        try:
            if result.file_category == "image":
                proc = ImageProcessingService({})
                out = proc.process_image_for_chat(file_data)
                metadata.update({"processing": out})
                summary = out.get("context_summary") or ""
            elif result.file_category == "pdf":
                proc = PDFProcessingService({})
                out = proc.process_pdf_for_chat(file_data)
                metadata.update({"processing": out})
                summary = out.get("context_summary") or ""
        except Exception:
            pass

        # Persist attachment row in DB
        rec = supabase_service.create_file_attachment(
            message_id=request.form.get("message_id"),
            session_id=session_id,
            user_id=user_id,
            file_url=result.file_url,
            file_name=result.file_name,
            file_type=result.file_type,
            file_size=result.file_size,
            file_category=result.file_category,
            storage_provider=result.storage_provider,
            metadata=metadata,
        ) or {}

        payload = {
            "attachment": {
                "id": rec.get("id"),
                "file_url": result.file_url,
                "file_name": result.file_name,
                "file_type": result.file_type,
                "file_size": result.file_size,
                "file_category": result.file_category,
                "storage_provider": result.storage_provider,
                "metadata": metadata,
                "summary": summary[:800],
            }
        }
        return create_success_response(payload, "File uploaded successfully")
    except Exception as e:
        return create_error_response(f"Upload failed: {e}", 500)


@image_bp.get("/uploads/<path:filename>")
def serve_local_upload(filename: str):
    # Serve files saved via local storage provider
    base_dir = Path(os.getenv("LOCAL_UPLOAD_DIR", "user_storage/uploads")).resolve()
    try:
        return send_from_directory(str(base_dir), filename)
    except Exception as e:
        return create_error_response(f"File not found: {e}", 404)

