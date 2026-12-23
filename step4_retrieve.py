"""Етап 4. Семантичний пошук фрагментів у ChromaDB."""
import argparse
import re

import config
from step3_index import embed, get_collection

MENTION_RE = re.compile(r"(?<![\w.])@([a-z0-9][a-z0-9-]*)", re.IGNORECASE | re.ASCII)


def parse_query(query: str, docs: dict[str, str]) -> tuple[str, list[str]]:
    """Знаходить у запиті шпаргалки: @slug або повну назву. docs: slug -> назва.

    Повертає текст запиту без позначок @slug і список вибраних slug.
    """
    chosen = {m.lower() for m in MENTION_RE.findall(query) if m.lower() in docs}
    text = MENTION_RE.sub(lambda m: "" if m.group(1).lower() in docs else m.group(0), query)
    chosen |= {slug for slug, title in docs.items() if title.lower() in text.lower()}
    return " ".join(text.split()), sorted(chosen)


class Retriever:
    def __init__(self):
        self.collection = get_collection()
        metadatas = self.collection.get(include=["metadatas"])["metadatas"]
        if not metadatas:
            raise RuntimeError("Колекція порожня: спочатку запустіть step3_index.py")
        self.docs = {m["doc"]: m["title"] for m in metadatas}  # slug -> назва

    def search(self, query: str, k: int = config.TOP_K, doc: str | None = None) -> list[dict]:
        """Повертає k фрагментів, найближчих до запиту за змістом."""
        text, chosen = parse_query(query, self.docs)
        if doc:
            chosen = [doc]
        res = self.collection.query(
            query_embeddings=embed([text]),
            n_results=k,
            where={"doc": {"$in": chosen}} if chosen else None,
            include=["documents", "metadatas", "distances"],
        )
        return [{"id": i, "text": t, "metadata": m, "similarity": 1 - d}  # косинусна схожість
                for i, t, m, d in zip(res["ids"][0], res["documents"][0],
                                      res["metadatas"][0], res["distances"][0])]


def best_similarity(hits: list[dict]) -> float:
    return max((h["similarity"] for h in hits), default=0.0)


def is_relevant(hits: list[dict]) -> bool:
    """Чи є в знайденому щось достатньо близьке до запиту."""
    return best_similarity(hits) >= config.MIN_SIMILARITY


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--doc", help="шукати лише в одній шпаргалці (slug)")
    parser.add_argument("-k", type=int, default=config.TOP_K)
    args = parser.parse_args()
    hits = Retriever().search(args.query, args.k, args.doc)
    for hit in hits:
        meta = hit["metadata"]
        print(f"{meta['doc']:<26} sim={hit['similarity']:.3f}  {meta['section']}")
    print(f"Найвища схожість: {best_similarity(hits):.3f} (поріг {config.MIN_SIMILARITY})")


if __name__ == "__main__":
    main()
