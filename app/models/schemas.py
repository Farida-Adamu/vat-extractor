from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from datetime import datetime
from enum import Enum


class OutputFormat(str, Enum):
    """Supported output formats"""
    JSON = "json"
    EXCEL = "excel"


class VATExtraction(BaseModel):
    """Main VAT extraction data model"""
    # Company Information
    vat_number: str = Field(..., description="VAT registration number")
    company_name: str = Field(..., description="Company legal name")
    address: str = Field(..., description="Company address")
    country_code: str = Field(..., max_length=2, description="ISO country code")
    postal_code: str = Field(..., description="Postal code")
    city: str = Field(..., description="City")

    # Return Period
    year: str = Field(..., description="Tax year")
    period_from: str = Field(..., description="Period start date")
    period_to: str = Field(..., description="Period end date")

    # Key VAT Fields
    field_012_overall_turnover: float = Field(default=0.0, ge=0, description="Overall turnover")
    field_001_inhouse_manufactured: float = Field(default=0.0, ge=0, description="Inhouse manufactured goods")
    field_002_goods_not_manufactured: float = Field(default=0.0, ge=0, description="Goods not manufactured inhouse")
    field_004_services: float = Field(default=0.0, ge=0, description="Services")
    field_013_intracommunity_supply: float = Field(default=0.0, ge=0, description="Intra-community supply")
    field_014_exports: float = Field(default=0.0, ge=0, description="Exports")
    field_022_taxable_turnover: float = Field(default=0.0, ge=0, description="Taxable turnover")

    # Tax Calculations
    field_037_taxable_17_percent: float = Field(default=0.0, ge=0, description="Taxable amount at 17%")
    field_046_tax_17_percent: float = Field(default=0.0, ge=0, description="Tax at 17%")
    field_076_total_tax_due: float = Field(default=0.0, ge=0, description="Total tax due")

    # Deductible Tax
    field_077_vat_invoiced: float = Field(default=0.0, ge=0, description="VAT invoiced")
    field_093_total_input_tax: float = Field(default=0.0, ge=0, description="Total input tax")
    field_102_total_deductible: float = Field(default=0.0, ge=0, description="Total deductible tax")

    # Final Calculation
    field_105_amount_due_or_refund: float = Field(..., description="Net amount due or refund")

    # Metadata
    extraction_timestamp: datetime = Field(default_factory=datetime.now)
    filename: str = Field(..., description="Original filename")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Extraction confidence score")

    class Config:
        json_schema_extra = {
            "example": {
                "vat_number": "LU12345678",
                "company_name": "Example Company SA",
                "address": "123 Route d'Arlon",
                "country_code": "LU",
                "postal_code": "1234",
                "city": "Luxembourg",
                "year": "2025",
                "period_from": "01/01/2025",
                "period_to": "31/12/2025",
                "field_012_overall_turnover": 500000.00,
                "field_105_amount_due_or_refund": 18750.00,
                "filename": "vat_return.pdf",
                "confidence": 0.95
            }
        }


class VATExtractionResponse(BaseModel):
    """Response model for extraction endpoint"""
    success: bool = Field(..., description="Whether extraction was successful")
    data: Optional[VATExtraction] = Field(None, description="Extracted data")
    error: Optional[str] = Field(None, description="Error message if failed")


class BatchExtractionItem(BaseModel):
    """Simplified model for batch processing"""
    filename: str
    vat_number: str
    company_name: str
    year: str
    overall_turnover: float = Field(ge=0)
    taxable_turnover: float = Field(ge=0)
    total_tax_due: float = Field(ge=0)
    total_deductible: float = Field(ge=0)
    net_position: float
    extraction_timestamp: datetime = Field(default_factory=datetime.now)


class HealthCheckResponse(BaseModel):
    """Health check response model"""
    status: Literal["healthy", "unhealthy"]
    timestamp: datetime = Field(default_factory=datetime.now)
    version: str
    uptime_seconds: Optional[float] = None


class ErrorResponse(BaseModel):
    """Standard error response model"""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.now)
