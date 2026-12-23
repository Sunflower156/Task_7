"""Етап 1 (допоміжний). Готує data/docs/<slug>.md з оригіналів у data/raw.

Робить те саме, що й ручна обробка з методички, але відтворювано, і веде журнал
кожної заміни (data/prepare_log.md), щоб усі зміни можна було перевірити вручну:
  * додає блок метаданих;
  * посилання [текст](адреса) -> текст (поза кодом);
  * видаляє зображення (важливі схеми замінює одним реченням);
  * видаляє HTML-теги поза блоками коду та інлайн-кодом;
  * видаляє розділи References / Related Articles разом із вмістом;
  * нічого не змінює всередині ``` / ~~~ блоків та `інлайн-коду`.
"""
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RAW, DOCS = BASE / "data" / "raw", BASE / "data" / "docs"
LOG = BASE / "data" / "prepare_log.md"
ACCESSED = "2026-12-19"

SHEETS = [  # файл, slug, topic
    ("Authentication", "authentication", "authentication"),
    ("Password_Storage", "password-storage", "authentication"),
    ("Session_Management", "session-management", "sessions"),
    ("SQL_Injection_Prevention", "sql-injection", "injection"),
    ("Cross_Site_Scripting_Prevention", "xss-prevention", "injection"),
    ("Input_Validation", "input-validation", "validation"),
    ("Logging", "logging", "monitoring"),
    ("LLM_Prompt_Injection_Prevention", "llm-prompt-injection", "ai"),
    # самостійне завдання: дев'ята шпаргалка
    ("Cross-Site_Request_Forgery_Prevention", "csrf-prevention", "sessions"),
]

# Схеми, що містять інформацію, якої немає в тексті, замінюємо одним реченням.
IMAGE_TEXT = {
    "Logging_Cheat_Sheet.drawio.png": (
        "Diagram (replaced with text): business applications in FRONTEND 1, MIDDLEWARE 1 "
        "and BACKEND 1 send logs to the log collector in MIDDLEWARE 3, which stores them "
        "in BACKEND 2, while the separate log loader application reads them from storage "
        "for the UI in FRONTEND 2, so saving and downloading logs use different "
        "applications and different network accesses (ports)."
    ),
}

SKIP = {"references", "related articles"}
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
INLINE_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")
URL = r"\((?:[^()\s]|\([^()]*\))*(?:\s+\"[^\"]*\")?\)"  # адреса, можливо з дужками
IMAGE_RE = re.compile(r"!\[([^\]]*)\]" + URL)
LINK_RE = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\]]*\])+)\]" + URL)
TAG_RE = re.compile(r"<!--.*?-->|</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>")


def mask_inline(line):
    spans = []

    def keep(m):
        spans.append(m.group(0))
        return f"\x00{len(spans) - 1}\x00"

    return INLINE_RE.sub(keep, line), spans


def unmask(line, spans):
    return re.sub(r"\x00(\d+)\x00", lambda m: spans[int(m.group(1))], line)


def clean(name, text, log):
    out, fence, skip_level = [], None, None
    for number, line in enumerate(text.splitlines(), 1):
        marker = FENCE_RE.match(line)
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            if skip_level is None:
                out.append(line)
            continue
        if marker:
            fence = marker.group(1)
            if skip_level is None:
                out.append(line)
            continue
        heading = HEADING_RE.match(line)
        if heading:
            level, title = len(heading.group(1)), heading.group(2).strip().lower()
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and title in SKIP:
                skip_level = level
                log.append(f"| {name} | {number} | розділ видалено | `{line.strip()}` |")
                continue
        if skip_level is not None:
            continue

        masked, spans = mask_inline(line)
        new = masked

        def image(m):
            target = m.group(0)
            for key, sentence in IMAGE_TEXT.items():
                if key in target:
                    log.append(f"| {name} | {number} | зображення -> речення | `{key}` |")
                    return sentence
            log.append(f"| {name} | {number} | зображення видалено | `{unmask(target, spans)}` |")
            return ""

        new = IMAGE_RE.sub(image, new)
        links = len(LINK_RE.findall(new))
        new = LINK_RE.sub(r"\1", new)
        if links:
            log.append(f"| {name} | {number} | посилань -> текст: {links} | |")
        for tag in TAG_RE.findall(new):
            log.append(f"| {name} | {number} | HTML-тег видалено | `{unmask(tag, spans)}` |")
        new = TAG_RE.sub("", new)
        new = unmask(new, spans)
        if new.strip() == "" and line.strip() != "":
            continue  # рядок, що складався лише із зображення/тегу
        out.append(new.rstrip() if new != line else line)

    result = "\n".join(out)
    result = re.sub(r"\n{3,}", "\n\n", result).strip() + "\n"
    return result


def main():
    DOCS.mkdir(parents=True, exist_ok=True)
    log = ["| файл | рядок | дія | деталі |", "|---|---|---|---|"]
    for stem, slug, topic in SHEETS:
        fname = f"{stem}_Cheat_Sheet.md"
        raw = (RAW / fname).read_text(encoding="utf-8").lstrip("\ufeff")
        body = clean(fname, raw, log)
        h1 = body.splitlines()[0]
        if not h1.startswith("# "):
            sys.exit(f"{fname}: перший рядок не є заголовком H1")
        title = h1[2:].strip()
        meta = (
            "---\n"
            f"title: {title}\n"
            f"slug: {slug}\n"
            f"url: https://cheatsheetseries.owasp.org/cheatsheets/{stem}_Cheat_Sheet.html\n"
            f"source: https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/{fname}\n"
            f"topic: {topic}\n"
            f"accessed: {ACCESSED}\n"
            "license: CC BY-SA 4.0\n"
            "---\n"
        )
        (DOCS / f"{slug}.md").write_text(meta + body, encoding="utf-8")
        print(f"{slug}.md готово")
    LOG.write_text("# Журнал підготовки документів\n\n" + "\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
