"""Async usage of the Danube SDK."""

import asyncio
from danube import AsyncDanubeClient
from danube.exceptions import DanubeError


async def main():
    # Initialize with API key (or set DANUBE_API_KEY environment variable)
    async with AsyncDanubeClient() as client:
        # Verify connection
        if not await client.verify_connection():
            print("Failed to connect to Danube API")
            return

        print("Connected to Danube API!\n")

        # Parallel requests - fetch services and tools at the same time
        print("=== Parallel Requests ===")
        services, tools, skills = await asyncio.gather(
            client.services.list(limit=5),
            client.tools.search("email", limit=5),
            client.skills.search("automation", limit=5),
        )

        print(f"  Fetched {len(services)} services")
        print(f"  Fetched {len(tools)} tools")
        print(f"  Fetched {len(skills)} skills")
        print()

        # List services
        print("=== Services ===")
        for service in services:
            print(f"  - {service.name} ({service.tool_count} tools)")

        print()

        # List tools
        print("=== Email Tools ===")
        for tool in tools:
            print(f"  - {tool.name}")

        print()

        # List skills
        print("=== Automation Skills ===")
        for skill in skills:
            print(f"  - {skill.name}")

        print()

        # Get service tools with parallel requests
        if services:
            print("=== Getting Tools for Multiple Services ===")
            # Get tools for up to 3 services in parallel
            service_tools = await asyncio.gather(
                *[
                    client.services.get_tools(s.id, limit=3)
                    for s in services[:3]
                ],
                return_exceptions=True,
            )

            for i, result in enumerate(service_tools):
                service = services[i]
                if isinstance(result, Exception):
                    print(f"  {service.name}: Error - {result}")
                elif result.needs_configuration:
                    print(f"  {service.name}: Needs configuration")
                else:
                    print(f"  {service.name}: {len(result.tools)} tools")


async def demonstrate_error_handling():
    """Demonstrate async error handling."""
    print("\n=== Error Handling ===")

    async with AsyncDanubeClient() as client:
        # Try to get a non-existent service
        try:
            await client.services.get("non-existent-id")
        except DanubeError as e:
            print(f"  Caught expected error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
    asyncio.run(demonstrate_error_handling())
