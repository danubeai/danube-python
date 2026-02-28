"""Basic synchronous usage of the Danube SDK."""

from danube import DanubeClient
from danube.exceptions import DanubeError, NotFoundError

def main():
    # Initialize with API key (or set DANUBE_API_KEY environment variable)
    with DanubeClient() as client:
        # Verify connection
        if not client.verify_connection():
            print("Failed to connect to Danube API")
            return

        print("Connected to Danube API!\n")

        # List available services
        print("=== Available Services ===")
        services = client.services.list(limit=5)
        for service in services:
            print(f"  - {service.name}: {service.tool_count} tools")
            if service.description:
                print(f"    {service.description[:80]}...")
        print()

        # Search for tools
        print("=== Searching for 'weather' tools ===")
        tools = client.tools.search("weather", limit=3)
        if tools:
            for tool in tools:
                print(f"  - {tool.name}")
                print(f"    {tool.description[:80]}..." if tool.description else "")
        else:
            print("  No weather tools found")
        print()

        # Search for skills
        print("=== Searching for skills ===")
        skills = client.skills.search("pdf", limit=3)
        if skills:
            for skill in skills:
                print(f"  - {skill.name}")
                print(f"    {skill.description[:80]}..." if skill.description else "")
        else:
            print("  No skills found")
        print()

        # Get user identity
        print("=== User Identity ===")
        try:
            identity = client.identity.get()
            if identity.name:
                print(f"  Name: {identity.name}")
            if identity.email:
                print(f"  Email: {identity.email}")
            print(f"  Key People: {len(identity.key_people)}")
            print(f"  Contacts: {len(identity.contacts)}")
        except DanubeError as e:
            print(f"  Could not fetch identity: {e}")


if __name__ == "__main__":
    main()
