"""
AWS Lambda Handler for Air Quality API
Uses Mangum to adapt FastAPI for AWS Lambda + API Gateway
"""

import os
import json
import sys
from pathlib import Path

# Add project directories to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "api_functions"))
sys.path.insert(0, str(project_root / "core"))
sys.path.insert(0, str(project_root / "NO2"))
sys.path.insert(0, str(project_root / "O3"))
sys.path.insert(0, str(project_root / "Temperature2m"))
sys.path.insert(0, str(project_root / "Humidity"))
sys.path.insert(0, str(project_root / "Wind2m"))
sys.path.insert(0, str(project_root / "WindDirection"))
sys.path.insert(0, str(project_root / "Precipitation"))
sys.path.insert(0, str(project_root / "Pressure"))
sys.path.insert(0, str(project_root / "FIRMS"))

# Import credentials from environment variables (AWS Secrets Manager)
def load_credentials_from_env():
    """Load credentials from environment variables set by AWS"""
    # These will be injected by AWS Secrets Manager or environment variables
    credentials = {
        'NASA_EARTHDATA_USERNAME': os.environ.get('NASA_EARTHDATA_USERNAME', ''),
        'NASA_EARTHDATA_PASSWORD': os.environ.get('NASA_EARTHDATA_PASSWORD', ''),
        'OPENAQ_API_KEY': os.environ.get('OPENAQ_API_KEY', ''),
        'NASA_FIRMS_API_KEY': os.environ.get('NASA_FIRMS_API_KEY', ''),
    }

    # Set environment variables that modules might expect
    for key, value in credentials.items():
        if value:
            os.environ[key] = value

    return credentials

# Load credentials before importing the main app
credentials = load_credentials_from_env()

# Now import the FastAPI app
from main import app
from mangum import Mangum

# Configure Mangum handler with proper API Gateway integration
handler = Mangum(
    app,
    lifespan="off",  # Lambda manages lifecycle
    api_gateway_base_path="/"
)

def lambda_handler(event, context):
    """
    AWS Lambda entry point

    Args:
        event: API Gateway event
        context: Lambda context object

    Returns:
        API Gateway response format
    """

    # Log the incoming event for debugging (remove in production)
    if os.environ.get('DEBUG', 'false').lower() == 'true':
        print(f"Event: {json.dumps(event, default=str)}")

    # Handle warm-up calls from CloudWatch Events
    if event.get('source') == 'serverless-plugin-warmup':
        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'Lambda is warm'})
        }

    # Process the request through Mangum/FastAPI
    try:
        response = handler(event, context)
        return response
    except Exception as e:
        # Log error
        print(f"Error processing request: {str(e)}")

        # Return error response
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e) if os.environ.get('DEBUG', 'false').lower() == 'true' else 'An error occurred processing your request'
            })
        }

# Health check function for direct invocation
def health_check(event=None, context=None):
    """Direct health check for Lambda"""
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps({
            'status': 'healthy',
            'handler': 'lambda',
            'credentials_loaded': bool(credentials.get('NASA_EARTHDATA_USERNAME')),
            'version': '2.0.0'
        })
    }