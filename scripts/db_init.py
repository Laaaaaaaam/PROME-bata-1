#!/usr/bin/env python3
"""Database initialization script for ChromaDB and Knowledge Graph"""

import os
import json
from pathlib import Path
from datetime import datetime


def init_chromadb():
    """Initialize ChromaDB vector database"""
    try:
        import chromadb
        
        # 创建数据目录
        chroma_dir = Path("data/chroma_db")
        chroma_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化 ChromaDB (使用新 API)
        client = chromadb.PersistentClient(path=str(chroma_dir.absolute()))
        
        # 创建知识集合
        collection = client.get_or_create_collection(
            name="web_knowledge",
            metadata={"description": "网页学习知识库"}
        )
        
        print(f"ChromaDB initialized at: {chroma_dir.absolute()}")
        print(f"Collection 'web_knowledge' created/verified")
        
        return client
        
    except Exception as e:
        print(f"Error initializing ChromaDB: {e}")
        raise


def init_knowledge_graph():
    """Initialize knowledge graph using NetworkX (lightweight alternative to Neo4j)"""
    try:
        import networkx as nx
        
        # 创建数据目录
        graph_dir = Path("data")
        graph_dir.mkdir(parents=True, exist_ok=True)
        
        graph_path = graph_dir / "knowledge_graph.json"
        
        # 创建或加载图
        if graph_path.exists():
            with open(graph_path, 'r', encoding='utf-8') as f:
                G = nx.node_link_graph(json.load(f))
            print(f"Loaded existing knowledge graph from: {graph_path}")
        else:
            G = nx.DiGraph()
            print("Created new knowledge graph")
        
        # 添加元数据节点
        G.graph['created_at'] = datetime.utcnow().isoformat()
        G.graph['description'] = 'PROME 网页学习知识图谱'
        
        # 保存初始图
        with open(graph_path, 'w', encoding='utf-8') as f:
            json.dump(nx.node_link_data(G), f, ensure_ascii=False, indent=2)
        
        print(f"Knowledge graph initialized at: {graph_path.absolute()}")
        
        return G
        
    except Exception as e:
        print(f"Error initializing knowledge graph: {e}")
        raise


def verify_directories():
    """Verify and create necessary directories"""
    dirs = [
        "data/chroma_db",
        "logs"
    ]
    
    for dir_path in dirs:
        path = Path(dir_path)
        path.mkdir(parents=True, exist_ok=True)
        print(f"Directory verified: {path.absolute()}")
    
    # 确保 vector_db.json 的父目录存在
    vector_db_path = Path("data/vector_db.json")
    vector_db_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Directory verified: {vector_db_path.parent.absolute()}")


if __name__ == "__main__":
    print("=" * 60)
    print("PROME Database Initialization")
    print("=" * 60)
    
    try:
        # 1. 验证目录
        print("\n[1/3] Verifying directories...")
        verify_directories()
        
        # 2. 初始化 ChromaDB
        print("\n[2/3] Initializing ChromaDB...")
        client = init_chromadb()
        
        # 3. 初始化知识图谱
        print("\n[3/3] Initializing Knowledge Graph...")
        graph = init_knowledge_graph()
        
        print("\n" + "=" * 60)
        print("✅ Database initialization completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Database initialization failed: {e}")
        raise