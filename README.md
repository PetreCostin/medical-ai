# Medical AI

This repository hosts projects and code for Medical AI, including API integration capabilities for interacting with external medical services.

## Features

- **API Integration**: Robust client for interacting with external medical APIs
- **Configuration Management**: JSON-based configuration with environment variable support
- **Error Handling**: Comprehensive error handling and logging
- **Automated Testing**: Full test suite with mocked HTTP responses
- **CI/CD**: Automated testing via GitHub Actions

## Installation

1. Clone the repository:
```bash
git clone https://github.com/PetreCostin/medical-ai.git
cd medical-ai
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your actual API credentials
```

## Configuration

### API Configuration

The API configuration is stored in `config/api_config.json`:

```json
{
  "base_url": "https://api.example.com",
  "endpoints": {
    "patients": "/v1/patients",
    "diagnoses": "/v1/diagnoses",
    "appointments": "/v1/appointments",
    "health_records": "/v1/health-records"
  },
  "timeout": 30,
  "max_retries": 3
}
```

### Environment Variables

Create a `.env` file based on `.env.example`:

```env
# API Configuration
API_KEY=your_api_key_here
API_SECRET=your_api_secret_here

# Optional: Override base URL from config
# API_BASE_URL=https://api.example.com

# Environment (development, staging, production)
ENVIRONMENT=development
```

## Usage

### Basic Example

```python
from src.api_client import APIClient, APIError

# Using context manager (recommended)
with APIClient() as client:
    try:
        # GET request - Fetch patients
        patients = client.get('patients', params={'limit': 10})
        print(f"Patients: {patients}")
        
        # POST request - Create a new patient
        new_patient = {
            'name': 'John Doe',
            'age': 35,
            'condition': 'Regular checkup'
        }
        result = client.post('patients', data=new_patient)
        print(f"Created patient: {result}")
        
    except APIError as e:
        print(f"API Error: {e}")
```

### Advanced Usage

```python
from src.api_client import APIClient

# Initialize with custom config path
client = APIClient(config_path='path/to/custom/config.json')

# GET request with query parameters
diagnoses = client.get('diagnoses', params={
    'patient_id': 123,
    'date_from': '2024-01-01',
    'date_to': '2024-12-31'
})

# POST request to create appointment
appointment_data = {
    'patient_id': 123,
    'doctor_id': 456,
    'datetime': '2024-02-15T10:00:00',
    'type': 'consultation'
}
result = client.post('appointments', data=appointment_data)

# Don't forget to close the client if not using context manager
client.close()
```

## Testing

The project includes comprehensive tests using pytest:

### Run all tests:
```bash
pytest tests/ -v
```

### Run tests with coverage:
```bash
pytest tests/ --cov=src --cov-report=html
```

### Run specific test file:
```bash
pytest tests/test_api_client.py -v
```

## Development

### Project Structure

```
medical-ai/
├── config/
│   └── api_config.json          # API configuration
├── src/
│   ├── app.py                   # Main application
│   └── api_client.py            # API client implementation
├── tests/
│   └── test_api_client.py       # API client tests
├── .github/
│   └── workflows/
│       └── api-tests.yml        # CI/CD workflow
├── .env.example                 # Environment variables template
├── requirements.txt             # Python dependencies
├── .gitignore                   # Git ignore rules
└── README.md                    # This file
```

### Adding New Endpoints

1. Update `config/api_config.json` with the new endpoint:
```json
{
  "endpoints": {
    "patients": "/v1/patients",
    "new_endpoint": "/v1/new-endpoint"
  }
}
```

2. Use the endpoint in your code:
```python
client.get('new_endpoint', params={'query': 'value'})
```

## CI/CD

The project uses GitHub Actions for continuous integration. Tests run automatically on:
- Push to `main` branch
- Push to `develop` branch
- Pull requests to `main` branch

The workflow tests against multiple Python versions (3.8, 3.9, 3.10, 3.11).

## Error Handling

The API client provides comprehensive error handling:

- **APIError**: Custom exception for all API-related errors
- **Timeout handling**: Configurable request timeouts
- **Connection errors**: Graceful handling of network issues
- **HTTP errors**: Proper handling of 4xx and 5xx responses
- **JSON parsing errors**: Safe handling of malformed responses

## Security

- Never commit `.env` files with real credentials
- Store sensitive data in environment variables
- Use the provided `.env.example` as a template
- API keys are automatically included in request headers

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the terms specified in the LICENSE file.