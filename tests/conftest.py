"""Pytest configuration and fixtures for Danube SDK tests."""

import pytest
import respx
from httpx import Response

from danube import AsyncDanubeClient, DanubeClient


# Test API key
TEST_API_KEY = "dk_test_key_123456"
TEST_BASE_URL = "https://api.danubeai.com"


@pytest.fixture
def api_key():
    """Return a test API key."""
    return TEST_API_KEY


@pytest.fixture
def base_url():
    """Return the test base URL."""
    return TEST_BASE_URL


@pytest.fixture
def sync_client(api_key, base_url):
    """Create a synchronous Danube client for testing."""
    client = DanubeClient(api_key=api_key, base_url=base_url)
    yield client
    client.close()


@pytest.fixture
async def async_client(api_key, base_url):
    """Create an async Danube client for testing."""
    client = AsyncDanubeClient(api_key=api_key, base_url=base_url)
    yield client
    await client.close()


@pytest.fixture
def mock_services_response():
    """Mock response for listing services."""
    return [
        {
            "id": "service-1",
            "name": "Test Service 1",
            "description": "A test service",
            "summary": "Test summary",
            "service_type": "api",
            "tool_count": 5,
            "visibility": "public",
        },
        {
            "id": "service-2",
            "name": "Test Service 2",
            "description": "Another test service",
            "service_type": "mcp_server",
            "tool_count": 10,
            "mcp_connected": True,
        },
    ]


@pytest.fixture
def mock_tools_response():
    """Mock response for searching tools."""
    return [
        {
            "id": "tool-1",
            "name": "Test Tool 1",
            "description": "A test tool",
            "service_id": "service-1",
            "parameters": {
                "param1": {
                    "name": "param1",
                    "type": "string",
                    "required": True,
                }
            },
        },
        {
            "id": "tool-2",
            "name": "Test Tool 2",
            "description": "Another test tool",
            "service_id": "service-1",
            "parameters": {},
        },
    ]


@pytest.fixture
def mock_tool_result_success():
    """Mock successful tool execution response."""
    return {
        "status": "success",
        "result": "Tool executed successfully",
    }


@pytest.fixture
def mock_tool_result_error():
    """Mock failed tool execution response."""
    return {
        "status": "error",
        "error": "Tool execution failed",
    }


@pytest.fixture
def mock_skills_response():
    """Mock response for searching skills."""
    return [
        {
            "id": "skill-1",
            "name": "test-skill",
            "description": "A test skill",
            "metadata": {"version": "1.0"},
        },
    ]


@pytest.fixture
def mock_skill_content_response():
    """Mock response for getting skill content."""
    return {
        "id": "skill-1",
        "name": "test-skill",
        "description": "A test skill",
        "skill_md": "# Test Skill\n\nThis is a test skill.",
        "scripts": [{"name": "script.py", "content": "print('hello')"}],
        "references": [],
        "assets": [],
        "license": "MIT",
    }


@pytest.fixture
def mock_identity_response():
    """Mock response for getting identity."""
    return {
        "attributes": {
            "name": "Test User",
            "email": "test@example.com",
        },
        "key_people": [
            {
                "name": "John Doe",
                "email": "john@example.com",
                "relationship": "colleague",
            }
        ],
        "contacts": [
            {
                "name": "Jane Smith",
                "email": "jane@example.com",
            }
        ],
        "preferences": {},
    }


@pytest.fixture
def mocked_api(base_url):
    """Set up respx mocking for the API."""
    with respx.mock(base_url=base_url, assert_all_called=False) as mock:
        yield mock
