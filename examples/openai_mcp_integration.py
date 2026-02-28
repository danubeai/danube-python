"""
OpenAI with Danube MCP Server Integration

This example demonstrates how to connect OpenAI to the Danube MCP Server
using the Model Context Protocol. This allows GPT models to access Danube
tools through a standardized MCP interface.

Prerequisites:
    pip install openai httpx

Usage:
    export DANUBE_API_KEY="dk_your_key"
    export OPENAI_API_KEY="sk_your_key"
    python openai_mcp_integration.py
"""

import json
import os
from typing import Any, Dict, List, Optional

import httpx
from openai import OpenAI


class DanubeMCPClient:
    """Client for connecting to Danube MCP Server via HTTP.

    The Danube MCP Server exposes tools via the Model Context Protocol,
    which uses JSON-RPC 2.0 over HTTP/SSE.

    Example:
        client = DanubeMCPClient(api_key="dk_...")
        tools = client.list_tools()
        result = client.call_tool("search_tools", {"query": "email"})
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        mcp_url: str = "https://mcp.danubeai.com/mcp",
        timeout: float = 60.0,
    ):
        """Initialize the MCP client.

        Args:
            api_key: Danube API key (or set DANUBE_API_KEY env var)
            mcp_url: URL of the Danube MCP Server
            timeout: Request timeout in seconds
        """
        self.api_key = api_key or os.environ.get("DANUBE_API_KEY")
        if not self.api_key:
            raise ValueError("API key required. Set DANUBE_API_KEY or pass api_key.")

        self.mcp_url = mcp_url
        self.timeout = timeout
        self.headers = {
            "danube-api-key": self.api_key,
            "Content-Type": "application/json",
        }
        self._request_id = 0

    def _next_id(self) -> int:
        """Generate next request ID for JSON-RPC."""
        self._request_id += 1
        return self._request_id

    def _make_request(self, method: str, params: Optional[Dict] = None) -> Dict:
        """Make a JSON-RPC request to the MCP server.

        Args:
            method: MCP method name (e.g., "tools/list", "tools/call")
            params: Optional parameters for the method

        Returns:
            Result from the MCP server

        Raises:
            Exception: If the request fails or returns an error
        """
        payload = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": method,
        }
        if params:
            payload["params"] = params

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                self.mcp_url,
                headers=self.headers,
                json=payload,
            )
            response.raise_for_status()
            result = response.json()

            if "error" in result:
                error = result["error"]
                raise Exception(f"MCP Error [{error.get('code')}]: {error.get('message')}")

            return result.get("result", {})

    def list_tools(self) -> List[Dict]:
        """List all available tools from the MCP server.

        Returns:
            List of tool definitions with name, description, and input schema
        """
        result = self._make_request("tools/list")
        return result.get("tools", [])

    def call_tool(self, name: str, arguments: Optional[Dict] = None) -> Dict:
        """Call a tool on the MCP server.

        Args:
            name: Name of the tool to call
            arguments: Arguments to pass to the tool

        Returns:
            Tool execution result
        """
        result = self._make_request("tools/call", {
            "name": name,
            "arguments": arguments or {},
        })
        return result

    def list_resources(self) -> List[Dict]:
        """List available MCP resources.

        Returns:
            List of resource definitions
        """
        result = self._make_request("resources/list")
        return result.get("resources", [])

    def read_resource(self, uri: str) -> Dict:
        """Read an MCP resource by URI.

        Args:
            uri: Resource URI (e.g., "identity://user")

        Returns:
            Resource content
        """
        result = self._make_request("resources/read", {"uri": uri})
        return result


def mcp_tool_to_openai_function(mcp_tool: Dict) -> Dict:
    """Convert an MCP tool definition to OpenAI function format.

    Args:
        mcp_tool: MCP tool definition with name, description, inputSchema

    Returns:
        OpenAI function definition
    """
    input_schema = mcp_tool.get("inputSchema", {})

    # Ensure we have a valid parameters object
    if not input_schema or input_schema.get("type") != "object":
        input_schema = {
            "type": "object",
            "properties": {},
            "required": [],
        }

    return {
        "type": "function",
        "function": {
            "name": mcp_tool["name"],
            "description": mcp_tool.get("description", "")[:1024],
            "parameters": input_schema,
        },
    }


class OpenAIMCPAgent:
    """OpenAI agent that uses Danube tools via MCP protocol.

    This agent connects to the Danube MCP Server and makes tools available
    to OpenAI's GPT models for function calling.

    Example:
        agent = OpenAIMCPAgent(
            openai_api_key="sk-...",
            danube_api_key="dk_..."
        )
        agent.initialize()
        response = agent.chat("What services are available?")
    """

    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        danube_api_key: Optional[str] = None,
        model: str = "gpt-4-turbo-preview",
        mcp_url: str = "https://mcp.danubeai.com/mcp",
    ):
        """Initialize the agent.

        Args:
            openai_api_key: OpenAI API key (or set OPENAI_API_KEY env var)
            danube_api_key: Danube API key (or set DANUBE_API_KEY env var)
            model: OpenAI model to use
            mcp_url: Danube MCP Server URL
        """
        self.openai = OpenAI(
            api_key=openai_api_key or os.environ.get("OPENAI_API_KEY")
        )
        self.mcp = DanubeMCPClient(
            api_key=danube_api_key,
            mcp_url=mcp_url,
        )
        self.model = model
        self.messages: List[Dict[str, Any]] = []
        self.tools: List[Dict] = []

    def initialize(self, system_prompt: Optional[str] = None) -> "OpenAIMCPAgent":
        """Initialize the agent by loading tools from MCP server.

        Args:
            system_prompt: Optional custom system prompt

        Returns:
            Self for method chaining
        """
        # Set up system message
        if system_prompt:
            self.messages = [{"role": "system", "content": system_prompt}]
        else:
            self.messages = [{
                "role": "system",
                "content": (
                    "You are a helpful assistant with access to various tools "
                    "through the Danube platform via MCP. You can search for "
                    "services, find tools, and execute them to help users. "
                    "Always explain what you're doing and provide clear responses."
                ),
            }]

        # Load tools from MCP server
        print("Connecting to Danube MCP Server...")
        mcp_tools = self.mcp.list_tools()
        self.tools = [mcp_tool_to_openai_function(t) for t in mcp_tools]

        print(f"Loaded {len(self.tools)} tools:")
        for tool in self.tools:
            print(f"  - {tool['function']['name']}")

        return self

    def _execute_tool(self, name: str, arguments: Dict) -> str:
        """Execute a tool via MCP and return the result.

        Args:
            name: Tool name
            arguments: Tool arguments

        Returns:
            Tool result as string
        """
        try:
            result = self.mcp.call_tool(name, arguments)

            # Extract content from MCP result format
            content = result.get("content", [])
            if content:
                texts = []
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "text":
                        texts.append(item.get("text", ""))
                if texts:
                    return "\n".join(texts)

            # Fall back to JSON serialization
            return json.dumps(result, indent=2)

        except Exception as e:
            return f"Error executing tool: {str(e)}"

    def chat(self, user_message: str, max_iterations: int = 5) -> str:
        """Chat with the agent, executing tools as needed.

        Args:
            user_message: User's message
            max_iterations: Maximum number of tool execution rounds

        Returns:
            Assistant's final response
        """
        self.messages.append({"role": "user", "content": user_message})

        for iteration in range(max_iterations):
            print(f"\n[Iteration {iteration + 1}]")

            # Call OpenAI
            response = self.openai.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=self.tools if self.tools else None,
                tool_choice="auto" if self.tools else None,
            )

            assistant_message = response.choices[0].message

            # If no tool calls, return the response
            if not assistant_message.tool_calls:
                self.messages.append({
                    "role": "assistant",
                    "content": assistant_message.content,
                })
                return assistant_message.content

            # Process tool calls
            print(f"  Model wants to call {len(assistant_message.tool_calls)} tool(s)")
            self.messages.append(assistant_message)

            for tool_call in assistant_message.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)

                print(f"\n  Tool: {function_name}")
                print(f"  Args: {json.dumps(arguments, indent=2)}")

                result = self._execute_tool(function_name, arguments)

                # Truncate for display
                display_result = result[:300] + "..." if len(result) > 300 else result
                print(f"  Result: {display_result}")

                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        return "Reached maximum iterations without completing"

    def get_identity(self) -> Dict:
        """Get user identity from MCP resource.

        Returns:
            User identity data
        """
        return self.mcp.read_resource("identity://user")

    def clear_history(self):
        """Clear conversation history (keeps system prompt)."""
        self.messages = [m for m in self.messages if m.get("role") == "system"]


def basic_mcp_example():
    """Basic example of using the MCP client directly."""
    print("=" * 60)
    print("Basic MCP Client Example")
    print("=" * 60)

    client = DanubeMCPClient()

    # List available tools
    print("\nListing available MCP tools...")
    tools = client.list_tools()
    print(f"Found {len(tools)} tools:")
    for tool in tools:
        print(f"  - {tool['name']}: {tool.get('description', '')[:60]}...")

    # Call the list_services tool
    print("\n\nCalling list_services tool...")
    result = client.call_tool("list_services", {"query": "", "limit": 5})

    # Parse result
    content = result.get("content", [])
    for item in content:
        if item.get("type") == "text":
            print(f"Result:\n{item.get('text', '')[:500]}...")
            break


def openai_mcp_example():
    """Example using OpenAI with Danube MCP Server."""
    print("\n" + "=" * 60)
    print("OpenAI + Danube MCP Integration Example")
    print("=" * 60)

    # Create and initialize agent
    agent = OpenAIMCPAgent()
    agent.initialize(
        system_prompt=(
            "You are a helpful assistant connected to Danube via MCP. "
            "You can search for services, find tools, and execute them. "
            "Be concise but informative."
        )
    )

    # Example conversation
    print("\n" + "-" * 40)
    print("User: What services are available for getting news?")
    print("-" * 40)

    response = agent.chat("What services are available for getting news?")
    print(f"\nAssistant: {response}")

    print("\n" + "-" * 40)
    print("User: Can you get me the top stories from Hacker News?")
    print("-" * 40)

    response = agent.chat("Can you get me the top stories from Hacker News?")
    print(f"\nAssistant: {response}")


def advanced_example():
    """Advanced example showing dynamic tool execution."""
    print("\n" + "=" * 60)
    print("Advanced Example: Dynamic Tool Discovery and Execution")
    print("=" * 60)

    openai_client = OpenAI()
    mcp_client = DanubeMCPClient()

    # Get MCP tools
    mcp_tools = mcp_client.list_tools()
    openai_tools = [mcp_tool_to_openai_function(t) for t in mcp_tools]

    # First, ask GPT to search for relevant tools
    user_request = "I want to check the weather in San Francisco"

    print(f"\nUser request: {user_request}")
    print("\nStep 1: Finding relevant tools...")

    # Have GPT use search_tools to find relevant tools
    search_response = openai_client.chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[
            {
                "role": "system",
                "content": "You have access to Danube tools. First search for relevant tools, then execute them.",
            },
            {"role": "user", "content": user_request},
        ],
        tools=openai_tools,
        tool_choice="auto",
    )

    messages = [
        {"role": "system", "content": "You have access to Danube tools."},
        {"role": "user", "content": user_request},
    ]

    assistant_message = search_response.choices[0].message

    # Process tool calls
    if assistant_message.tool_calls:
        messages.append(assistant_message)

        for tool_call in assistant_message.tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            print(f"\n  Calling: {function_name}")
            print(f"  With: {arguments}")

            result = mcp_client.call_tool(function_name, arguments)

            # Extract text content
            content = result.get("content", [])
            text_content = ""
            for item in content:
                if item.get("type") == "text":
                    text_content = item.get("text", "")
                    break

            print(f"  Result: {text_content[:200]}...")

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": text_content or json.dumps(result),
            })

        # Get final response
        final_response = openai_client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=messages,
            tools=openai_tools,
            tool_choice="auto",
        )

        final_message = final_response.choices[0].message

        # Check for more tool calls or final answer
        if final_message.tool_calls:
            print("\nModel wants to execute more tools...")
            # Continue processing...
        else:
            print(f"\nFinal Response: {final_message.content}")
    else:
        print(f"\nResponse (no tools): {assistant_message.content}")


def main():
    """Run all examples."""
    # Check environment variables
    if not os.environ.get("DANUBE_API_KEY"):
        print("Error: DANUBE_API_KEY environment variable not set")
        print("Get your API key from https://danubeai.com/dashboard/api-keys")
        return

    if not os.environ.get("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set")
        return

    print("Danube MCP + OpenAI Integration Examples")
    print("=" * 60)
    print(f"MCP Server: https://mcp.danubeai.com/mcp")
    print("=" * 60)

    # Run examples
    basic_mcp_example()
    openai_mcp_example()
    # advanced_example()  # Uncomment to run advanced example


if __name__ == "__main__":
    main()
