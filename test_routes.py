import asyncio
from prome.admin.store import AdminStore

async def main():
    store = AdminStore()
    routes = await store.list_routes()
    print("三脑架构模块列表:")
    for i, route in enumerate(routes):
        print(f"{i+1}. {route.module} - {route.provider.value} {'✅' if route.enabled else '❌'}")

if __name__ == "__main__":
    asyncio.run(main())
