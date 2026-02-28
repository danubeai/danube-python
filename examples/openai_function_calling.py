"""
OpenAI Function Calling with Danube Tools

This example demonstrates how to use Danube tools with OpenAI's function calling
feature. GPT models can discover and execute Danube tools to perform real-world
actions like fetching data, sending emails, and more.

Prerequisites:
    pip install danube openai

Usage:
    export DANUBE_API_KEY="dk_your_key"
    export OPENAI_API_KEY="sk_your_key"
    python openai_function_calling.py
"""

import json
import os
from typing import Any, Dict, List, Optional

from openai import OpenAI

# Import from parent directory for development
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from danube import DanubeClient
from danube.models import Tool


def danube_tool_to_openai_function(tool: Tool) -> Dict[str, Any]:
    """Convert a Danube tool to OpenAI function calling format.

    OpenAI function calling expects a specific JSON schema format.
    This function transforms Danube tool definitions to be compatible.

    Args:
        tool: A Danube Tool object

    Returns:
        OpenAI function definition dict
    """
    # Build JSON Schema properties from tool parameters
    properties = {}
    required = []

    for name, param in tool.parameters.items():
        if isinstance(param, dict):
            param_type = param.get("type", "string")
            description = param.get("description", "")
            is_required = param.get("required", False)
        else:
            param_type = "string"
            description = ""
            is_required = False

        # Map Danube types to JSON Schema types
        json_type = {
            "string": "string",
            "integer": "integer",
            "int": "integer",
            "number": "number",
            "float": "number",
            "boolean": "boolean",
            "bool": "boolean",
            "array": "array",
            "list": "array",
            "object": "object",
            "dict": "object",
        }.get(param_type.lower(), "string")

        properties[name] = {
            "type": json_type,
            "description": description,
        }

        if is_required:
            required.append(name)

    # Create safe function name (OpenAI requires specific format)
    # Use tool ID for reliable execution lookup
    function_name = tool.id

    return {
        "type": "function",
        "function": {
            "name": function_name,
            "description": f"{tool.name}: {tool.description}"[:1024],  # OpenAI limit
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }


class DanubeOpenAIAgent:
    """An AI agent that combines OpenAI's GPT with Danube's tool marketplace.

    This agent can:
    - Search and load relevant tools from Danube
    - Convert tools to OpenAI function format
    - Execute tool calls via Danube
    - Maintain conversation context

    Example:
        agent = DanubeOpenAIAgent(
            openai_api_key="sk-...",
            danube_api_key="dk_..."
        )
        agent.load_tools("hacker news")
        response = agent.chat("What are the top stories on HN?")
    """

    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        danube_api_key: Optional[str] = None,
        model: str = "gpt-4-turbo-preview",
        system_prompt: Optional[str] = None,
    ):
        """Initialize the agent.

        Args:
            openai_api_key: OpenAI API key (or set OPENAI_API_KEY env var)
            danube_api_key: Danube API key (or set DANUBE_API_KEY env var)
            model: OpenAI model to use
            system_prompt: Custom system prompt
        """
        self.openai = OpenAI(
            api_key=openai_api_key or os.environ.get("OPENAI_API_KEY")
        )
        self.danube = DanubeClient(
            api_key=danube_api_key or os.environ.get("DANUBE_API_KEY")
        )
        self.model = model

        # Conversation history
        self.messages: List[Dict[str, Any]] = []
        if system_prompt:
            self.messages.append({"role": "system", "content": system_prompt})
        else:
            self.messages.append({
                "role": "system",
                "content": (
                    "You are a helpful assistant with access to various tools "
                    "through the Danube platform. Use the available tools to "
                    "help users accomplish their tasks. Always explain what "
                    "you're doing and provide clear, helpful responses."
                ),
            })

        # Tool storage
        self.available_tools: List[Dict] = []
        self.tool_lookup: Dict[str, Tool] = {}  # function_name -> Tool

    def load_tools(
        self,
        query: str = "",
        service_id: Optional[str] = None,
        limit: int = 20,
    ) -> "DanubeOpenAIAgent":
        """Load tools from Danube and prepare them for OpenAI.

        Args:
            query: Search query to find relevant tools
            service_id: Optional service ID to filter by
            limit: Maximum number of tools to load

        Returns:
            Self for method chaining
        """
        # Search for tools
        if query:
            tools = self.danube.tools.search(
                query=query,
                service_id=service_id,
                limit=limit,
            )
        elif service_id:
            result = self.danube.services.get_tools(service_id, limit=limit)
            tools = result.tools
        else:
            # Load some default tools
            tools = self.danube.tools.search("", limit=limit)

        # Convert to OpenAI format
        self.available_tools = []
        self.tool_lookup = {}

        for tool in tools:
            openai_func = danube_tool_to_openai_function(tool)
            self.available_tools.append(openai_func)
            self.tool_lookup[tool.id] = tool

        print(f"Loaded {len(self.available_tools)} tools")
        for tool in tools[:5]:  # Show first 5
            print(f"  - {tool.name}")
        if len(tools) > 5:
            print(f"  ... and {len(tools) - 5} more")

        return self

    def _execute_tool_call(self, tool_call) -> str:
        """Execute a tool call from OpenAI.

        Args:
            tool_call: OpenAI tool call object

        Returns:
            Tool execution result as string
        """
        function_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)

        # Look up the original Danube tool
        tool = self.tool_lookup.get(function_name)
        if not tool:
            return f"Error: Unknown tool '{function_name}'"

        print(f"\n  Executing: {tool.name}")
        print(f"  Parameters: {json.dumps(arguments, indent=2)}")

        try:
            result = self.danube.tools.execute(
                tool_id=tool.id,
                parameters=arguments,
            )

            if result.success:
                content = result.content
                print(f"  Result: {content[:200]}..." if len(content) > 200 else f"  Result: {content}")
                return content
            else:
                error = result.error or "Unknown error"
                print(f"  Error: {error}")
                return f"Tool execution failed: {error}"

        except Exception as e:
            error_msg = f"Error executing tool: {str(e)}"
            print(f"  {error_msg}")
            return error_msg

    def chat(self, user_message: str, max_iterations: int = 5) -> str:
        """Send a message and get a response, executing tools as needed.

        Args:
            user_message: The user's message
            max_iterations: Max tool execution rounds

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
                tools=self.available_tools if self.available_tools else None,
                tool_choice="auto" if self.available_tools else None,
            )

            assistant_message = response.choices[0].message

            # If no tool calls, we're done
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
                result = self._execute_tool_call(tool_call)
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        return "Max iterations reached without completing"

    def clear_history(self):
        """Clear conversation history (keeps system prompt)."""
        self.messages = [m for m in self.messages if m.get("role") == "system"]


def simple_example():
    """Simple one-shot example of using Danube tools with OpenAI."""
    print("=" * 60)
    print("Simple Example: One-shot tool execution")
    print("=" * 60)

    openai_client = OpenAI()
    danube_client = DanubeClient()

    # Search for relevant tools
    print("\nSearching for Hacker News tools...")
    tools = danube_client.tools.search("hacker news", limit=5)
    print(f"Found {len(tools)} tools")

    # Convert to OpenAI format
    openai_tools = [danube_tool_to_openai_function(t) for t in tools]

    # Create tool lookup for execution
    tool_lookup = {t.id: t for t in tools}

    # Call OpenAI with tools
    print("\nAsking GPT to get top Hacker News stories...")
    messages = [
        {"role": "user", "content": "Get me the top 3 stories from Hacker News"}
    ]

    response = openai_client.chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=messages,
        tools=openai_tools,
        tool_choice="auto",
    )

    assistant_message = response.choices[0].message

    # Handle tool calls
    if assistant_message.tool_calls:
        messages.append(assistant_message)

        for tool_call in assistant_message.tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            print(f"\nExecuting tool: {function_name}")
            tool = tool_lookup[function_name]
            result = danube_client.tools.execute(
                tool_id=tool.id,
                parameters=arguments,
            )

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result.content if result.success else f"Error: {result.error}",
            })

        # Get final response
        final_response = openai_client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=messages,
        )
        print("\nFinal Response:")
        print(final_response.choices[0].message.content)
    else:
        print("\nResponse (no tools called):")
        print(assistant_message.content)

    danube_client.close()


def agent_example():
    """Example using the DanubeOpenAIAgent class."""
    print("\n" + "=" * 60)
    print("Agent Example: Multi-turn conversation with tools")
    print("=" * 60)

    # Create agent
    agent = DanubeOpenAIAgent(
        system_prompt=(
            "You are a helpful assistant that can access news and information "
            "using Danube tools. Be concise but informative in your responses."
        )
    )

    # Load relevant tools
    print("\nLoading tools...")
    agent.load_tools("hacker news top stories")

    # First question
    print("\n" + "-" * 40)
    print("User: What are the top stories on Hacker News right now?")
    print("-" * 40)

    response = agent.chat("What are the top stories on Hacker News right now?")
    print(f"\nAssistant: {response}")

    # Follow-up question (uses conversation context)
    print("\n" + "-" * 40)
    print("User: Can you tell me more about the first one?")
    print("-" * 40)

    response = agent.chat("Can you tell me more about the first one?")
    print(f"\nAssistant: {response}")


def main():
    """Run examples."""
    # Check for required environment variables
    if not os.environ.get("DANUBE_API_KEY"):
        print("Error: DANUBE_API_KEY environment variable not set")
        print("Get your API key from https://danubeai.com/dashboard/api-keys")
        return

    if not os.environ.get("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set")
        return

    print("Danube + OpenAI Integration Examples")
    print("=" * 60)

    # Run simple example
    simple_example()

    # Run agent example
    agent_example()


if __name__ == "__main__":
    main()
