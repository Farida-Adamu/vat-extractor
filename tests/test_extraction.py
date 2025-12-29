import pytest
from app.services.extraction import vat_extractor, ExtractionError


class TestVATExtractor:
    """Test VAT extraction service"""

    def create_test_pdf_bytes(self) -> bytes:
        """Create a minimal valid PDF"""
        return b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj
2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj
3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
>>
endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
trailer
<<
/Size 4
/Root 1 0 R
>>
startxref
180
%%EOF"""

    def test_extract_from_valid_pdf(self):
        """Test extraction from valid PDF"""
        pdf_bytes = self.create_test_pdf_bytes()
        result = vat_extractor.extract_from_pdf(pdf_bytes, "test.pdf")

        assert result is not None
        assert result.filename == "test.pdf"
        assert result.vat_number is not None
        assert result.company_name is not None
        assert isinstance(result.field_012_overall_turnover, float)
        assert 0.0 <= result.confidence <= 1.0

    def test_extract_from_invalid_pdf(self):
        """Test extraction from invalid PDF"""
        with pytest.raises(ExtractionError):
            vat_extractor.extract_from_pdf(b"not a valid pdf", "test.pdf")

    def test_extract_text_from_pdf(self):
        """Test text extraction from PDF"""
        pdf_bytes = self.create_test_pdf_bytes()
        text = vat_extractor._extract_text_from_pdf(pdf_bytes)

        assert isinstance(text, str)
        # Minimal PDF may have empty text, which is acceptable

    def test_get_mock_data(self):
        """Test mock data generation"""
        mock_data = vat_extractor._get_mock_data("test.pdf")

        assert mock_data.filename == "test.pdf"
        assert mock_data.vat_number == "LU12345678"
        assert mock_data.company_name == "Example Company SA"
        assert mock_data.confidence == 0.95

    def test_extract_batch(self):
        """Test batch extraction"""
        pdf_bytes = self.create_test_pdf_bytes()
        files_data = [
            (pdf_bytes, "test1.pdf"),
            (pdf_bytes, "test2.pdf")
        ]

        results = vat_extractor.extract_batch(files_data)

        assert len(results) == 2
        assert results[0].filename == "test1.pdf"
        assert results[1].filename == "test2.pdf"

    def test_extract_batch_with_failures(self):
        """Test batch extraction handles failures gracefully"""
        pdf_bytes = self.create_test_pdf_bytes()
        files_data = [
            (pdf_bytes, "test1.pdf"),
            (b"invalid pdf", "test2.pdf"),  # This will fail
            (pdf_bytes, "test3.pdf")
        ]

        results = vat_extractor.extract_batch(files_data)

        # Should continue processing even if one file fails
        assert len(results) >= 2  # At least 2 successful


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
