from prome.admin.store import AdminStore
import asyncio

async def main():
    store = AdminStore()
    routes = await store.list_routes()
    print("Current routes:")
    for r in routes:
        print(f"- {r.module}: {r.provider.value} {'enabled' if r.enabled else 'disabled'}")

if __name__ == "__main__":
    asyncio.run(main())
