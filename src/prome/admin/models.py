from datetime import datetime
from enum import Enum
from typing import List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class Provider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    AZURE = "azure"
    AWS = "aws"
    DEEPSEEK = "deepseek"
    MOONSHOT = "moonshot"
    ZHIPU = "zhipu"
    BAIDU = "baidu"
    ALIBABA = "alibaba"
    TENCENT = "tencent"
    MINIMAX = "minimax"
    XUNFEI = "xunfei"
    OLLAMA = "ollama"
    LMSTUDIO = "lmstudio"
    VLLM = "vllm"
    LOCALAI = "localai"
    OPENROUTER = "openrouter"
    TOGETHER = "together"
    REPLICATE = "replicate"
    HUGGINGFACE = "huggingface"
    COHERE = "cohere"
    MISTRAL = "mistral"
    PERPLEXITY = "perplexity"


PROVIDER_NAMES = {
    Provider.OPENAI: "OpenAI",
    Provider.ANTHROPIC: "Anthropic (Claude)",
    Provider.GOOGLE: "Google (Gemini)",
    Provider.AZURE: "Azure OpenAI",
    Provider.AWS: "AWS Bedrock",
    Provider.DEEPSEEK: "DeepSeek (深度求索)",
    Provider.MOONSHOT: "Moonshot (月之暗面)",
    Provider.ZHIPU: "智谱 AI (GLM)",
    Provider.BAIDU: "百度 (文心一言)",
    Provider.ALIBABA: "阿里 (通义千问)",
    Provider.TENCENT: "腾讯 (混元)",
    Provider.MINIMAX: "MiniMax",
    Provider.XUNFEI: "讯飞 (星火)",
    Provider.OLLAMA: "Ollama (本地)",
    Provider.LMSTUDIO: "LM Studio (本地)",
    Provider.VLLM: "vLLM (本地)",
    Provider.LOCALAI: "LocalAI (本地)",
    Provider.OPENROUTER: "OpenRouter",
    Provider.TOGETHER: "Together AI",
    Provider.REPLICATE: "Replicate",
    Provider.HUGGINGFACE: "Hugging Face",
    Provider.COHERE: "Cohere",
    Provider.MISTRAL: "Mistral AI",
    Provider.PERPLEXITY: "Perplexity",
}


class ModelRoute(BaseModel):
    module: Literal["archivist", "planner", "actor", "l0_l1", "l1_l2", "l2_l3"]
    provider: Provider
    model_name: str
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1000, ge=1, le=8192)
    enabled: bool = True


class ApiKeyRec(BaseModel):
    provider: Provider
    enc: str
    masked: str
    last_test: Optional[datetime] = None
    status: Literal["ok", "fail", "unknown"] = "unknown"


class AutoEnd(str, Enum):
    TIME = "time"
    RATIO = "explored"
    SESSION = "session"
    IDLE = "idle"


class LaunchTask(BaseModel):
    task_id: str = Field(default_factory=lambda: uuid4().hex[:8])
    exe_path: str
    args: List[str] = Field(default_factory=list)
    auto_end_type: AutoEnd = AutoEnd.SESSION
    auto_end_value: float = 3600.0
    loop_enabled: bool = False
    loop_count: int = Field(default=1, ge=0, le=100)
    loop_delay: int = 5
    status: Literal["idle", "running", "stopped", "error"] = "idle"
    pid: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    cpu_limit: int = Field(default=80, ge=1, le=100)
    mem_limit: int = Field(default=2048, ge=64, le=32768)


class DistillProgress(BaseModel):
    level: Literal["l1", "l2"]
    pct: int
    stage: str


class ExeListResponse(BaseModel):
    items: List[str]
    total: int
    page: int
    size: int
    has_more: bool


class DocInfo(BaseModel):
    name: str
    path: str
