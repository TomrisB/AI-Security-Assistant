import sqlite3
import json
from typing import List, Tuple, Dict, Any

DB_NAME = "rag_storage.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text_chunk TEXT NOT NULL,
                embedding TEXT NOT NULL,
                source_file TEXT NOT NULL
            )
        """)
        conn.commit()

def save_chunks(structured_chunks: List[Dict[str, Any]], embeddings: List[List[float]]):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        for item, emb in zip(structured_chunks, embeddings):
            emb_json = json.dumps(emb)
            cursor.execute(
                "INSERT INTO documents (text_chunk, embedding, source_file) VALUES (?, ?, ?)",
                (item["text"], emb_json, item["source"])
            )
        conn.commit()

def load_all_documents() -> Tuple[List[Dict[str, Any]], List[List[float]]]:
    chunks_with_meta = []
    embeddings = []
    
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT text_chunk, embedding, source_file FROM documents")
        rows = cursor.fetchall()
        
        for row in rows:
            chunks_with_meta.append({"text": row[0], "source": row[2]})
            embeddings.append(json.loads(row[1]))
            
    return chunks_with_meta, embeddings

def clear_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM documents")
        conn.commit()