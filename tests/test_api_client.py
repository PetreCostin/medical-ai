"""
Test suite for API Client.

This module contains integration tests for the API client,
including mocked HTTP responses for testing without external dependencies.
"""

import json
import os
import pytest
import responses
from pathlib import Path
from unittest.mock import patch, mock_open

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from api_client import APIClient, APIError


@pytest.fixture
def mock_config():
    """Fixture providing mock API configuration."""
    return {
        "base_url": "https://api.example.com",
        "endpoints": {
            "patients": "/v1/patients",
            "diagnoses": "/v1/diagnoses"
        },
        "timeout": 30,
        "max_retries": 3
    }


@pytest.fixture
def mock_env_vars(monkeypatch):
    """Fixture to set up environment variables."""
    monkeypatch.setenv('API_KEY', 'test_api_key_123')
    monkeypatch.setenv('API_BASE_URL', 'https://api.example.com')


@pytest.fixture
def api_client(mock_config, mock_env_vars, tmp_path):
    """Fixture providing an initialized API client."""
    # Create temporary config file
    config_file = tmp_path / "api_config.json"
    with open(config_file, 'w') as f:
        json.dump(mock_config, f)
    
    client = APIClient(config_path=str(config_file))
    yield client
    client.close()


class TestAPIClientInitialization:
    """Tests for API client initialization."""
    
    def test_init_with_config_path(self, mock_config, mock_env_vars, tmp_path):
        """Test initialization with explicit config path."""
        config_file = tmp_path / "api_config.json"
        with open(config_file, 'w') as f:
            json.dump(mock_config, f)
        
        client = APIClient(config_path=str(config_file))
        
        assert client.base_url == "https://api.example.com"
        assert client.api_key == "test_api_key_123"
        assert client.timeout == 30
        assert client.max_retries == 3
        client.close()
    
    def test_init_missing_config_file(self, mock_env_vars):
        """Test initialization with non-existent config file."""
        with pytest.raises(APIError) as exc_info:
            APIClient(config_path="/nonexistent/path/config.json")
        
        assert "Configuration file not found" in str(exc_info.value)
    
    def test_init_invalid_json(self, mock_env_vars, tmp_path):
        """Test initialization with invalid JSON config."""
        config_file = tmp_path / "invalid_config.json"
        with open(config_file, 'w') as f:
            f.write("{ invalid json }")
        
        with pytest.raises(APIError) as exc_info:
            APIClient(config_path=str(config_file))
        
        assert "Invalid JSON" in str(exc_info.value)
    
    def test_init_without_api_key(self, mock_config, tmp_path, monkeypatch):
        """Test initialization without API key in environment."""
        # Remove API_KEY from environment
        monkeypatch.delenv('API_KEY', raising=False)
        
        config_file = tmp_path / "api_config.json"
        with open(config_file, 'w') as f:
            json.dump(mock_config, f)
        
        # Should not raise error, but log warning
        client = APIClient(config_path=str(config_file))
        assert client.api_key is None
        client.close()


class TestAPIClientGETRequests:
    """Tests for GET requests."""
    
    @responses.activate
    def test_get_success(self, api_client):
        """Test successful GET request."""
        # Mock the API response
        responses.add(
            responses.GET,
            "https://api.example.com/v1/patients",
            json={"patients": [{"id": 1, "name": "John Doe"}]},
            status=200
        )
        
        result = api_client.get('patients')
        
        assert result == {"patients": [{"id": 1, "name": "John Doe"}]}
        assert len(responses.calls) == 1
    
    @responses.activate
    def test_get_with_params(self, api_client):
        """Test GET request with query parameters."""
        responses.add(
            responses.GET,
            "https://api.example.com/v1/patients",
            json={"patients": []},
            status=200
        )
        
        api_client.get('patients', params={'limit': 10, 'offset': 0})
        
        # Verify query params were sent
        assert len(responses.calls) == 1
        assert 'limit=10' in responses.calls[0].request.url
        assert 'offset=0' in responses.calls[0].request.url
    
    @responses.activate
    def test_get_http_error(self, api_client):
        """Test GET request with HTTP error response."""
        responses.add(
            responses.GET,
            "https://api.example.com/v1/patients",
            json={"error": "Not found"},
            status=404
        )
        
        with pytest.raises(APIError) as exc_info:
            api_client.get('patients')
        
        assert "HTTP error occurred" in str(exc_info.value)
    
    @responses.activate
    def test_get_timeout(self, api_client):
        """Test GET request timeout."""
        import requests as req_module
        
        responses.add(
            responses.GET,
            "https://api.example.com/v1/patients",
            body=req_module.exceptions.Timeout("Request timed out")
        )
        
        with pytest.raises(APIError) as exc_info:
            api_client.get('patients')
        
        assert "timeout" in str(exc_info.value).lower()
    
    def test_get_invalid_endpoint(self, api_client):
        """Test GET request to non-existent endpoint."""
        with pytest.raises(APIError) as exc_info:
            api_client.get('nonexistent_endpoint')
        
        assert "Endpoint 'nonexistent_endpoint' not found" in str(exc_info.value)


class TestAPIClientPOSTRequests:
    """Tests for POST requests."""
    
    @responses.activate
    def test_post_success(self, api_client):
        """Test successful POST request."""
        responses.add(
            responses.POST,
            "https://api.example.com/v1/patients",
            json={"id": 123, "name": "Jane Doe", "created": True},
            status=201
        )
        
        data = {"name": "Jane Doe", "age": 30}
        result = api_client.post('patients', data=data)
        
        assert result["id"] == 123
        assert result["created"] is True
        assert len(responses.calls) == 1
    
    @responses.activate
    def test_post_with_data(self, api_client):
        """Test POST request with JSON data."""
        responses.add(
            responses.POST,
            "https://api.example.com/v1/patients",
            json={"success": True},
            status=200
        )
        
        data = {
            "name": "Test Patient",
            "age": 45,
            "conditions": ["diabetes", "hypertension"]
        }
        api_client.post('patients', data=data)
        
        # Verify request body
        assert len(responses.calls) == 1
        request_body = json.loads(responses.calls[0].request.body)
        assert request_body["name"] == "Test Patient"
        assert request_body["age"] == 45
    
    @responses.activate
    def test_post_http_error(self, api_client):
        """Test POST request with HTTP error response."""
        responses.add(
            responses.POST,
            "https://api.example.com/v1/patients",
            json={"error": "Bad request", "message": "Invalid data"},
            status=400
        )
        
        with pytest.raises(APIError) as exc_info:
            api_client.post('patients', data={"invalid": "data"})
        
        assert "HTTP error occurred" in str(exc_info.value)
    
    @responses.activate
    def test_post_connection_error(self, api_client):
        """Test POST request with connection error."""
        import requests as req_module
        
        responses.add(
            responses.POST,
            "https://api.example.com/v1/patients",
            body=req_module.exceptions.ConnectionError("Connection failed")
        )
        
        with pytest.raises(APIError) as exc_info:
            api_client.post('patients', data={"test": "data"})
        
        assert "Connection error" in str(exc_info.value)


class TestAPIClientContextManager:
    """Tests for context manager functionality."""
    
    def test_context_manager(self, mock_config, mock_env_vars, tmp_path):
        """Test using API client as context manager."""
        config_file = tmp_path / "api_config.json"
        with open(config_file, 'w') as f:
            json.dump(mock_config, f)
        
        with APIClient(config_path=str(config_file)) as client:
            assert client.session is not None
        
        # Session should be closed after exiting context
        # Note: We can't directly test if session is closed, but we trust the implementation


class TestAPIClientErrorHandling:
    """Tests for error handling."""
    
    @responses.activate
    def test_handle_non_json_error_response(self, api_client):
        """Test handling of non-JSON error response."""
        responses.add(
            responses.GET,
            "https://api.example.com/v1/patients",
            body="Internal Server Error",
            status=500
        )
        
        with pytest.raises(APIError) as exc_info:
            api_client.get('patients')
        
        assert "HTTP error occurred" in str(exc_info.value)
    
    @responses.activate
    def test_handle_empty_response(self, api_client):
        """Test handling of empty response body."""
        responses.add(
            responses.GET,
            "https://api.example.com/v1/patients",
            body="",
            status=200
        )
        
        result = api_client.get('patients')
        
        # Should return empty dict for non-JSON response
        assert result == {}


class TestAPIClientConfiguration:
    """Tests for configuration handling."""
    
    def test_base_url_from_env_override(self, mock_config, tmp_path, monkeypatch):
        """Test that environment variable overrides config base URL."""
        monkeypatch.setenv('API_BASE_URL', 'https://override.example.com')
        monkeypatch.setenv('API_KEY', 'test_key')
        
        config_file = tmp_path / "api_config.json"
        with open(config_file, 'w') as f:
            json.dump(mock_config, f)
        
        client = APIClient(config_path=str(config_file))
        
        assert client.base_url == "https://override.example.com"
        client.close()
    
    def test_base_url_from_config(self, mock_config, tmp_path, monkeypatch):
        """Test base URL from config when no env override."""
        # Don't set API_BASE_URL env var
        monkeypatch.setenv('API_KEY', 'test_key')
        monkeypatch.delenv('API_BASE_URL', raising=False)
        
        config_file = tmp_path / "api_config.json"
        with open(config_file, 'w') as f:
            json.dump(mock_config, f)
        
        client = APIClient(config_path=str(config_file))
        
        assert client.base_url == "https://api.example.com"
        client.close()
