from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, status
from fastapi.responses import StreamingResponse
from typing import List
from datetime import datetime
import pandas as pd
from io import BytesIO

from app.models.schemas import (
    VATExtractionResponse,
    OutputFormat,
    HealthCheckResponse,
    ErrorResponse
)
from app.services.extraction import vat_extractor, ExtractionError
from app.utils.validation import file_validator
from app.core.security import verify_api_key, get_optional_api_key
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.core.middleware import limiter

logger = get_logger(__name__)
router = APIRouter()


@router.get("/")
async def read_root():
    """Root endpoint - basic info"""
    settings = get_settings()
    return {
        "message": "VAT Extraction API is running!",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@router.get("/health", response_model=HealthCheckResponse)
@limiter.exempt
async def health_check():
    """
    Health check endpoint for monitoring

    Returns:
        HealthCheckResponse: Service health status
    """
    settings = get_settings()

    return HealthCheckResponse(
        status="healthy",
        version=settings.APP_VERSION,
        timestamp=datetime.now()
    )


@router.post("/extract", response_model=VATExtractionResponse)
@limiter.limit("10/minute")
async def extract_document(
    request: object,  # Required for rate limiter
    file: UploadFile = File(...),
    output_format: OutputFormat = OutputFormat.JSON,
    api_key: str = Depends(verify_api_key)
):
    """
    Extract VAT data from a single PDF document

    Args:
        file: PDF file to extract data from
        output_format: Output format (json or excel)
        api_key: API key for authentication

    Returns:
        VATExtractionResponse: Extracted data or error
    """
    try:
        # Validate file
        await file_validator.validate_file(file)

        # Read file contents
        contents = await file.read()

        # Extract data
        logger.info(f"Extracting data from: {file.filename}")
        extracted_data = vat_extractor.extract_from_pdf(contents, file.filename)

        # Return based on format
        if output_format == OutputFormat.EXCEL:
            # Convert to Excel
            df = pd.DataFrame([extracted_data.model_dump()])

            # Create Excel file in memory
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Main data sheet
                df.to_excel(writer, sheet_name='Extracted_Data', index=False)

                # Add field mapping sheet
                field_mapping = pd.DataFrame({
                    'Field_Number': ['012', '001', '002', '013', '014', '022', '037', '046', '076', '093', '102', '105'],
                    'Description': [
                        'Overall Turnover',
                        'Inhouse Manufactured Goods',
                        'Goods Not Manufactured Inhouse',
                        'Intra-Community Supply',
                        'Exports',
                        'Taxable Turnover',
                        'Taxable Amount at 17%',
                        'Tax at 17%',
                        'Total Tax Due',
                        'Total Input Tax',
                        'Total Deductible Tax',
                        'Amount Due/Refund'
                    ]
                })
                field_mapping.to_excel(writer, sheet_name='Field_Mapping', index=False)

            output.seek(0)

            return StreamingResponse(
                output,
                media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                headers={
                    "Content-Disposition": f"attachment; filename=vat_extract_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                }
            )

        else:  # JSON format
            return VATExtractionResponse(
                success=True,
                data=extracted_data,
                error=None
            )

    except ExtractionError as e:
        logger.error(f"Extraction error: {str(e)}")
        return VATExtractionResponse(
            success=False,
            data=None,
            error=str(e)
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Unexpected error in extract endpoint: {str(e)}", exc_info=True)
        return VATExtractionResponse(
            success=False,
            data=None,
            error=f"Internal server error: {str(e)}"
        )


@router.post("/extract-batch")
@limiter.limit("5/minute")
async def extract_batch(
    request: object,  # Required for rate limiter
    files: List[UploadFile] = File(...),
    api_key: str = Depends(verify_api_key)
):
    """
    Process multiple VAT returns and return as single Excel

    Args:
        files: List of PDF files to process
        api_key: API key for authentication

    Returns:
        StreamingResponse: Excel file with all extractions
    """
    try:
        # Validate all files
        await file_validator.validate_files(files)

        # Prepare file data
        files_data = []
        for file in files:
            contents = await file.read()
            files_data.append((contents, file.filename))

        # Extract batch
        logger.info(f"Starting batch extraction for {len(files)} files")
        extractions = vat_extractor.extract_batch(files_data)

        if not extractions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No data could be extracted from any files"
            )

        # Convert to DataFrame
        df = pd.DataFrame([item.model_dump() for item in extractions])

        # Create Excel file
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='VAT_Returns', index=False)

        output.seek(0)

        logger.info(f"Batch extraction completed: {len(extractions)} files processed")

        return StreamingResponse(
            output,
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            headers={
                "Content-Disposition": f"attachment; filename=vat_batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            }
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Batch extraction error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch extraction failed: {str(e)}"
        )


@router.get("/example-excel")
async def get_example_excel(api_key: str = Depends(get_optional_api_key)):
    """
    Download an example of extracted Excel format

    Returns:
        StreamingResponse: Example Excel file
    """
    try:
        # Create sample data
        sample_data = {
            "vat_number": "LU12345678",
            "company_name": "Example Company SA",
            "year": "2025",
            "period": "Annual",
            "overall_turnover": 1000000.00,
            "taxable_turnover": 750000.00,
            "vat_rate": 0.17,
            "total_tax_due": 127500.00,
            "total_deductible": 95000.00,
            "net_vat_position": 32500.00,
            "status": "To Pay"
        }

        df = pd.DataFrame([sample_data])

        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Example_VAT_Extract', index=False)

        output.seek(0)

        logger.info("Example Excel file generated")

        return StreamingResponse(
            output,
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            headers={
                "Content-Disposition": "attachment; filename=example_vat_extract.xlsx"
            }
        )

    except Exception as e:
        logger.error(f"Error generating example Excel: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate example file"
        )
