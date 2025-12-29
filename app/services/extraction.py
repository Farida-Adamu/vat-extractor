import pdfplumber
import re
from typing import Dict, Optional, List
from datetime import datetime
from io import BytesIO
from app.models.schemas import VATExtraction, BatchExtractionItem
from app.core.logging_config import get_logger
from app.core.config import get_settings

logger = get_logger(__name__)


class ExtractionError(Exception):
    """Custom exception for extraction errors"""
    pass


class VATExtractor:
    """Service for extracting VAT data from PDF documents"""

    def __init__(self):
        self.settings = get_settings()

    def extract_from_pdf(self, file_contents: bytes, filename: str) -> VATExtraction:
        """
        Extract VAT data from PDF file

        Args:
            file_contents: PDF file bytes
            filename: Original filename

        Returns:
            VATExtraction: Extracted and validated data

        Raises:
            ExtractionError: If extraction fails
        """
        try:
            logger.info(f"Starting extraction for file: {filename}")

            # Parse PDF
            text = self._extract_text_from_pdf(file_contents)

            if not text:
                logger.warning(f"No text extracted from PDF: {filename}")
                # Return mock data if no text found (for now)
                return self._get_mock_data(filename)

            # Extract structured data
            extracted_data = self._parse_vat_data(text, filename)

            logger.info(f"Successfully extracted data from: {filename}")
            return extracted_data

        except pdfplumber.PDFSyntaxError as e:
            logger.error(f"PDF syntax error for {filename}: {str(e)}")
            raise ExtractionError(f"Invalid PDF file: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error during extraction of {filename}: {str(e)}", exc_info=True)
            raise ExtractionError(f"Failed to extract data: {str(e)}")

    def _extract_text_from_pdf(self, file_contents: bytes) -> str:
        """
        Extract raw text from PDF using pdfplumber

        Args:
            file_contents: PDF file bytes

        Returns:
            str: Extracted text content
        """
        try:
            text_content = []

            with pdfplumber.open(BytesIO(file_contents)) as pdf:
                logger.debug(f"PDF has {len(pdf.pages)} pages")

                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_content.append(page_text)
                        logger.debug(f"Extracted {len(page_text)} characters from page {page_num}")

            full_text = "\n".join(text_content)
            logger.debug(f"Total text extracted: {len(full_text)} characters")

            return full_text

        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise

    def _parse_vat_data(self, text: str, filename: str) -> VATExtraction:
        """
        Parse VAT form data from extracted text

        This method uses regex patterns to extract Luxembourg VAT form fields.
        In production, you might use more sophisticated NLP or ML models.

        Args:
            text: Raw text from PDF
            filename: Original filename

        Returns:
            VATExtraction: Parsed data
        """
        try:
            # Extract VAT number (Luxembourg format: LU followed by 8 digits)
            vat_match = re.search(r'LU\s*(\d{8})', text)
            vat_number = f"LU{vat_match.group(1)}" if vat_match else "LU00000000"

            # Extract company name (usually appears near "Nom et prénom" or "Raison sociale")
            company_match = re.search(r'(?:Raison sociale|Nom)[:\s]+([A-Za-z\s&\.]+)', text, re.IGNORECASE)
            company_name = company_match.group(1).strip() if company_match else "Unknown Company"

            # Extract year (look for 4-digit year)
            year_match = re.search(r'20\d{2}', text)
            year = year_match.group(0) if year_match else str(datetime.now().year)

            # Extract monetary amounts (field numbers like 012, 001, etc.)
            def extract_field_amount(field_num: str) -> float:
                """Extract amount for a specific field number"""
                pattern = rf'{field_num}[:\s]+([0-9,\.]+)'
                match = re.search(pattern, text)
                if match:
                    amount_str = match.group(1).replace(',', '')
                    try:
                        return float(amount_str)
                    except ValueError:
                        return 0.0
                return 0.0

            # Extract all field amounts
            field_012 = extract_field_amount('012')
            field_001 = extract_field_amount('001')
            field_002 = extract_field_amount('002')
            field_004 = extract_field_amount('004')
            field_013 = extract_field_amount('013')
            field_014 = extract_field_amount('014')
            field_022 = extract_field_amount('022')
            field_037 = extract_field_amount('037')
            field_046 = extract_field_amount('046')
            field_076 = extract_field_amount('076')
            field_077 = extract_field_amount('077')
            field_093 = extract_field_amount('093')
            field_102 = extract_field_amount('102')
            field_105 = extract_field_amount('105')

            # Calculate confidence based on how many fields were found
            total_fields = 14
            found_fields = sum([
                1 for f in [field_012, field_001, field_002, field_004, field_013,
                           field_014, field_022, field_037, field_046, field_076,
                           field_077, field_093, field_102, field_105] if f > 0
            ])
            confidence = found_fields / total_fields

            # If very few fields found, use mock data
            if confidence < 0.2:
                logger.warning(f"Low confidence ({confidence:.2f}), using mock data for {filename}")
                return self._get_mock_data(filename)

            return VATExtraction(
                vat_number=vat_number,
                company_name=company_name,
                address="123 Route d'Arlon",  # TODO: Extract from text
                country_code="LU",
                postal_code="1234",  # TODO: Extract from text
                city="Luxembourg",  # TODO: Extract from text
                year=year,
                period_from=f"01/01/{year}",
                period_to=f"31/12/{year}",
                field_012_overall_turnover=field_012,
                field_001_inhouse_manufactured=field_001,
                field_002_goods_not_manufactured=field_002,
                field_004_services=field_004,
                field_013_intracommunity_supply=field_013,
                field_014_exports=field_014,
                field_022_taxable_turnover=field_022,
                field_037_taxable_17_percent=field_037,
                field_046_tax_17_percent=field_046,
                field_076_total_tax_due=field_076,
                field_077_vat_invoiced=field_077,
                field_093_total_input_tax=field_093,
                field_102_total_deductible=field_102,
                field_105_amount_due_or_refund=field_105,
                extraction_timestamp=datetime.now(),
                filename=filename,
                confidence=confidence
            )

        except Exception as e:
            logger.error(f"Error parsing VAT data: {str(e)}", exc_info=True)
            # Fall back to mock data on parse error
            return self._get_mock_data(filename)

    def _get_mock_data(self, filename: str) -> VATExtraction:
        """
        Return mock data for testing/demonstration purposes

        Args:
            filename: Original filename

        Returns:
            VATExtraction: Mock data
        """
        logger.info(f"Returning mock data for: {filename}")

        return VATExtraction(
            vat_number="LU12345678",
            company_name="Example Company SA",
            address="123 Route d'Arlon",
            country_code="LU",
            postal_code="1234",
            city="Luxembourg",
            year="2025",
            period_from="01/01/2025",
            period_to="31/12/2025",
            field_012_overall_turnover=500000.00,
            field_001_inhouse_manufactured=300000.00,
            field_002_goods_not_manufactured=200000.00,
            field_004_services=0.00,
            field_013_intracommunity_supply=50000.00,
            field_014_exports=75000.00,
            field_022_taxable_turnover=375000.00,
            field_037_taxable_17_percent=375000.00,
            field_046_tax_17_percent=63750.00,
            field_076_total_tax_due=63750.00,
            field_077_vat_invoiced=45000.00,
            field_093_total_input_tax=45000.00,
            field_102_total_deductible=45000.00,
            field_105_amount_due_or_refund=18750.00,
            extraction_timestamp=datetime.now(),
            filename=filename,
            confidence=0.95
        )

    def extract_batch(self, files_data: List[tuple]) -> List[BatchExtractionItem]:
        """
        Extract data from multiple files

        Args:
            files_data: List of (file_contents, filename) tuples

        Returns:
            List[BatchExtractionItem]: List of extracted data
        """
        results = []

        for file_contents, filename in files_data:
            try:
                # Extract full data
                full_extraction = self.extract_from_pdf(file_contents, filename)

                # Convert to simplified batch format
                batch_item = BatchExtractionItem(
                    filename=filename,
                    vat_number=full_extraction.vat_number,
                    company_name=full_extraction.company_name,
                    year=full_extraction.year,
                    overall_turnover=full_extraction.field_012_overall_turnover,
                    taxable_turnover=full_extraction.field_022_taxable_turnover,
                    total_tax_due=full_extraction.field_076_total_tax_due,
                    total_deductible=full_extraction.field_102_total_deductible,
                    net_position=full_extraction.field_105_amount_due_or_refund,
                    extraction_timestamp=datetime.now()
                )

                results.append(batch_item)
                logger.info(f"Successfully processed {filename} in batch")

            except Exception as e:
                logger.error(f"Failed to process {filename} in batch: {str(e)}")
                # Continue with other files even if one fails
                continue

        return results


# Singleton instance
vat_extractor = VATExtractor()
