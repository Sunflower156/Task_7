"""Етап 2. Поділ Markdown-документів на фрагменти (чанки) за заголовками."""
import json
import re
import unicodedata
from collections import Counter

import config

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.ASCII)
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})", re.ASCII)
SKIP_SECTIONS = {"references", "related articles"}
REQUIRED = ("title", "slug", "url")


def parse_document(text: str) -> tuple[dict, str]:
    """Відокремлює метадані (блок між рядками ---) від тексту Markdown."""
    text = text.lstrip(chr(0xFEFF))  # позначка BOM на початку файлу
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.DOTALL | re.ASCII)
    if not match:
        raise ValueError("на початку файлу немає блоку метаданих між рядками ---")
    meta = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator:
            meta[key.strip()] = value.strip().strip('"')
    missing = [key for key in REQUIRED if not meta.get(key)]
    if missing:
        raise ValueError(f"у метаданих немає полів: {', '.join(missing)}")
    return meta, text[match.end():]


def clean_heading(title: str) -> str:
    title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title, flags=re.ASCII)  # посилання -> текст
    title = re.sub(r"\\(.)", r"\1", title, flags=re.ASCII)  # C\# -> C#
    return title.replace("`", "").replace("**", "").strip()


def slugify(title: str) -> str:
    """Якір розділу, як на сайті cheatsheetseries.owasp.org."""
    value = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.ASCII).strip().lower()
    return re.sub(r"[-\s]+", "-", value, flags=re.ASCII)


def closes(line: str, fence: str) -> bool:
    line = line.strip()
    return line.startswith(fence) and not line.strip(fence[0])


def split_sections(body: str) -> list[dict]:
    """Ділить текст за заголовками H2-H6; рядки з # усередині коду заголовками не є."""
    current = {"path": "Overview", "anchor": "", "skip": False, "lines": []}
    sections, stack, seen, fence = [current], [], Counter(), None
    for line in body.splitlines():
        marker = FENCE_RE.match(line)
        heading = None if fence or marker else HEADING_RE.match(line)
        if fence:
            if closes(line, fence):
                fence = None
        elif marker:
            fence = marker.group(1)
        if not heading:
            current["lines"].append(line)
            continue
        level, name = len(heading.group(1)), clean_heading(heading.group(2))
        if level == 1:  # назва документа вже є в метаданих
            continue
        base = anchor = slugify(name)
        if seen[base]:  # однакові заголовки: use-case, use-case_1, use-case_2
            anchor = f"{base}_{seen[base]}"
        seen[base] += 1  # виправлено: у методичці третій дублікат знову отримував _1
        stack = [item for item in stack if item[0] < level] + [(level, name)]
        names = [n for _, n in stack]
        current = {"path": " > ".join(names), "anchor": anchor, "lines": [],
                   "skip": any(n.lower() in SKIP_SECTIONS for n in names)}
        sections.append(current)
    return sections


def split_blocks(text: str) -> list[str]:
    """Абзаци, списки й таблиці розділяє порожній рядок; блок коду лишається цілим."""
    blocks, current, fence = [], [], None

    def flush():
        if current:
            blocks.append("\n".join(current))
            current.clear()

    for line in text.splitlines():
        marker = FENCE_RE.match(line)
        if fence:
            current.append(line)
            if closes(line, fence):
                fence = None
                flush()
        elif marker:
            flush()
            fence = marker.group(1)
            current.append(line)
        elif line.strip():
            current.append(line)
        else:
            flush()
    flush()
    return blocks


def pack(units: list[str], max_len: int, overlap: int, sep: str = "\n\n") -> list[str]:
    """Збирає одиниці у чанки <= max_len; останні одиниці чанка повторюються в наступному."""
    chunks, current = [], []
    size = lambda parts: len(sep.join(parts))  # noqa: E731
    for unit in units:
        if current and size(current + [unit]) > max_len:
            chunks.append(sep.join(current))
            tail = []
            for previous in reversed(current):
                if size([previous] + tail) > overlap:
                    break
                tail.insert(0, previous)
            current = tail if size(tail + [unit]) <= max_len else []
        current.append(unit)
    if current:
        chunks.append(sep.join(current))
    return chunks


def hard_cut(text: str, max_len: int) -> list[str]:
    pieces = []
    while len(text) > max_len:
        cut = text.rfind(" ", 0, max_len)
        cut = cut if cut > 0 else max_len
        pieces.append(text[:cut])
        text = text[cut:].lstrip()
    return pieces + [text] if text else pieces


def fit(block: str, max_len: int) -> list[str]:
    """Ділить задовгий блок: код за рядками, текст за рядками та реченнями."""
    if len(block) <= max_len:
        return [block]
    lines = block.split("\n")
    marker = FENCE_RE.match(lines[0])
    if marker:  # кожна частина коду має свої огорожі
        opening, closing = lines[0], marker.group(1)
        room = max_len - len(opening) - len(closing) - 2
        body = lines[1:-1] if closes(lines[-1], closing) else lines[1:]
        units = [piece for line in body for piece in hard_cut(line, room)]
        return [f"{opening}\n{part}\n{closing}" for part in pack(units, room, 0, "\n")]
    if len(lines) > 1:
        return pack([p for line in lines for p in fit(line, max_len)], max_len, 0, "\n")
    sentences = re.split(r"(?<=[.!?])\s+", block, flags=re.ASCII)
    return pack([p for s in sentences for p in hard_cut(s, max_len)], max_len, 0, " ")


def chunk_document(text: str) -> list[dict]:
    meta, body = parse_document(text)
    chunks = []
    for section in split_sections(body):
        content = "\n".join(section["lines"]).strip()
        if not content or section["skip"]:
            continue
        header = f"{meta['title']} | Section: {section['path']}\n"
        limit = config.CHUNK_SIZE - len(header)
        units = [piece for block in split_blocks(content) for piece in fit(block, limit)]
        anchor = section["anchor"]
        for n, part in enumerate(pack(units, limit, config.CHUNK_OVERLAP)):
            chunks.append({
                "id": f"{meta['slug']}:{anchor or 'overview'}:{n}",
                "text": header + part,  # заголовок додає чанку контекст
                "metadata": {
                    "doc": meta["slug"], "title": meta["title"], "section": section["path"],
                    "topic": meta.get("topic", ""), "has_code": "```" in part,
                    "url": meta["url"] + (f"#{anchor}" if anchor else ""),
                },
            })
    return chunks


def load_documents(folder=config.DOCS_DIR) -> list[dict]:
    chunks, slugs = [], set()
    for path in sorted(folder.glob("*.md")):
        try:
            part = chunk_document(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
        if not part:
            raise ValueError(f"{path.name}: у документі немає тексту")
        slug = part[0]["metadata"]["doc"]
        if slug in slugs:
            raise ValueError(f"{path.name}: slug '{slug}' уже використано в іншому файлі")
        slugs.add(slug)
        chunks += part
    return chunks


def load_jsonl(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    chunks = load_documents()
    if not chunks:
        raise SystemExit(f"У папці {config.DOCS_DIR} немає файлів .md (див. етап 1)")
    with open(config.CHUNKS_PATH, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    lengths = [len(c["text"]) for c in chunks]
    print(f"Чанків: {len(chunks)}; довжина min/avg/max: "
          f"{min(lengths)}/{sum(lengths) // len(lengths)}/{max(lengths)}")
    for doc, count in sorted(Counter(c["metadata"]["doc"] for c in chunks).items()):
        print(f"  {doc:<28} {count}")
    print(f"Чанків із кодом: {sum(c['metadata']['has_code'] for c in chunks)}")


if __name__ == "__main__":
    main()
