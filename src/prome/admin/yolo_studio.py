import asyncio
import json
import mimetypes
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile, File
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from .vault import issue_token, verify_token
from .yolo_annotator import Annotator
from .yolo_trainer import YOLOTrainer, get_trainer, init_trainer

router = APIRouter(prefix="/yolo", tags=["yolo"])
templates = Jinja2Templates(directory="src/prome/admin/templates")

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/bmp", "image/webp"}

event_bus: Any = None


def set_event_bus(bus: Any) -> None:
    global event_bus
    event_bus = bus
    init_trainer(bus)


def get_event_bus() -> Any:
    return event_bus


def check_auth_stub() -> str:
    return "user"


def get_annotator() -> Annotator:
    return Annotator()


def get_yolo_trainer() -> YOLOTrainer:
    t = get_trainer()
    if event_bus and not t.bus:
        t.set_bus(event_bus)
    return t


@router.get("/", dependencies=[])
async def studio(request: Request) -> Any:
    annotator = get_annotator()
    datasets = annotator.list_datasets()
    token = issue_token()
    return templates.TemplateResponse(
        "yolo.html",
        {
            "request": request,
            "datasets": datasets,
            "token": token,
        },
    )


@router.post("/dataset")
async def create_dataset(
    name: str = Form(...),
    classes: str = Form(...),
    auth: str = Depends(check_auth_stub),
) -> RedirectResponse:
    annotator = get_annotator()
    class_list = [c.strip() for c in classes.split(",") if c.strip()]

    if not class_list:
        raise HTTPException(status_code=400, detail="At least one class required")

    try:
        annotator.create_dataset(name, class_list)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return RedirectResponse("/admin/yolo", status_code=303)


@router.post("/upload")
async def upload_image(
    dataset: str = Form(...),
    file: UploadFile = File(...),
    auth: str = Depends(check_auth_stub),
) -> Dict[str, bool]:
    if not file.content_type or file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=403, detail="Only image files are allowed")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 10MB)")

    if b"<script" in content.lower() or b"javascript:" in content.lower():
        raise HTTPException(status_code=403, detail="Potentially malicious content detected")

    annotator = get_annotator()
    try:
        dataset_path = annotator._validate_dataset_name(dataset)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    img_dir = dataset_path / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    filename = file.filename or "upload.jpg"
    safe_filename = Path(filename).name
    for c in safe_filename:
        if c in "/\\:*?\"<>|":
            safe_filename = safe_filename.replace(c, "_")

    dst = img_dir / safe_filename
    dst.write_bytes(content)

    return {"ok": True}


@router.post("/annotate")
async def save_annotation(
    dataset: str = Form(...),
    img: str = Form(...),
    boxes: str = Form(...),
    auth: str = Depends(check_auth_stub),
) -> Dict[str, bool]:
    annotator = get_annotator()

    try:
        boxes_list = json.loads(boxes)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid boxes JSON")

    if not isinstance(boxes_list, list):
        raise HTTPException(status_code=400, detail="Boxes must be a list")

    try:
        annotator.save_annotation(dataset, img, boxes_list)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"ok": True}


@router.get("/datasets")
async def list_datasets(auth: str = Depends(check_auth_stub)) -> List[Dict[str, Any]]:
    annotator = get_annotator()
    return annotator.list_datasets()


@router.get("/datasets/{name}")
async def get_dataset(
    name: str,
    auth: str = Depends(check_auth_stub),
) -> Dict[str, Any]:
    annotator = get_annotator()
    info = annotator.get_dataset_info(name)
    if not info:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return info


@router.delete("/datasets/{name}")
async def delete_dataset(
    name: str,
    auth: str = Depends(check_auth_stub),
) -> Dict[str, bool]:
    annotator = get_annotator()
    if not annotator.delete_dataset(name):
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"ok": True}


@router.get("/datasets/{name}/images")
async def list_images(
    name: str,
    page: int = 1,
    size: int = 20,
    auth: str = Depends(check_auth_stub),
) -> Dict[str, Any]:
    annotator = get_annotator()
    try:
        return annotator.list_images(name, page, size)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/datasets/{dataset}/images/{img_name}")
async def get_image(
    dataset: str,
    img_name: str,
    auth: str = Depends(check_auth_stub),
) -> FileResponse:
    annotator = get_annotator()
    try:
        dataset_path = annotator._validate_dataset_name(dataset)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    img_path = dataset_path / "images" / img_name

    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found")

    try:
        img_path.resolve().relative_to(dataset_path.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid image path")

    mime_type, _ = mimetypes.guess_type(str(img_path))
    if not mime_type or mime_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=403, detail="Invalid image type")

    return FileResponse(img_path, media_type=mime_type)


@router.get("/datasets/{dataset}/labels/{img_name}")
async def get_annotation(
    dataset: str,
    img_name: str,
    auth: str = Depends(check_auth_stub),
) -> List[Dict[str, float]]:
    annotator = get_annotator()
    try:
        return annotator.load_annotation(dataset, img_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/train")
async def start_training(
    dataset: str = Form(...),
    epochs: int = Form(default=50),
    imgsz: int = Form(default=640),
    base: str = Form(default="yolov8n.pt"),
    auth: str = Depends(check_auth_stub),
) -> Dict[str, str]:
    trainer = get_yolo_trainer()

    if trainer.is_training:
        raise HTTPException(
            status_code=409,
            detail="Training already in progress",
        )

    annotator = get_annotator()
    info = annotator.get_dataset_info(dataset)
    if not info:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if info["image_count"] == 0:
        raise HTTPException(status_code=400, detail="Dataset has no images")

    try:
        task_id = await trainer.start_train(dataset, epochs, imgsz, base)
        return {"task_id": task_id, "status": "started"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/train/stream")
async def train_progress_stream(
    task_id: str,
    token: str = "",
) -> StreamingResponse:
    if not token:
        raise HTTPException(status_code=403, detail="Token required")

    try:
        verify_token(token)
    except Exception as e:
        raise HTTPException(status_code=403, detail=f"Invalid token: {e}")

    bus = get_event_bus()
    if not bus:
        raise HTTPException(status_code=500, detail="Event bus not initialized")

    queue: asyncio.Queue = asyncio.Queue()

    async def handler(data: Dict[str, Any]) -> None:
        if data.get("task_id") == task_id:
            await queue.put(data)

    await bus.subscribe("yolo.train.progress", handler)

    async def generate():
        try:
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=300)
                    yield f"data: {json.dumps(data)}\n\n"

                    if data.get("pct", 0) >= 100 or data.get("status") in ["completed", "error"]:
                        break
                except asyncio.TimeoutError:
                    yield f"data: {json.dumps({'task_id': task_id, 'status': 'timeout'})}\n\n"
                    break
        except asyncio.CancelledError:
            pass
        finally:
            if hasattr(bus, "unsubscribe"):
                bus.unsubscribe("yolo.train.progress", handler)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Access-Control-Allow-Origin": "*"},
    )


@router.post("/train/stop")
async def stop_training(
    auth: str = Depends(check_auth_stub),
) -> Dict[str, Any]:
    trainer = get_yolo_trainer()

    if not trainer.is_training:
        return {"ok": False, "detail": "No training in progress"}

    task_id = trainer.current_task_id
    stopped = trainer.stop_train()
    return {"ok": stopped, "task_id": task_id}


@router.get("/train/status")
async def get_training_status(
    auth: str = Depends(check_auth_stub),
) -> Dict[str, Any]:
    trainer = get_yolo_trainer()

    if trainer.is_training:
        return {
            "is_training": True,
            "task_id": trainer.current_task_id,
        }
    return {"is_training": False, "task_id": None}


@router.get("/runs")
async def list_training_runs(
    auth: str = Depends(check_auth_stub),
) -> List[Dict[str, Any]]:
    trainer = get_yolo_trainer()
    return trainer.list_runs()


@router.get("/runs/{task_id}")
async def get_training_run(
    task_id: str,
    auth: str = Depends(check_auth_stub),
) -> Dict[str, Any]:
    trainer = get_yolo_trainer()
    model_path = trainer.get_model_path(task_id)

    if not model_path:
        run_dir = Path(f"data/yolo/runs/{task_id}")
        if not run_dir.exists():
            raise HTTPException(status_code=404, detail="Run not found")
        return {"task_id": task_id, "has_model": False}

    return {
        "task_id": task_id,
        "has_model": True,
        "model_path": str(model_path),
    }


@router.delete("/runs/{task_id}")
async def delete_training_run(
    task_id: str,
    auth: str = Depends(check_auth_stub),
) -> Dict[str, bool]:
    trainer = get_yolo_trainer()

    if not trainer.delete_run(task_id):
        raise HTTPException(status_code=404, detail="Run not found or currently training")

    return {"ok": True}


@router.get("/runs/{task_id}/model")
async def download_model(
    task_id: str,
    auth: str = Depends(check_auth_stub),
) -> FileResponse:
    trainer = get_yolo_trainer()
    model_path = trainer.get_model_path(task_id)

    if not model_path:
        raise HTTPException(status_code=404, detail="Model not found")

    return FileResponse(
        model_path,
        media_type="application/octet-stream",
        filename=f"{task_id}_best.pt",
    )
