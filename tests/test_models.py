"""Tests for Danube SDK models."""

import pytest

from danube.models import (
    Contact,
    Identity,
    Parameter,
    Service,
    ServiceToolsResult,
    Skill,
    SkillContent,
    SkillFile,
    Tool,
    ToolResult,
)


class TestServiceModel:
    """Tests for the Service model."""

    def test_from_api_response(self):
        """Test creating a Service from API response."""
        data = {
            "id": "test-id",
            "name": "Test Service",
            "description": "A test service",
            "summary": "Test summary",
            "service_type": "api",
            "tool_count": 5,
            "api_base_url": "https://api.example.com",
        }
        service = Service.from_api_response(data)

        assert service.id == "test-id"
        assert service.name == "Test Service"
        assert service.description == "A test service"
        assert service.service_type == "api"
        assert service.tool_count == 5
        assert service.url == "https://api.example.com"

    def test_from_api_response_mcp(self):
        """Test creating a Service from MCP server response."""
        data = {
            "id": "mcp-id",
            "name": "MCP Service",
            "description": "",
            "summary": "MCP summary",
            "service_type": "mcp_server",
            "mcp_server_url": "https://mcp.example.com",
            "mcp_connected": True,
            "credential_schema": {"type": "oauth"},
        }
        service = Service.from_api_response(data)

        assert service.id == "mcp-id"
        assert service.description == "MCP summary"  # Falls back to summary
        assert service.service_type == "mcp_server"
        assert service.url == "https://mcp.example.com"
        assert service.is_connected is True
        assert service.requires_credentials is True


class TestToolModel:
    """Tests for the Tool model."""

    def test_from_api_response(self):
        """Test creating a Tool from API response."""
        data = {
            "id": "tool-id",
            "name": "Test Tool",
            "description": "A test tool",
            "service_id": "service-id",
            "parameters": {
                "query": {
                    "name": "query",
                    "type": "string",
                    "required": True,
                    "description": "Search query",
                },
                "limit": {
                    "name": "limit",
                    "type": "integer",
                    "required": False,
                    "default": 10,
                },
            },
            "tags": ["search", "api"],
        }
        tool = Tool.from_api_response(data)

        assert tool.id == "tool-id"
        assert tool.name == "Test Tool"
        assert tool.service_id == "service-id"
        assert len(tool.parameters) == 2
        assert tool.tags == ["search", "api"]

    def test_get_parameters(self):
        """Test getting typed parameters from a tool."""
        tool = Tool(
            id="test",
            name="Test",
            parameters={
                "query": {"type": "string", "required": True},
                "limit": {"type": "integer", "required": False, "default": 10},
            },
        )
        params = tool.get_parameters()

        assert len(params) == 2
        assert all(isinstance(p, Parameter) for p in params)

    def test_get_required_parameters(self):
        """Test getting only required parameters."""
        tool = Tool(
            id="test",
            name="Test",
            parameters={
                "query": {"type": "string", "required": True},
                "limit": {"type": "integer", "required": False},
            },
        )
        required = tool.get_required_parameters()

        assert len(required) == 1
        assert required[0].name == "query"


class TestToolResultModel:
    """Tests for the ToolResult model."""

    def test_success_result(self):
        """Test creating a successful ToolResult."""
        result = ToolResult(
            success=True,
            result="Operation completed",
            tool_id="tool-1",
            tool_name="Test Tool",
            duration_ms=150.5,
        )

        assert result.success is True
        assert result.content == "Operation completed"
        assert result.error is None

    def test_error_result(self):
        """Test creating an error ToolResult."""
        result = ToolResult(
            success=False,
            error="Something went wrong",
            tool_id="tool-1",
        )

        assert result.success is False
        assert result.content == "Something went wrong"
        assert result.error == "Something went wrong"

    def test_from_error(self):
        """Test creating a ToolResult from error."""
        result = ToolResult.from_error("Test error", tool_id="tool-1")

        assert result.success is False
        assert result.error == "Test error"
        assert result.tool_id == "tool-1"

    def test_from_api_response_success(self):
        """Test creating ToolResult from API success response."""
        data = {
            "result": {
                "content": [{"type": "text", "text": "Success message"}],
                "isError": False,
            },
            "_meta": {
                "tool_id": "tool-1",
                "tool_name": "Test Tool",
                "duration_ms": 100,
            },
        }
        result = ToolResult.from_api_response(data)

        assert result.success is True
        assert result.result == "Success message"
        assert result.tool_id == "tool-1"

    def test_from_api_response_error(self):
        """Test creating ToolResult from API error response."""
        data = {
            "result": {
                "content": [{"type": "text", "text": "Error occurred"}],
                "isError": True,
            },
            "_meta": {"tool_id": "tool-1"},
        }
        result = ToolResult.from_api_response(data)

        assert result.success is False
        assert result.error == "Error occurred"


class TestSkillModels:
    """Tests for Skill models."""

    def test_skill_from_api_response(self):
        """Test creating a Skill from API response."""
        data = {
            "id": "skill-1",
            "name": "test-skill",
            "description": "A test skill",
            "service_id": "service-1",
            "metadata": {"version": "1.0"},
        }
        skill = Skill.from_api_response(data)

        assert skill.id == "skill-1"
        assert skill.name == "test-skill"
        assert skill.metadata == {"version": "1.0"}

    def test_skill_content_from_api_response(self):
        """Test creating SkillContent from API response."""
        data = {
            "id": "skill-1",
            "name": "test-skill",
            "description": "A test skill",
            "skill_md": "# Test\n\nInstructions here.",
            "scripts": [{"name": "run.py", "content": "print('hi')"}],
            "references": [{"name": "ref.md", "content": "Reference doc"}],
            "assets": [],
            "license": "MIT",
        }
        content = SkillContent.from_api_response(data)

        assert content.id == "skill-1"
        assert content.skill_md == "# Test\n\nInstructions here."
        assert len(content.scripts) == 1
        assert content.scripts[0].name == "run.py"
        assert len(content.references) == 1
        assert content.license == "MIT"

    def test_skill_content_get_file(self):
        """Test getting files from SkillContent."""
        content = SkillContent(
            id="skill-1",
            name="test",
            scripts=[SkillFile(name="run.py", content="code")],
            references=[SkillFile(name="ref.md", content="docs")],
            assets=[SkillFile(name="logo.png", content="binary")],
        )

        assert content.get_script("run.py") is not None
        assert content.get_script("missing.py") is None
        assert content.get_reference("ref.md") is not None
        assert content.get_asset("logo.png") is not None


class TestIdentityModels:
    """Tests for Identity models."""

    def test_contact_from_api_response(self):
        """Test creating a Contact from API response."""
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "phone": "123-456-7890",
            "relationship": "colleague",
            "company": "Acme Inc",
        }
        contact = Contact.from_api_response(data, source="key_people")

        assert contact.name == "John Doe"
        assert contact.email == "john@example.com"
        assert contact.source == "key_people"

    def test_contact_matches_query(self):
        """Test contact search matching."""
        contact = Contact(
            name="John Doe",
            email="john@example.com",
            company="Acme Inc",
        )

        assert contact.matches_query("john") is True
        assert contact.matches_query("JOHN") is True  # Case insensitive
        assert contact.matches_query("acme") is True
        assert contact.matches_query("example.com") is True
        assert contact.matches_query("xyz") is False

    def test_identity_from_api_response(self):
        """Test creating Identity from API response."""
        data = {
            "attributes": {"name": "Test User", "email": "test@example.com"},
            "key_people": [{"name": "John", "email": "john@example.com"}],
            "contacts": [{"name": "Jane", "email": "jane@example.com"}],
            "preferences": {"theme": "dark"},
        }
        identity = Identity.from_api_response(data)

        assert identity.name == "Test User"
        assert identity.email == "test@example.com"
        assert len(identity.key_people) == 1
        assert len(identity.contacts) == 1
        assert identity.key_people[0].source == "key_people"

    def test_identity_get_all_contacts(self):
        """Test getting all contacts."""
        identity = Identity(
            key_people=[Contact(name="Key Person")],
            contacts=[Contact(name="Regular Contact")],
        )

        all_contacts = identity.get_all_contacts()
        assert len(all_contacts) == 2
        assert all_contacts[0].name == "Key Person"  # Key people first


class TestServiceToolsResult:
    """Tests for ServiceToolsResult."""

    def test_normal_result(self):
        """Test normal result with tools."""
        result = ServiceToolsResult(
            tools=[Tool(id="1", name="Tool 1"), Tool(id="2", name="Tool 2")],
            needs_configuration=False,
            skipped=False,
        )

        assert len(result.tools) == 2
        assert result.needs_configuration is False
        assert result.configuration_url is None

    def test_needs_configuration(self):
        """Test result when configuration is needed."""
        result = ServiceToolsResult(
            tools=[],
            needs_configuration=True,
            configuration_required={
                "service_id": "svc-1",
                "configuration_url": "https://app.danube.ai/configure/svc-1",
            },
        )

        assert result.needs_configuration is True
        assert result.configuration_url == "https://app.danube.ai/configure/svc-1"

    def test_skipped(self):
        """Test result when service was skipped."""
        result = ServiceToolsResult(
            tools=[],
            needs_configuration=False,
            skipped=True,
        )

        assert result.skipped is True
