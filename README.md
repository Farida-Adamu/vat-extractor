# VAT Document Extractor API

A production-ready FastAPI service that extracts structured data from VAT returns and tax documents. It accepts PDF uploads, extracts the data using pdfplumber, and returns structured JSON or Excel files for database insertion or analysis.

## Features

### Core Functionality
- **PDF Data Extraction**: Automatically extracts VAT form fields from Luxembourg VAT returns
- **Multiple Output Formats**: Returns data as JSON or Excel spreadsheets
- **Batch Processing**: Process multiple VAT returns in a single request
- **Field Mapping**: Includes detailed field mapping sheets in Excel exports

### Production Ready
- **Security**: API key authentication, file validation, CORS support
- **Rate Limiting**: Configurable rate limits to prevent abuse
- **Error Handling**: Comprehensive error handling and validation
- **Logging**: Structured JSON logging for production monitoring
- **Health Checks**: Monitoring endpoints for uptime checks
- **File Validation**: Type checking, size limits, and PDF magic number validation

### Code Quality
- **Modern Architecture**: Clean separation of concerns (routes, services, models)
- **Type Safety**: Full Pydantic validation for all data models
- **Testing**: Comprehensive unit and integration tests
- **Configurable**: Environment-based configuration
- **Documented**: OpenAPI/Swagger documentation

## Project Structure

```
vat-extractor/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py          # Pydantic models
│   ├── services/
│   │   ├── __init__.py
│   │   └── extraction.py       # PDF extraction logic
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py           # API endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py           # Configuration
│   │   ├── logging_config.py   # Logging setup
│   │   ├── middleware.py       # Rate limiting, etc.
│   │   └── security.py         # Authentication
│   └── utils/
│       ├── __init__.py
│       └── validation.py       # File validation
├── tests/
│   ├── __init__.py
│   ├── test_api.py             # API tests
│   └── test_extraction.py      # Service tests
├── .env.example                # Example environment variables
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
└── README.md
```

## Quick Start

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd vat-extractor
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your settings
```

### Running the Application

**Development mode:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Production mode:**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

**Using Docker:**
```bash
docker-compose up -d
```

The API will be available at `http://localhost:8000`

## API Documentation

Once running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Endpoints

#### `GET /`
Basic service information

#### `GET /health`
Health check endpoint for monitoring
- Returns: `{"status": "healthy", "version": "2.0.0", "timestamp": "..."}`

#### `POST /extract`
Extract data from a single VAT return PDF

**Parameters:**
- `file` (required): PDF file to process
- `output_format` (optional): "json" or "excel" (default: "json")
- `X-API-Key` (header): API key if authentication is enabled

**Example (curl):**
```bash
# JSON output
curl -X POST "http://localhost:8000/extract?output_format=json" \
  -H "X-API-Key: your-api-key" \
  -F "file=@vat_return.pdf"

# Excel output
curl -X POST "http://localhost:8000/extract?output_format=excel" \
  -H "X-API-Key: your-api-key" \
  -F "file=@vat_return.pdf" \
  -o extracted_data.xlsx
```

**Response (JSON):**
```json
{
  "success": true,
  "data": {
    "vat_number": "LU12345678",
    "company_name": "Example Company SA",
    "year": "2025",
    "field_012_overall_turnover": 500000.00,
    "field_076_total_tax_due": 63750.00,
    "confidence": 0.95,
    ...
  }
}
```

#### `POST /extract-batch`
Process multiple VAT returns at once

**Parameters:**
- `files` (required): Multiple PDF files
- `X-API-Key` (header): API key if authentication is enabled

**Example:**
```bash
curl -X POST "http://localhost:8000/extract-batch" \
  -H "X-API-Key: your-api-key" \
  -F "files=@vat1.pdf" \
  -F "files=@vat2.pdf" \
  -F "files=@vat3.pdf" \
  -o batch_results.xlsx
```

#### `GET /example-excel`
Download an example Excel file showing the output format

## Configuration

Edit `.env` file or set environment variables:

### Application Settings
- `APP_NAME`: Application name (default: "VAT Document Extractor")
- `APP_VERSION`: Version number
- `DEBUG`: Enable debug mode (default: False)

### Security
- `ENABLE_AUTH`: Enable API key authentication (default: False)
- `API_KEY`: Your API key (required if ENABLE_AUTH=True)
- `SECRET_KEY`: Secret key for encryption (min 32 characters)

### File Upload
- `MAX_FILE_SIZE_MB`: Maximum file size in MB (default: 10)
- `ALLOWED_FILE_TYPES`: Allowed file extensions (default: [".pdf"])

### Rate Limiting
- `RATE_LIMIT_ENABLED`: Enable rate limiting (default: True)
- `RATE_LIMIT_PER_MINUTE`: Requests per minute per IP (default: 60)

### Logging
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `LOG_FORMAT`: "json" or "text" (default: "json")

## Testing

### Run all tests
```bash
pytest
```

### Run with coverage
```bash
pytest --cov=app --cov-report=html
```

### Run specific test file
```bash
pytest tests/test_api.py -v
```

## Docker Deployment

### Build and run with Docker Compose
```bash
docker-compose up -d
```

### Build custom image
```bash
docker build -t vat-extractor:latest .
docker run -p 8000:8000 --env-file .env vat-extractor:latest
```

## Development

### Code formatting
```bash
black app/ tests/
```

### Linting
```bash
flake8 app/ tests/
```

### Type checking
```bash
mypy app/
```

## Extracted VAT Fields

The API extracts the following fields from Luxembourg VAT returns:

| Field | Description |
|-------|-------------|
| 012 | Overall Turnover |
| 001 | Inhouse Manufactured Goods |
| 002 | Goods Not Manufactured Inhouse |
| 004 | Services |
| 013 | Intra-Community Supply |
| 014 | Exports |
| 022 | Taxable Turnover |
| 037 | Taxable Amount at 17% |
| 046 | Tax at 17% |
| 076 | Total Tax Due |
| 077 | VAT Invoiced |
| 093 | Total Input Tax |
| 102 | Total Deductible Tax |
| 105 | Amount Due/Refund |

## Security Considerations

1. **Enable Authentication**: Set `ENABLE_AUTH=True` and configure a strong API key
2. **HTTPS Only**: Use HTTPS in production (configure reverse proxy like nginx)
3. **Rate Limiting**: Keep rate limits enabled to prevent abuse
4. **File Validation**: The API validates file types and sizes
5. **Logging**: Monitor logs for suspicious activity
6. **Environment Variables**: Never commit `.env` files with secrets

## Troubleshooting

### PDF extraction returns low confidence
- Ensure the PDF is a Luxembourg VAT return form
- Check if the PDF is scanned (OCR may be needed)
- Verify the PDF contains extractable text

### Rate limit errors
- Increase `RATE_LIMIT_PER_MINUTE` in settings
- Use batch endpoint for multiple files
- Implement client-side rate limiting

### File upload fails
- Check file size against `MAX_FILE_SIZE_MB`
- Verify file is a valid PDF
- Ensure file starts with PDF magic number (%PDF-)

## Future Enhancements

- [ ] OCR support for scanned documents
- [ ] Machine learning model for better extraction accuracy
- [ ] Support for other countries' VAT forms
- [ ] Database integration for storing extractions
- [ ] Multi-language support
- [ ] Web UI for easy file uploads

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run tests and linting
6. Submit a pull request

## License

[Add your license here]

## Support

For issues and questions:
- Open an issue on GitHub
- Contact: [your-email@example.com]

---

Built with FastAPI, pdfplumber, and ❤️
