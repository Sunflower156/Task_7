"""Етап 0. Перевірка, що Ollama, моделі та ChromaDB працюють."""
import sys

import config


def main() -> int:
    try:
        import chromadb
        import ollama
    except ImportError as exc:
        print(f"[FAIL] не встановлено пакет: {exc.name}")
        return 1
    print(f"[OK] chromadb {chromadb.__version__}")

    client = ollama.Client(host=config.OLLAMA_HOST)
    try:
        vector = client.embed(model=config.EMBED_MODEL, input=["test"])["embeddings"][0]
        print(f"[OK] ембединги {config.EMBED_MODEL}: розмірність {len(vector)}")
        reply = client.chat(
            model=config.LLM_MODEL,
            messages=[{"role": "user", "content": "Відповідай одним словом: готовий?"}],
        )
        print(f"[OK] LLM {config.LLM_MODEL}: {reply['message']['content'].strip()}")
    except Exception as exc:  # сервер не запущений або модель не завантажена
        print(f"[FAIL] Ollama: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
