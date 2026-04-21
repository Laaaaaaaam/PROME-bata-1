import asyncio
import json
import logging
import os
import time
from typing import Any, Callable, Dict, List, Literal, Optional

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates

from .doc_viewer import list_docs, render_md
from .launcher import launcher
from .models import ApiKeyRec, LaunchTask, ModelRoute, Provider
from .store import AdminStore
from .tasks import TaskManager, _run_distill, get_task_manager, init_task_manager
from .vault import issue_token, verify_token
from .yolo_studio import router as yolo_router

router = APIRouter()
security = HTTPBasic()
templates = Jinja2Templates(directory="src/prome/admin/templates")

store = AdminStore()
fails: Dict[str, int] = {}
event_bus: Any = None
task_manager: Optional[TaskManager] = None
distiller: Any = None
meta_controller: Any = None
llm_provider: Any = None

logger = logging.getLogger(__name__)


def set_event_bus(bus: Any) -> None:
    global event_bus
    event_bus = bus


def set_distiller(d: Any) -> None:
    global distiller
    distiller = d


def set_meta_controller(m: Any) -> None:
    global meta_controller
    meta_controller = m


def set_llm_provider(llm: Any) -> None:
    global llm_provider
    llm_provider = llm


def init_manager() -> TaskManager:
    global task_manager
    if task_manager is None:
        task_manager = init_task_manager(store, meta_controller, distiller, event_bus)
    return task_manager


async def get_event_bus() -> Any:
    if event_bus is None:
        from ..core.event_bus import UnifiedEventBus

        return UnifiedEventBus()
    return event_bus


def check_auth(cred: HTTPBasicCredentials = Depends(security)) -> str:
    ip = "x"
    fails[ip] = fails.get(ip, 0) + 1
    if fails[ip] > 3:
        raise HTTPException(status_code=429, detail="Too many failed attempts")
    admin_pass = os.environ.get("ADMIN_PASS", "")
    if cred.username != "admin" or cred.password != admin_pass:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    fails[ip] = 0
    return ip


@router.get("/", dependencies=[Depends(check_auth)])
async def ui(request: Request) -> Any:
    routes = await store.list_routes()
    keys = await store.list_keys()
    docs = list_docs()
    roles = [
        {"module": rt.module, "enabled": rt.enabled, "provider": rt.provider.value}
        for rt in routes
    ]
    token = issue_token()
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "r": routes,
            "k": keys,
            "docs": docs,
            "roles": roles,
            "token": token,
        },
    )


@router.get("/docs", dependencies=[Depends(check_auth)])
async def docs_list(request: Request) -> Any:
    files = list_docs()
    token = issue_token()
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "docs": files,
            "token": token,
            "tab": "docs",
        },
    )


@router.get("/docs/{path:path}")
async def doc_view(path: str) -> Dict[str, str]:
    from pathlib import Path
    doc_path = Path("docs") / path
    try:
        html, toc = render_md(doc_path)
        return {"html": html, "toc": toc}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")


@router.get("/exes")
async def exes(
    page: int = 1,
    size: int = 50,
    q: str = "",
    auth: str = Depends(check_auth),
) -> Dict[str, Any]:
    return await launcher.list_exes(page, size, q)


@router.get("/launch", dependencies=[Depends(check_auth)])
async def launch_page(request: Request) -> Any:
    exes_data = await launcher.list_exes(page=1, size=50)
    help_path = os.path.join(os.path.dirname(__file__), "static", "help.md")
    help_text = ""
    try:
        with open(help_path, "r", encoding="utf-8") as f:
            help_text = f.read()
    except Exception:
        logger.warning("帮助文件读取失败", exc_info=True)
    active_task = await store.get_active_task()
    token = issue_token()
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "exes": exes_data.get("items", []),
            "help": help_text,
            "active_task": active_task,
            "tab": "launch",
            "token": token,
        },
    )


@router.post("/launch/start", dependencies=[Depends(check_auth)])
async def start_task(
    exe_path: str = Form(default=""),
    exe_path_manual: str = Form(default=""),
    args: str = Form(default=""),
    auto_end_type: str = Form(default="session"),
    auto_end_value: float = Form(default=3600),
    loop_enabled: bool = Form(default=False),
    loop_count: int = Form(default=1),
    loop_delay: int = Form(default=5),
    cpu_limit: int = Form(default=80),
    mem_limit: int = Form(default=2048),
) -> Dict[str, Any]:
    final_exe_path = exe_path_manual.strip() if exe_path_manual.strip() else exe_path
    if not final_exe_path:
        raise HTTPException(status_code=400, detail="请选择或输入可执行文件路径")
    
    tm = init_manager()
    task = LaunchTask(
        exe_path=final_exe_path,
        args=args.split() if args else [],
        auto_end_type=auto_end_type,  # type: ignore
        auto_end_value=auto_end_value,
        loop_enabled=loop_enabled,
        loop_count=loop_count,
        loop_delay=loop_delay,
        cpu_limit=cpu_limit,
        mem_limit=mem_limit,
    )
    try:
        task_id = await tm.run_task(task)
        return {"ok": True, "task_id": task_id}
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/launch/stop", dependencies=[Depends(check_auth)])
async def stop_task() -> Dict[str, bool]:
    tm = get_task_manager()
    if tm:
        await tm.stop_task()
    return {"ok": True}


@router.get("/launch/status", dependencies=[Depends(check_auth)])
async def task_status() -> Dict[str, Any]:
    task = await store.get_active_task()
    if task:
        return task.model_dump()
    return {"status": "idle"}


@router.get("/distill/stream")
async def distill_stream(
    level: str,
    token: str = "",
) -> StreamingResponse:
    if not token:
        raise HTTPException(status_code=403, detail="Token required")
    
    try:
        verify_token(token)
    except Exception as e:
        raise HTTPException(status_code=403, detail=f"Invalid token: {e}")
    
    bus = await get_event_bus()
    queue: asyncio.Queue = asyncio.Queue()

    async def handler(data: Dict[str, Any]) -> None:
        if data.get("level") == level:
            await queue.put(data)

    await bus.subscribe("distill.progress", handler)

    async def generate():
        try:
            while True:
                data = await queue.get()
                yield f"data: {json.dumps(data)}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            if hasattr(bus, "unsubscribe"):
                bus.unsubscribe("distill.progress", handler)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Access-Control-Allow-Origin": "*"},
    )


@router.post("/distill/manual/{level}", dependencies=[Depends(check_auth)])
async def manual_distill(level: Literal["l1", "l2"]) -> Dict[str, Any]:
    last = await store.get_last_distill(level)
    if time.time() - last < 30:
        raise HTTPException(status_code=429, detail="Cooldown period active")

    await store.save_distill_time(level)

    bus = await get_event_bus()

    async def prog(pct: int, stage: str) -> None:
        await bus.publish(
            "distill.progress",
            {"level": level, "pct": pct, "stage": stage},
        )

    asyncio.create_task(_run_distill(level, prog, distiller, llm_provider))
    return {"ok": True}


@router.get("/routes", dependencies=[Depends(check_auth)])
async def list_routes() -> List[ModelRoute]:
    return await store.list_routes()


@router.get("/routes/{module}", dependencies=[Depends(check_auth)])
async def get_route(module: str) -> Optional[ModelRoute]:
    route = await store.get_route(module)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return route


@router.post("/routes", dependencies=[Depends(check_auth)])
async def create_route(route: ModelRoute) -> Dict[str, bool]:
    await store.save_route(route)
    bus = await get_event_bus()
    await bus.publish("config.updated", {"module": route.module})
    return {"ok": True}


@router.put("/routes/{module}", dependencies=[Depends(check_auth)])
async def update_route(module: str, route: ModelRoute) -> Dict[str, bool]:
    route.module = module  # type: ignore
    await store.save_route(route)
    bus = await get_event_bus()
    await bus.publish("config.updated", {"module": module})
    return {"ok": True}


@router.delete("/routes/{module}", dependencies=[Depends(check_auth)])
async def delete_route(module: str) -> Dict[str, bool]:
    await store.delete_route(module)
    bus = await get_event_bus()
    await bus.publish("config.updated", {"module": module})
    return {"ok": True}


@router.get("/keys", dependencies=[Depends(check_auth)])
async def list_keys() -> List[ApiKeyRec]:
    return await store.list_keys()


@router.get("/keys/{provider}", dependencies=[Depends(check_auth)])
async def get_key(provider: Provider) -> Optional[ApiKeyRec]:
    key = await store.get_key(provider)
    if not key:
        raise HTTPException(status_code=404, detail="Key not found")
    return key


@router.post("/keys/{provider}", dependencies=[Depends(check_auth)])
async def add_key(provider: Provider, key: str = Form(...)) -> RedirectResponse:
    await store.save_key(provider, key)
    return RedirectResponse("/admin", status_code=303)


@router.post("/keys/{provider}/test", dependencies=[Depends(check_auth)])
async def test_key(provider: Provider) -> Dict[str, bool]:
    ok = await store.test_key(provider)
    return {"ok": ok}


@router.delete("/keys/{provider}", dependencies=[Depends(check_auth)])
async def delete_key(provider: Provider) -> Dict[str, bool]:
    await store.delete_key(provider)
    return {"ok": True}


@router.get("/roles", dependencies=[Depends(check_auth)])
async def get_roles() -> Dict[str, Any]:
    routes = await store.list_routes()
    return {
        "roles": [
            {
                "module": rt.module,
                "enabled": rt.enabled,
                "provider": rt.provider.value,
                "model": rt.model_name,
            }
            for rt in routes
        ],
        "store": "initialized",
        "loop": "running",
    }


@router.post("/import", dependencies=[Depends(check_auth)])
async def import_config(file: UploadFile) -> Dict[str, Any]:
    content = await file.read()
    data = json.loads(content)
    imported_routes = 0
    imported_keys = 0
    if "routes" in data:
        for rt in data["routes"]:
            route = ModelRoute(**rt)
            await store.save_route(route)
            imported_routes += 1
    if "keys" in data:
        for k in data["keys"]:
            provider = Provider(k["provider"])
            await store.save_key(provider, k["key"])
            imported_keys += 1
    return {"imported_routes": imported_routes, "imported_keys": imported_keys}


@router.get("/export", dependencies=[Depends(check_auth)])
async def export_config() -> Dict[str, Any]:
    routes = await store.list_routes()
    keys = await store.list_keys()
    return {
        "routes": [rt.model_dump() for rt in routes],
        "keys": [{"provider": k.provider.value, "masked": k.masked} for k in keys],
    }


# ============ Learning API Endpoints ============

learning_status: Dict[str, Any] = {}


@router.get("/learn/capabilities", dependencies=[Depends(check_auth)])
async def get_learning_capabilities() -> Dict[str, Any]:
    """获取所有可用的学习能力"""
    if meta_controller is None:
        return {"error": "MetaController not initialized"}
    
    orchestrator = meta_controller._get_learning_orchestrator()
    return orchestrator.get_status()


@router.post("/learn/start", dependencies=[Depends(check_auth)])
async def start_learning(request: Request) -> Dict[str, Any]:
    """启动学习任务"""
    if meta_controller is None:
        return {"error": "MetaController not initialized"}
    
    body = await request.json()
    game_name = body.get("game_name", "")
    learning_type = body.get("learning_type", "tutorial")
    source_url = body.get("source_url")
    max_pages = body.get("max_pages", 10)
    
    if not game_name:
        raise HTTPException(status_code=400, detail="game_name is required")
    
    # 记录学习状态
    task_id = f"learn_{game_name}_{learning_type}"
    learning_status[task_id] = {
        "status": "running",
        "started_at": time.time()
    }
    
    try:
        orchestrator = meta_controller._get_learning_orchestrator()
        result = await orchestrator.learn_from_task(
            game_name=game_name,
            learning_type=learning_type,
            source_url=source_url,
            max_pages=max_pages
        )
        
        learning_status[task_id] = {
            "status": "completed" if result.get("success") else "failed",
            "result": result,
            "completed_at": time.time()
        }
        
        return result
        
    except Exception as e:
        learning_status[task_id] = {
            "status": "error",
            "error": str(e),
            "completed_at": time.time()
        }
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/learn/status", dependencies=[Depends(check_auth)])
async def get_learning_status(task_id: Optional[str] = None) -> Dict[str, Any]:
    """获取学习状态"""
    if task_id:
        return learning_status.get(task_id, {"status": "not_found"})
    return learning_status


@router.get("/learn/sources", dependencies=[Depends(check_auth)])
async def list_learning_sources() -> Dict[str, Any]:
    """列出所有已注册的学习源"""
    if meta_controller is None:
        return {"error": "MetaController not initialized"}
    
    orchestrator = meta_controller._get_learning_orchestrator()
    return orchestrator.source_manager.get_status()


router.include_router(yolo_router)
