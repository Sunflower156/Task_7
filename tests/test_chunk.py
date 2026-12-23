"""Тести етапу 2: метадані, заголовки, блоки коду, розмір чанків."""
import re

import pytest

import config
from step2_chunk import (chunk_document, clean_heading, fit, load_documents, pack,
                         parse_document, slugify, split_blocks, split_sections)

META = "---\ntitle: Demo Cheat Sheet\nslug: demo\nurl: https://example.org/demo.html\ntopic: t\n---\n"


def test_parse_document_reads_metadata_and_bom():
    meta, body = parse_document("\ufeff" + META + "# Demo\n\ntext\n")
    assert meta["slug"] == "demo" and meta["url"].startswith("https://")
    assert body.startswith("# Demo")


def test_parse_document_requires_fields():
    with pytest.raises(ValueError, match="url"):
        parse_document("---\ntitle: A\nslug: a\n---\ntext")
    with pytest.raises(ValueError):
        parse_document("# no metadata")


@pytest.mark.parametrize("raw, expected", [
    ("Use `bcrypt`", "Use bcrypt"),
    ("[OAuth](https://x) 2.0", "OAuth 2.0"),
    ("C\\# and **bold**", "C# and bold"),
])
def test_clean_heading(raw, expected):
    assert clean_heading(raw) == expected


def test_slugify_matches_site_anchors():
    assert slugify("Hashing vs Encryption") == "hashing-vs-encryption"
    assert slugify("Output Encoding for “HTML Contexts”") == "output-encoding-for-html-contexts"
    assert slugify("Manually escaping (STRONGLY DISCOURAGED)") == "manually-escaping-strongly-discouraged"


def test_sections_ignore_hash_inside_code_and_skip_references():
    body = ("# Title\nintro\n## Setup\n```python\n# not a heading\n```\n"
            "### Sub\nx\n## References\n- link\n### Deeper\ny\n## Last\nz\n")
    sections = split_sections(body)
    paths = [s["path"] for s in sections]
    assert paths == ["Overview", "Setup", "Setup > Sub", "References",
                     "References > Deeper", "Last"]
    assert "# not a heading" in "\n".join(sections[1]["lines"])
    assert [s["skip"] for s in sections] == [False, False, False, True, True, False]


def test_duplicate_headings_get_unique_anchors():
    sections = split_sections("## Use Case\na\n## Use Case\nb\n## Use Case\nc\n")
    assert [s["anchor"] for s in sections[1:]] == ["use-case", "use-case_1", "use-case_2"]


def test_split_blocks_keeps_code_with_blank_lines_whole():
    text = "para one\n\n```\nline1\n\nline2\n```\n\npara two"
    assert split_blocks(text) == ["para one", "```\nline1\n\nline2\n```", "para two"]


def test_pack_respects_limit_and_overlap():
    units = [f"unit{i:02d} " + "x" * 40 for i in range(20)]
    chunks = pack(units, 200, 60)
    assert all(len(c) <= 200 for c in chunks)
    for left, right in zip(chunks, chunks[1:]):  # останній блок повторюється
        assert left.split("\n\n")[-1] == right.split("\n\n")[0]


def test_fit_splits_long_code_with_fences():
    code = "```python\n" + "\n".join(f"print({i})  # {'y' * 30}" for i in range(80)) + "\n```"
    parts = fit(code, 400)
    assert len(parts) > 1
    for part in parts:
        assert len(part) <= 400
        assert part.startswith("```python\n") and part.endswith("\n```")


def test_fit_splits_long_sentence_text():
    text = " ".join(f"Sentence number {i} is here." for i in range(100))
    parts = fit(text, 300)
    assert all(len(p) <= 300 for p in parts)
    assert " ".join(parts).split() == text.split()


def test_chunk_document_metadata_and_anchor():
    doc = META + "# Demo\n\nIntro text.\n\n## Use `bcrypt`\n\n```\ncode\n```\n\n## References\n\nskip me\n"
    chunks = chunk_document(doc)
    assert [c["id"] for c in chunks] == ["demo:overview:0", "demo:use-bcrypt:0"]
    assert chunks[1]["metadata"]["url"] == "https://example.org/demo.html#use-bcrypt"
    assert chunks[1]["metadata"]["has_code"] is True
    assert chunks[1]["text"].startswith("Demo Cheat Sheet | Section: Use bcrypt\n")
    assert all("skip me" not in c["text"] for c in chunks)


def test_real_documents():
    """Підготовлені шпаргалки з data/docs коректно діляться на фрагменти."""
    chunks = load_documents()
    docs = {c["metadata"]["doc"] for c in chunks}
    assert {"authentication", "password-storage", "session-management", "sql-injection",
            "xss-prevention", "input-validation", "logging", "llm-prompt-injection"} <= docs
    ids = [c["id"] for c in chunks]
    assert len(ids) == len(set(ids))
    for c in chunks:
        assert len(c["text"]) <= config.CHUNK_SIZE
        fences = re.findall(r"(?m)^\s*```", c["text"])
        assert len(fences) % 2 == 0, c["id"]  # жоден блок коду не залишився відкритим
        assert c["metadata"]["url"].startswith("https://cheatsheetseries.owasp.org/")
