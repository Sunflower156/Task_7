"""Етап 4. Калібрування MIN_SIMILARITY.

Запуск (після step3_index.py): python experiments/calibrate.py
Виводить Markdown-таблицю найвищої схожості та пропонує поріг посередині між групами."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from step4_retrieve import Retriever, best_similarity  # noqa: E402

from questions import CSRF, IN_BASE, OUT_OF_BASE  # noqa: E402


def main():
    retriever = Retriever()
    rows, inside, outside = [], [], []
    for question, expected in IN_BASE + CSRF + OUT_OF_BASE:
        hits = retriever.search(question)
        best = best_similarity(hits)
        top = hits[0]["metadata"]["doc"] if hits else "-"
        (inside if expected else outside).append(best)
        verdict = "-" if expected is None else ("так" if top == expected else "НІ")
        rows.append(f"| {question} | {expected or 'стороннє'} | {top} | {best:.3f} | {verdict} |")
    print("| Запитання | Очікувана шпаргалка | Знайдено першою | Найвища схожість | Влучання |")
    print("|---|---|---|---|---|")
    print("\n".join(rows))
    low, high = min(inside), max(outside)
    print(f"\nМінімум серед запитань із бази: {low:.3f}; максимум серед сторонніх: {high:.3f}")
    if low > high:
        print(f"Рекомендований MIN_SIMILARITY = {(low + high) / 2:.2f}")
    else:
        print("Групи перетинаються: поріг не розділяє їх повністю, оберіть компроміс і опишіть у звіті.")


if __name__ == "__main__":
    main()
