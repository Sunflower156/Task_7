"""Додаткове завдання етапу 0: порівняння швидкості та якості двох LLM.

Запуск: python experiments/compare_llm.py gemma3:4b gemma4:e4b
Для кожного запитання один раз шукає фрагменти, потім генерує відповідь кожною
моделлю. Виводить час, кількість посилань і попередження; повні відповіді
зберігає в experiments/llm_answers.md для ручної оцінки якості."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from step4_retrieve import Retriever  # noqa: E402
from step5_generate import answer  # noqa: E402

from questions import IN_BASE  # noqa: E402

OUT = Path(__file__).resolve().parent / "llm_answers.md"


def main():
    models = sys.argv[1:] or ["gemma3:4b", "gemma4:e4b"]
    retriever = Retriever()
    rows, log = [], ["# Відповіді моделей\n"]
    for question, _ in IN_BASE[:5]:
        hits = retriever.search(question)
        log.append(f"## {question}\n")
        for model in models:
            config.LLM_MODEL = model
            start = time.perf_counter()
            result = answer(question, retriever, hits)
            seconds = time.perf_counter() - start
            rows.append(f"| {question} | {model} | {seconds:.1f} | {len(result['sources'])} | "
                        f"{'; '.join(result['warnings']) or '-'} |  |")
            log.append(f"### {model} ({seconds:.1f} с)\n\n{result['answer']}\n")
    print("| Запитання | Модель | Час, с | Посилань | Попередження | Оцінка 1-5 (вручну) |")
    print("|---|---|---|---|---|---|")
    print("\n".join(rows))
    OUT.write_text("\n".join(log), encoding="utf-8")
    print(f"\nПовні відповіді: {OUT}")


if __name__ == "__main__":
    main()
