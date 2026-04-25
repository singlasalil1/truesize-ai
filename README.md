# Size Recommendation Service

A minimal FastAPI backend that provides clothing size recommendations based on body measurements.

## Features

- BMI-based size recommendation
- Brand-specific fit adjustments (currently supports Zara)
- CORS-enabled for Chrome extension integration
- Modular, clean code structure
- Easy to extend

## Project Structure

```
.
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and routes
│   ├── models.py        # Pydantic models for request/response
│   └── size_logic.py    # Size recommendation logic
├── requirements.txt
└── README.md
```

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

Start the server with:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API Endpoint

### POST /recommend-size

Recommends a clothing size based on body measurements.

**Request:**
```json
{
  "height": 175,
  "weight": 70,
  "brand": "H&M",
  "fit_preference": "regular"
}
```

**Response:**
```json
{
  "recommended_size": "M",
  "confidence": 0.8,
  "reason": "Based on BMI (22.86)"
}
```

## Size Mapping

Sizes are determined by BMI:
- **S**: BMI < 18.5
- **M**: BMI 18.5-24.9
- **L**: BMI 25-29.9
- **XL**: BMI ≥ 30

## Brand Adjustments

- **Zara**: Increases size by one level (runs small)
- Other brands: No adjustment

## Testing with cURL

```bash
curl -X POST "http://localhost:8000/recommend-size" \
  -H "Content-Type: application/json" \
  -d '{
    "height": 175,
    "weight": 70,
    "brand": "Zara",
    "fit_preference": "regular"
  }'
```

## Chrome Extension Integration

This backend is designed to work with the TrueSize Chrome extension (see `/extension` folder).

### CORS Configuration

The API includes CORS middleware to allow requests from browser extensions:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # Allows all origins (for development)
    allow_credentials=True,
    allow_methods=["*"],      # Allows GET, POST, OPTIONS, etc.
    allow_headers=["*"],      # Allows all headers
)
```

**For production**, restrict `allow_origins` to specific domains:
```python
allow_origins=["https://yourdomain.com", "chrome-extension://your-extension-id"]
```

### Testing CORS

Verify OPTIONS requests work:
```bash
curl -X OPTIONS http://localhost:8000/recommend-size \
  -H "Origin: chrome-extension://example" \
  -H "Access-Control-Request-Method: POST" \
  -v
```

You should see `200 OK` (not `405 Method Not Allowed`).

## Future Enhancements

- Add more brand-specific adjustments
- Incorporate fit preference into recommendations
- Add height-based adjustments
- Support for different measurement units
- Machine learning-based recommendations
