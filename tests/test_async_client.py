"""Tests for the async Danube client."""

import pytest
import respx
from httpx import Response

from danube import AsyncDanubeClient
from danube.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


@pytest.mark.asyncio
class TestAsyncDanubeClient:
    """Tests for AsyncDanubeClient."""

    async def test_client_initialization(self, api_key, base_url):
        """Test client initialization."""
        client = AsyncDanubeClient(api_key=api_key, base_url=base_url)
        assert client._config.api_key == api_key
        assert client._config.base_url == base_url
        await client.close()

    async def test_client_initialization_missing_key(self):
        """Test client raises error without API key."""
        with pytest.raises(ValueError, match="API key required"):
            AsyncDanubeClient(api_key="")

    async def test_client_context_manager(self, api_key, base_url):
        """Test client as async context manager."""
        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            assert client is not None
        # Client should be closed after exiting context


@pytest.mark.asyncio
class TestServicesResource:
    """Tests for the services resource."""

    async def test_list_services(
        self, api_key, base_url, mock_services_response, mocked_api
    ):
        """Test listing services."""
        mocked_api.get("/v1/services").mock(
            return_value=Response(200, json=mock_services_response)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            services = await client.services.list()

        assert len(services) == 2
        assert services[0].name == "Test Service 1"
        assert services[1].service_type == "mcp_server"

    async def test_list_services_with_query(
        self, api_key, base_url, mock_services_response, mocked_api
    ):
        """Test listing services with search query."""
        mocked_api.get("/v1/services").mock(
            return_value=Response(200, json=mock_services_response[:1])
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            services = await client.services.list(query="Test", limit=1)

        assert len(services) == 1

    async def test_get_service(self, api_key, base_url, mock_services_response, mocked_api):
        """Test getting a single service."""
        service_data = mock_services_response[0]
        mocked_api.get("/v1/services/service-1").mock(
            return_value=Response(200, json=service_data)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            service = await client.services.get("service-1")

        assert service.id == "service-1"
        assert service.name == "Test Service 1"

    async def test_get_service_not_found(self, api_key, base_url, mocked_api):
        """Test getting a non-existent service."""
        mocked_api.get("/v1/services/invalid").mock(
            return_value=Response(404, json={"detail": "Service not found"})
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(NotFoundError):
                await client.services.get("invalid")

    async def test_get_service_tools(
        self, api_key, base_url, mock_tools_response, mocked_api
    ):
        """Test getting tools for a service."""
        mocked_api.get("/v1/services/service-1/tools").mock(
            return_value=Response(200, json=mock_tools_response)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            result = await client.services.get_tools("service-1")

        assert len(result.tools) == 2
        assert result.needs_configuration is False

    async def test_get_service_tools_needs_config(self, api_key, base_url, mocked_api):
        """Test getting tools when configuration is needed."""
        mocked_api.get("/v1/services/service-1/tools").mock(
            return_value=Response(
                200,
                json={
                    "needs_configuration": True,
                    "configuration_info": {
                        "service_name": "Test Service",
                        "message": "Configure credentials",
                        "configuration_url": "https://app.danube.ai/configure/1",
                    },
                },
            )
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            result = await client.services.get_tools("service-1")

        assert result.needs_configuration is True
        assert result.configuration_url == "https://app.danube.ai/configure/1"
        assert len(result.tools) == 0


@pytest.mark.asyncio
class TestToolsResource:
    """Tests for the tools resource."""

    async def test_search_tools(
        self, api_key, base_url, mock_tools_response, mocked_api
    ):
        """Test searching for tools."""
        mocked_api.get("/v1/tools/search").mock(
            return_value=Response(200, json=mock_tools_response)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            tools = await client.tools.search("test")

        assert len(tools) == 2
        assert tools[0].name == "Test Tool 1"

    async def test_execute_tool_by_id(
        self, api_key, base_url, mock_tool_result_success, mocked_api
    ):
        """Test executing a tool by ID."""
        mocked_api.post("/v1/tools/call/tool-1").mock(
            return_value=Response(200, json=mock_tool_result_success)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            result = await client.tools.execute(
                tool_id="tool-1", parameters={"key": "value"}
            )

        assert result.success is True
        assert result.result == "Tool executed successfully"

    async def test_execute_tool_by_name(
        self, api_key, base_url, mock_tools_response, mock_tool_result_success, mocked_api
    ):
        """Test executing a tool by name."""
        # First, search for the tool
        mocked_api.get("/v1/tools/search").mock(
            return_value=Response(200, json=mock_tools_response)
        )
        # Then execute it
        mocked_api.post("/v1/tools/call/tool-1").mock(
            return_value=Response(200, json=mock_tool_result_success)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            result = await client.tools.execute(tool_name="Test Tool 1")

        assert result.success is True

    async def test_execute_tool_missing_identifier(self, api_key, base_url):
        """Test executing a tool without ID or name."""
        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(ValidationError):
                await client.tools.execute()

    async def test_execute_tool_not_found(self, api_key, base_url, mocked_api):
        """Test executing a non-existent tool."""
        mocked_api.get("/v1/tools/search").mock(return_value=Response(200, json=[]))

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(NotFoundError):
                await client.tools.execute(tool_name="NonExistent Tool")


@pytest.mark.asyncio
class TestSkillsResource:
    """Tests for the skills resource."""

    async def test_search_skills(
        self, api_key, base_url, mock_skills_response, mocked_api
    ):
        """Test searching for skills."""
        mocked_api.get("/v1/skills/search").mock(
            return_value=Response(200, json=mock_skills_response)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            skills = await client.skills.search("test")

        assert len(skills) == 1
        assert skills[0].name == "test-skill"

    async def test_get_skill_by_id(
        self, api_key, base_url, mock_skill_content_response, mocked_api
    ):
        """Test getting a skill by ID."""
        mocked_api.get("/v1/skills/skill-1").mock(
            return_value=Response(200, json=mock_skill_content_response)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            skill = await client.skills.get(skill_id="skill-1")

        assert skill.id == "skill-1"
        assert skill.name == "test-skill"
        assert "Test Skill" in skill.skill_md

    async def test_get_skill_missing_identifier(self, api_key, base_url):
        """Test getting a skill without ID or name."""
        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(ValidationError):
                await client.skills.get()


@pytest.mark.asyncio
class TestIdentityResource:
    """Tests for the identity resource."""

    async def test_get_identity(
        self, api_key, base_url, mock_identity_response, mocked_api
    ):
        """Test getting user identity."""
        mocked_api.get("/v1/identity/api").mock(
            return_value=Response(200, json=mock_identity_response)
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            identity = await client.identity.get()

        assert identity.name == "Test User"
        assert identity.email == "test@example.com"
        assert len(identity.key_people) == 1
        assert len(identity.contacts) == 1



@pytest.mark.asyncio
class TestErrorHandling:
    """Tests for error handling."""

    async def test_authentication_error(self, api_key, base_url, mocked_api):
        """Test handling of authentication errors."""
        mocked_api.get("/v1/services").mock(
            return_value=Response(401, json={"detail": "Invalid API key"})
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(AuthenticationError):
                await client.services.list()

    async def test_not_found_error(self, api_key, base_url, mocked_api):
        """Test handling of not found errors."""
        mocked_api.get("/v1/services/invalid").mock(
            return_value=Response(404, json={"detail": "Not found"})
        )

        async with AsyncDanubeClient(api_key=api_key, base_url=base_url) as client:
            with pytest.raises(NotFoundError):
                await client.services.get("invalid")
