"""
API Client for Medical AI application.

This module provides a client for interacting with external medical APIs,
handling authentication, requests, and error management.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path

import requests
from dotenv import load_dotenv


# Set up logger without configuring basicConfig to avoid conflicts
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


class APIError(Exception):
    """Custom exception for API-related errors."""
    pass


class APIClient:
    """
    Client for interacting with external medical APIs.
    
    This client handles GET and POST requests with proper error handling,
    authentication, and configuration management.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the API client.
        
        Args:
            config_path: Path to the API configuration JSON file.
                        Defaults to 'config/api_config.json' in project root.
        """
        # Load configuration
        if config_path is None:
            project_root = Path(__file__).parent.parent
            config_path = project_root / "config" / "api_config.json"
        
        self.config = self._load_config(config_path)
        
        # Get base URL from environment variable or config
        self.base_url = os.getenv('API_BASE_URL', self.config.get('base_url'))
        
        # Get API key from environment
        self.api_key = os.getenv('API_KEY')
        if not self.api_key:
            logger.warning("API_KEY not found in environment variables")
        
        # Get other settings
        self.timeout = self.config.get('timeout', 30)
        self.max_retries = self.config.get('max_retries', 3)
        
        # Setup session for connection pooling
        self.session = requests.Session()
        if self.api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            })
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """
        Load API configuration from JSON file.
        
        Args:
            config_path: Path to configuration file.
            
        Returns:
            Configuration dictionary.
            
        Raises:
            APIError: If configuration file cannot be loaded.
        """
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise APIError(f"Configuration file not found: {config_path}")
        except json.JSONDecodeError as e:
            raise APIError(f"Invalid JSON in configuration file: {e}")
    
    def _get_endpoint_url(self, endpoint_key: str) -> str:
        """
        Get full URL for an endpoint.
        
        Args:
            endpoint_key: Key for endpoint in config (e.g., 'patients').
            
        Returns:
            Full endpoint URL.
            
        Raises:
            APIError: If endpoint not found in configuration.
        """
        endpoints = self.config.get('endpoints', {})
        if endpoint_key not in endpoints:
            raise APIError(f"Endpoint '{endpoint_key}' not found in configuration")
        
        endpoint_path = endpoints[endpoint_key]
        return f"{self.base_url}{endpoint_path}"
    
    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """
        Handle API response and errors.
        
        Args:
            response: Response object from requests.
            
        Returns:
            Parsed JSON response.
            
        Raises:
            APIError: If response indicates an error.
        """
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP error occurred: {e}"
            try:
                error_detail = response.json()
                error_msg += f" - {error_detail}"
            except json.JSONDecodeError:
                error_msg += f" - {response.text}"
            
            logger.error(error_msg)
            raise APIError(error_msg)
        
        try:
            return response.json()
        except json.JSONDecodeError:
            # Return empty dict if no JSON body
            return {}
    
    def get(self, endpoint_key: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Perform a GET request to the specified endpoint.
        
        Args:
            endpoint_key: Key for endpoint in config (e.g., 'patients').
            params: Optional query parameters.
            
        Returns:
            API response as dictionary.
            
        Raises:
            APIError: If request fails.
        """
        url = self._get_endpoint_url(endpoint_key)
        
        try:
            logger.info(f"GET request to {url}")
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )
            return self._handle_response(response)
        
        except requests.exceptions.Timeout:
            error_msg = f"Request timeout after {self.timeout} seconds"
            logger.error(error_msg)
            raise APIError(error_msg)
        
        except requests.exceptions.ConnectionError as e:
            error_msg = f"Connection error: {e}"
            logger.error(error_msg)
            raise APIError(error_msg)
        
        except requests.exceptions.RequestException as e:
            error_msg = f"Request failed: {e}"
            logger.error(error_msg)
            raise APIError(error_msg)
    
    def post(self, endpoint_key: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Perform a POST request to the specified endpoint.
        
        Args:
            endpoint_key: Key for endpoint in config (e.g., 'patients').
            data: Optional data to send in request body.
            
        Returns:
            API response as dictionary.
            
        Raises:
            APIError: If request fails.
        """
        url = self._get_endpoint_url(endpoint_key)
        
        try:
            logger.info(f"POST request to {url}")
            response = self.session.post(
                url,
                json=data,
                timeout=self.timeout
            )
            return self._handle_response(response)
        
        except requests.exceptions.Timeout:
            error_msg = f"Request timeout after {self.timeout} seconds"
            logger.error(error_msg)
            raise APIError(error_msg)
        
        except requests.exceptions.ConnectionError as e:
            error_msg = f"Connection error: {e}"
            logger.error(error_msg)
            raise APIError(error_msg)
        
        except requests.exceptions.RequestException as e:
            error_msg = f"Request failed: {e}"
            logger.error(error_msg)
            raise APIError(error_msg)
    
    def close(self):
        """Close the session and cleanup resources."""
        self.session.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Example usage
if __name__ == "__main__":
    # Using context manager
    with APIClient() as client:
        try:
            # Example GET request
            patients = client.get('patients', params={'limit': 10})
            print(f"Patients: {patients}")
            
            # Example POST request
            new_patient = {
                'name': 'John Doe',
                'age': 35,
                'condition': 'Regular checkup'
            }
            result = client.post('patients', data=new_patient)
            print(f"Created patient: {result}")
            
        except APIError as e:
            print(f"API Error: {e}")
