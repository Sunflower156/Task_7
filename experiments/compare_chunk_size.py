"""Самостійне завдання етапу 2: порівняння пошуку для CHUNK_SIZE 500, 1500 і 3000.

Запуск: python experiments/compare_chunk_size.py
Для кожного розміру будує окрему колекцію (основну колекцію не змінює) і виводить
таблицю: чи знайдено потрібну шпаргалку першою, її схожість і розділ."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
import step2_chunk  # noqa: E402
import step3_index  # noqa: E402
from step4_retrieve import Retriever  # noqa: E402

from questions import IN_BASE  # noqa: E402

SIZES = (500, 1500, 3000)
QUESTIONS = IN_BASE[:5]


def main():
    base_collection = config.COLLECTION
    results = {}
    for size in SIZES:
        config.CHUNK_SIZE = size
        config.COLLECTION = f"{base_collection}_cs{size}"
        chunks = step2_chunk.load_documents()
        step3_index.build_index(chunks, reset=True)
        retriever = Retriever()
        for question, expected in QUESTIONS:
            hits = retriever.search(question, k=3)
            first = hits[0]
            ok = sum(h["metadata"]["doc"] == expected for h in hits)
            results[(question, size)] = (
                f"{first['similarity']:.3f}, {ok}/3 з потрібної, «{first['metadata']['section']}»")
        print(f"CHUNK_SIZE={size}: {len(chunks)} чанків")
    config.COLLECTION = base_collection

    print("\n| Запитання | " + " | ".join(f"CHUNK_SIZE={s}" for s in SIZES) + " |")
    print("|---|" + "---|" * len(SIZES))
    for question, _ in QUESTIONS:
        print(f"| {question} | " + " | ".join(results[(question, s)] for s in SIZES) + " |")


if __name__ == "__main__":
    main()
