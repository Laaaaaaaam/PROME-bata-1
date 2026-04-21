from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    """Application settings"""
    # LLM settings
    llm_api_key: Optional[str] = None  # Ollama 不需要
    llm_model: str = "qwen3.5:4b"  # 主决策模型（Ollama）
    llm_vision_model: str = "qwen3-vl:8b"  # 视觉模型（Ollama）
    llm_thinking_model: str = "deepseek-r1:8b"  # 深度思考模型（Ollama）
    llm_code_model: str = "qwen3.5:9b"  # 代码生成模型（Ollama）
    llm_max_tokens: int = 4096
    llm_temperature: float = 0.7
    llm_enable_thinking: bool = True
    
    # Ollama settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:4b"
    ollama_models: Optional[str] = None  # 模型存储路径
    
    # Cloud API keys (optional)
    zhipuai_api_key: Optional[str] = None
    zhipuai_vision_model: str = "glm-4v-flash"  # GLM-4V-Flash 视觉模型
    openai_api_key: Optional[str] = None
    volcengine_api_key: str = "ark-80147062-c8b7-4fb1-b0a2-759553b49ffd-1e3b4"  # 火山引擎 API Key
    volcengine_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"  # 火山引擎 API 地址
    volcengine_model: str = "deepseek-v3-2-251201"  # 火山引擎主模型
    
    # Memory settings
    pinecone_api_key: Optional[str] = None
    pinecone_environment: Optional[str] = None
    neo4j_uri: Optional[str] = None
    neo4j_username: Optional[str] = None
    neo4j_password: Optional[str] = None
    
    # Database connection pool settings
    db_pool_max_connections: int = 50
    db_pool_min_connections: int = 5
    db_pool_connection_timeout: float = 30.0
    db_pool_idle_timeout: float = 1800.0
    db_pool_max_age: float = 7200.0
    db_pool_health_check_interval: float = 60.0
    
    # Neo4j specific settings
    neo4j_pool_size: int = 20
    
    # ChromaDB 设置
    chroma_db_path: str = "data/chroma_db"  # 兼容旧配置
    chroma_persist_directory: str = "data/chroma_db"
    chroma_pool_size: int = 10
    
    # Distributed cache settings (OPT-007)
    redis_hosts: str = ""
    redis_password: Optional[str] = None
    cache_l1_size: int = 1000
    cache_l1_ttl: int = 1800
    cache_l2_ttl: int = 3600
    cache_enable_sync: bool = True
    cache_enable_failover: bool = True
    cache_replication_factor: int = 2
    cache_virtual_nodes: int = 150
    
    # Model quantization settings (OPT-008)
    embedding_model: str = "all-MiniLM-L6-v2"
    use_quantized_embedding: bool = True
    quantization_precision: str = "int8"
    embedding_cache_size: int = 1000
    embedding_batch_size: int = 32
    
    # Sandbox settings
    sandbox_enabled: bool = True
    
    # Everything search settings
    everything_http_url: str = "http://localhost:80/"  # Everything HTTP 服务地址
    search_enabled: bool = True  # 是否启用搜索中转站
    
    # General settings
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()