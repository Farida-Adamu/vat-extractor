from fastapi import UploadFile, HTTPException, status
from typing import List
import os
from app.core.config import get_settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)


class FileValidator:
    """Validates uploaded files for security and compliance"""

    def __init__(self):
        self.settings = get_settings()
        self.max_size_bytes = self.settings.MAX_FILE_SIZE_MB * 1024 * 1024
        self.allowed_extensions = self.settings.ALLOWED_FILE_TYPES

    async def validate_file(self, file: UploadFile) -> None:
        """
        Validate a single uploaded file

        Args:
            file: The uploaded file to validate

        Raises:
            HTTPException: If validation fails
        """
        # Check if file is provided
        if not file:
            logger.warning("No file provided in upload")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )

        # Validate filename
        if not file.filename:
            logger.warning("File uploaded without filename")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required"
            )

        # Validate file extension
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in [ext.lower() for ext in self.allowed_extensions]:
            logger.warning(f"Invalid file type: {file_ext}, filename: {file.filename}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_ext} not allowed. Allowed types: {', '.join(self.allowed_extensions)}"
            )

        # Validate file size
        contents = await file.read()
        file_size = len(contents)

        if file_size == 0:
            logger.warning(f"Empty file uploaded: {file.filename}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is empty"
            )

        if file_size > self.max_size_bytes:
            logger.warning(
                f"File too large: {file.filename}, size: {file_size} bytes, "
                f"max: {self.max_size_bytes} bytes"
            )
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum of {self.settings.MAX_FILE_SIZE_MB}MB"
            )

        # Validate PDF magic number (PDF files start with %PDF-)
        if file_ext == ".pdf" and not contents.startswith(b'%PDF-'):
            logger.warning(f"Invalid PDF file (missing magic number): {file.filename}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File does not appear to be a valid PDF"
            )

        # Reset file pointer for later reading
        await file.seek(0)

        logger.info(f"File validation passed: {file.filename}, size: {file_size} bytes")

    async def validate_files(self, files: List[UploadFile]) -> None:
        """
        Validate multiple uploaded files

        Args:
            files: List of uploaded files to validate

        Raises:
            HTTPException: If validation fails for any file
        """
        if not files:
            logger.warning("No files provided in batch upload")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No files provided"
            )

        if len(files) > 100:  # Batch size limit
            logger.warning(f"Too many files in batch: {len(files)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum 100 files allowed per batch"
            )

        for file in files:
            await self.validate_file(file)

        logger.info(f"Batch validation passed: {len(files)} files")


# Singleton instance
file_validator = FileValidator()
