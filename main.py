import math
import sys
from foundry_local_sdk import Configuration, FoundryLocalManager
from ingestion import load_and_chunk_documents
from database import init_db, save_chunks, load_all_documents

def cosine_similarity(a, b):
    """Calculate the cosine similarity index between two raw vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0

def find_relevant(query_embedding, doc_embeddings, top_k=2):
    """Retrieve indices and correlation scores of the most matching documents."""
    scores = []
    for i, doc_emb in enumerate(doc_embeddings):
        score = cosine_similarity(query_embedding, doc_emb)
        scores.append((i, score))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_k]

def main():
    # Initialize SQLite Infrastructure
    init_db()
    
    # SDK Configuration Initializer
    config = Configuration(app_name="foundry_local_rag")
    FoundryLocalManager.initialize(config)
    manager = FoundryLocalManager.instance

    embedding_model = None
    chat_model = None

    try:
        # Load existing records from local database storage
        documents, doc_embeddings = load_all_documents()

        # If database is completely empty, activate the ingestion and embedding generation pipeline
        if not documents:
            print("\n--- Database empty. Initializing Local Data Ingestion ---")
            data_folder = "./data"
            documents = load_and_chunk_documents(data_folder, chunk_size=300, chunk_overlap=50)

            if not documents:
                print(f"Critical Error: No processable documents discovered in '{data_folder}'.")
                print("Please populate the directory with text, md, pdf, or docx files.")
                return

            print(f"Loaded {len(documents)} raw chunks. Initializing embedding engine for serialization...")
            
            # Load embedding engine to vectorize new chunks
            embedding_model = manager.catalog.get_model("qwen3-embedding-0.6b")
            embedding_model.download(lambda p: print(f"\rDownloading embedding model: {p:.1f}%", end="", flush=True))
            print()
            embedding_model.load()
            embedding_client = embedding_model.get_embedding_client()

            # Generate vectors and persist into SQLite
            response = embedding_client.generate_embeddings(documents)
            doc_embeddings = [item.embedding for item in response.data]
            
            save_chunks(documents, doc_embeddings)
            print("Successfully indexed and saved document vectors to local database storage.")
        else:
            print(f"\n[Warm Start] Successfully loaded {len(documents)} document vectors directly from SQLite.")

        # Always prepare the dynamic embedding client for handling incoming runtime queries
        if embedding_model is None:
            embedding_model = manager.catalog.get_model("qwen3-embedding-0.6b")
            embedding_model.load()
            embedding_client = embedding_model.get_embedding_client()

        # Conversational Conversational Engine Setup
        print("Loading local conversational language model...")
        chat_model = manager.catalog.get_model("qwen2.5-0.5b")
        chat_model.download(lambda p: print(f"\rDownloading chat model: {p:.1f}%", end="", flush=True))
        print()
        chat_model.load()
        chat_client = chat_model.get_chat_client()

        print("\n=== Local RAG Intelligence Interface Operational ===")
        print("Enter queries below. Type 'quit' to terminate session.\n")

        # Interactive Pipeline Loop
        while True:
            query = input("Question: ").strip()
            if not query:
                continue
            if query.lower() == "quit":
                break

            # Vectorize user runtime query
            query_response = embedding_client.generate_embedding(query)
            query_embedding = query_response.data[0].embedding

            # Execute brute-force similarity calculations across matrix array
            results = find_relevant(query_embedding, doc_embeddings, top_k=2)
            context = "\n".join(f"- {documents[i]}" for i, _ in results)

            # Construct system role prompts grounded in contextual data boundaries
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Answer the user's question using only the provided context. "
                        "If the context doesn't contain enough information, state that clearly.\n\n"
                        f"Context:\n{context}"
                    ),
                },
                {"role": "user", "content": query},
            ]

            # Secure streaming deployment loop
            print("Answer: ", end="", flush=True)
            for chunk in chat_client.complete_streaming_chat(messages):
                if chunk and hasattr(chunk, 'choices') and chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        print(content, end="", flush=True)
            print("\n")

    except Exception as e:
        print(f"\nExecution encountered an unexpected runtime exception: {e}", file=sys.stderr)

    finally:
        # Guaranteed Memory Cleanup Lifecycle
        print("\nInitiating system hardware resource cleanup...")
        if embedding_model:
            embedding_model.unload()
            print(" -> Detached embedding model from system memory.")
        if chat_model:
            chat_model.unload()
            print(" -> Detached conversation engine from system memory.")
        print("Cleanup operations completed safely.\n")

if __name__ == "__main__":
    main()