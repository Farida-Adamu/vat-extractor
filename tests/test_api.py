import pytest
from fastapi.testclient import TestClient
from app.main import app
from io import BytesIO

client = TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint"""

    def test_health_check(self):
        """Test health endpoint returns healthy status"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data


class TestRootEndpoint:
    """Test root endpoint"""

    def test_root(self):
        """Test root endpoint returns basic info"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data


class TestExampleExcelEndpoint:
    """Test example Excel endpoint"""

    def test_example_excel(self):
        """Test example Excel download"""
        response = client.get("/example-excel")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class TestExtractEndpoint:
    """Test extraction endpoint"""

    def create_test_pdf(self) -> BytesIO:
        """Create a minimal valid PDF for testing"""
        # Minimal PDF content (simplified)
        pdf_content = b"""%PDF-1.4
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
/Resources <<
/Font <<
/F1 <<
/Type /Font
/Subtype /Type1
/BaseFont /Helvetica
>>
>>
>>
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj
4 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
100 700 Td
(Test PDF) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000317 00000 n
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
410
%%EOF"""
        return BytesIO(pdf_content)

    def test_extract_no_file(self):
        """Test extraction without file"""
        response = client.post("/extract")
        assert response.status_code == 422  # Validation error

    def test_extract_with_auth_disabled(self):
        """Test extraction with authentication disabled (default)"""
        files = {"file": ("test.pdf", self.create_test_pdf(), "application/pdf")}
        response = client.post("/extract", files=files)

        # Should work without API key when ENABLE_AUTH=False (default)
        assert response.status_code == 200

    def test_extract_invalid_file_type(self):
        """Test extraction with invalid file type"""
        files = {"file": ("test.txt", BytesIO(b"not a pdf"), "text/plain")}
        response = client.post("/extract", files=files)
        assert response.status_code == 400

    def test_extract_empty_file(self):
        """Test extraction with empty file"""
        files = {"file": ("test.pdf", BytesIO(b""), "application/pdf")}
        response = client.post("/extract", files=files)
        assert response.status_code == 400

    def test_extract_json_format(self):
        """Test extraction with JSON output"""
        files = {"file": ("test.pdf", self.create_test_pdf(), "application/pdf")}
        params = {"output_format": "json"}
        response = client.post("/extract", files=files, params=params)

        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert data["success"] is True
        assert "data" in data

    def test_extract_excel_format(self):
        """Test extraction with Excel output"""
        files = {"file": ("test.pdf", self.create_test_pdf(), "application/pdf")}
        params = {"output_format": "excel"}
        response = client.post("/extract", files=files, params=params)

        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers["content-type"]


class TestBatchExtractEndpoint:
    """Test batch extraction endpoint"""

    def create_test_pdf(self) -> BytesIO:
        """Create a minimal valid PDF for testing"""
        pdf_content = b"""%PDF-1.4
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
        return BytesIO(pdf_content)

    def test_batch_extract_no_files(self):
        """Test batch extraction without files"""
        response = client.post("/extract-batch")
        assert response.status_code == 422  # Validation error

    def test_batch_extract_multiple_files(self):
        """Test batch extraction with multiple files"""
        files = [
            ("files", ("test1.pdf", self.create_test_pdf(), "application/pdf")),
            ("files", ("test2.pdf", self.create_test_pdf(), "application/pdf")),
        ]
        response = client.post("/extract-batch", files=files)

        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers["content-type"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
