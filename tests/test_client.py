"""Tests for the synchronous Danube client."""

import pytest
import respx
from httpx import Response

from danube import DanubeClient
from danube.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestDanubeClient:
    """Tests for DanubeClient."""

    def test_client_initialization(self, api_key, base_url):
        """Test client initialization."""
        client = DanubeClient(api_key=api_key, base_url=base_url)
        assert client._async_client._config.api_key == api_key
        assert client._async_client._config.base_url == base_url
        client.close()

    def test_client_initialization_missing_key(self):
        """Test client raises error without API key."""
        with pytest.raises(ValueError, match="API key required"):
            DanubeClient(api_key="")

    def test_client_context_manager(self, api_key, base_url):
        """Test client as context manager."""
        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            assert client is not None
        # Client should be closed after exiting context


class TestSyncServicesResource:
    """Tests for the synchronous services resource."""

    def test_list_services(
        self, api_key, base_url, mock_services_response, mocked_api
    ):
        """Test listing services."""
        mocked_api.get("/v1/services").mock(
            return_value=Response(200, json=mock_services_response)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            services = client.services.list()

        assert len(services) == 2
        assert services[0].name == "Test Service 1"

    def test_get_service(
        self, api_key, base_url, mock_services_response, mocked_api
    ):
        """Test getting a single service."""
        service_data = mock_services_response[0]
        mocked_api.get("/v1/services/service-1").mock(
            return_value=Response(200, json=service_data)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            service = client.services.get("service-1")

        assert service.id == "service-1"
        assert service.name == "Test Service 1"

    def test_get_service_tools(
        self, api_key, base_url, mock_tools_response, mocked_api
    ):
        """Test getting tools for a service."""
        mocked_api.get("/v1/services/service-1/tools").mock(
            return_value=Response(200, json=mock_tools_response)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            result = client.services.get_tools("service-1")

        assert len(result.tools) == 2


class TestSyncToolsResource:
    """Tests for the synchronous tools resource."""

    def test_search_tools(
        self, api_key, base_url, mock_tools_response, mocked_api
    ):
        """Test searching for tools."""
        mocked_api.get("/v1/tools/search").mock(
            return_value=Response(200, json=mock_tools_response)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            tools = client.tools.search("test")

        assert len(tools) == 2
        assert tools[0].name == "Test Tool 1"

    def test_execute_tool_by_id(
        self, api_key, base_url, mock_tool_result_success, mocked_api
    ):
        """Test executing a tool by ID."""
        mocked_api.post("/v1/tools/call/tool-1").mock(
            return_value=Response(200, json=mock_tool_result_success)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            result = client.tools.execute(
                tool_id="tool-1", parameters={"key": "value"}
            )

        assert result.success is True
        assert result.result == "Tool executed successfully"

    def test_execute_tool_missing_identifier(self, api_key, base_url):
        """Test executing a tool without ID or name."""
        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(ValidationError):
                client.tools.execute()


class TestSyncSkillsResource:
    """Tests for the synchronous skills resource."""

    def test_search_skills(
        self, api_key, base_url, mock_skills_response, mocked_api
    ):
        """Test searching for skills."""
        mocked_api.get("/v1/skills/search").mock(
            return_value=Response(200, json=mock_skills_response)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            skills = client.skills.search("test")

        assert len(skills) == 1
        assert skills[0].name == "test-skill"

    def test_get_skill_by_id(
        self, api_key, base_url, mock_skill_content_response, mocked_api
    ):
        """Test getting a skill by ID."""
        mocked_api.get("/v1/skills/skill-1").mock(
            return_value=Response(200, json=mock_skill_content_response)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            skill = client.skills.get(skill_id="skill-1")

        assert skill.id == "skill-1"
        assert skill.name == "test-skill"


class TestSyncIdentityResource:
    """Tests for the synchronous identity resource."""

    def test_get_identity(
        self, api_key, base_url, mock_identity_response, mocked_api
    ):
        """Test getting user identity."""
        mocked_api.get("/v1/identity/api").mock(
            return_value=Response(200, json=mock_identity_response)
        )

        with DanubeClient(api_key=api_key, base_url=base_url) as client:
            identity = client.identity.get()

        assert identity.name == "Test User"
        assert identity.email == "test@example.com"

