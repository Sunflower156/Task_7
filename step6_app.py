"""Етап 6. Консольний інтерфейс."""
from step4_retrieve import Retriever
from step5_generate import answer

HELP = ("Команди: /help, /docs (список шпаргалок), /context (знайдені фрагменти), /exit. "
        "Щоб шукати в одній шпаргалці, додайте до запиту @slug.")


def main():
    retriever, last_hits = Retriever(), []
    print("RAG-асистент OWASP Cheat Sheet Series. " + HELP)
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question:
            continue
        if question == "/exit":
            break
        if question == "/help":
            print(HELP)
            continue
        if question == "/docs":
            for slug, title in sorted(retriever.docs.items()):
                print(f"  @{slug:<28} {title}")
            continue
        if question == "/context":
            for number, hit in enumerate(last_hits, 1):
                print(f"--- [{number}] {hit['id']}\n{hit['text'][:500]}")
            continue
        try:
            result = answer(question, retriever)
        except Exception as exc:
            print(f"Помилка: {exc}")
            continue
        last_hits = result["hits"]
        print("\n" + result["answer"])
        for source in result["sources"]:
            print(f"  [{source['n']}] {source['title']} - {source['url']}")
        for warning in result["warnings"]:
            print("  УВАГА:", warning)


if __name__ == "__main__":
    main()
