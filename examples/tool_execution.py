"""Tool execution examples using the Danube SDK."""

from danube import DanubeClient
from danube.exceptions import (
    ExecutionError,
    NotFoundError,
    ConfigurationRequiredError,
    ValidationError,
)


def main():
    with DanubeClient() as client:
        print("=== Tool Execution Examples ===\n")

        # 1. Search for available tools
        print("1. Searching for available tools...")
        tools = client.tools.search("hacker news", limit=5)

        if not tools:
            print("   No tools found. Try a different search query.\n")
            return

        print(f"   Found {len(tools)} tools:")
        for tool in tools:
            print(f"   - {tool.name} (ID: {tool.id[:8]}...)")
            params = tool.get_parameters()
            if params:
                print(f"     Parameters: {[p.name for p in params]}")
        print()

        # 2. Execute by tool ID (fastest)
        print("2. Executing tool by ID...")
        first_tool = tools[0]
        try:
            result = client.tools.execute(
                tool_id=first_tool.id,
                parameters={},  # Empty params if none required
            )

            if result.success:
                print(f"   Success! Response preview:")
                content = result.content[:200]
                print(f"   {content}..." if len(result.content) > 200 else f"   {content}")
                if result.duration_ms:
                    print(f"   (Took {result.duration_ms:.0f}ms)")
            else:
                print(f"   Failed: {result.error}")
        except ExecutionError as e:
            print(f"   Execution error: {e}")
        except Exception as e:
            print(f"   Error: {e}")
        print()

        # 3. Execute by tool name (searches first)
        print("3. Executing tool by name...")
        try:
            result = client.tools.execute(
                tool_name=first_tool.name,
                parameters={},
            )

            if result.success:
                print(f"   Success! Resolved to: {result.tool_name}")
            else:
                print(f"   Failed: {result.error}")
        except NotFoundError as e:
            print(f"   Tool not found: {e}")
        except ExecutionError as e:
            print(f"   Execution error: {e}")
        print()

        # 4. Handle tools requiring parameters
        print("4. Checking tool parameters...")
        for tool in tools:
            required_params = tool.get_required_parameters()
            if required_params:
                print(f"   {tool.name} requires: {[p.name for p in required_params]}")
            else:
                print(f"   {tool.name} has no required parameters")
        print()

        # 5. Execute with parameters
        print("5. Executing with parameters...")
        # Find a tool that might have parameters
        tools_with_params = [t for t in tools if t.get_parameters()]
        if tools_with_params:
            tool = tools_with_params[0]
            params = {p.name: p.default or "" for p in tool.get_parameters()[:2]}
            print(f"   Tool: {tool.name}")
            print(f"   Parameters: {params}")

            try:
                result = client.tools.execute(tool_id=tool.id, parameters=params)
                if result.success:
                    print(f"   Result: {result.content[:100]}...")
                else:
                    print(f"   Error: {result.error}")
            except ExecutionError as e:
                print(f"   Execution error: {e}")
        else:
            print("   No tools with parameters found")
        print()

        # 6. Error handling examples
        print("6. Error handling examples...")

        # Missing identifier
        try:
            client.tools.execute()
        except ValidationError as e:
            print(f"   ValidationError (expected): {e}")

        # Non-existent tool
        try:
            client.tools.execute(tool_id="00000000-0000-0000-0000-000000000000")
        except (NotFoundError, ExecutionError) as e:
            print(f"   NotFoundError (expected): {e}")

        print("\n=== Done ===")


if __name__ == "__main__":
    main()
