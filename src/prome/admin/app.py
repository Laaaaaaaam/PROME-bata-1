from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .router import router, store


@asynccontextmanager
async def lifespan(app: FastAPI):
    await store.init()
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(router, prefix="/admin")
app.mount("/static", StaticFiles(directory="src/prome/admin/static"), name="static")
