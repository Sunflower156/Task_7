"""Спільні фікстури. Тести не потребують Ollama: ембединги замінено детермінованою
хеш-функцією «мішка слів», а LLM - заглушкою."""
import hashlib
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DIM = 256


def fake_embed(texts):
    vectors = []
    for text in texts:
        vector = [0.0] * DIM
        for word in re.findall(r"\w+", text.lower()):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % DIM] += 1.0
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        vectors.append([v / norm for v in vector])
    return vectors


@pytest.fixture
def fake_index(tmp_path, monkeypatch):
    """Тимчасова колекція ChromaDB із кількома фрагментами та підміненими ембедингами."""
    import config
    import step3_index
    import step4_retrieve

    monkeypatch.setattr(config, "CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setattr(step3_index, "embed", fake_embed)
    monkeypatch.setattr(step4_retrieve, "embed", fake_embed)

    def chunk(doc, title, section, text, n=0):
        return {"id": f"{doc}:{section.lower()}:{n}",
                "text": f"{title} | Section: {section}\n{text}",
                "metadata": {"doc": doc, "title": title, "section": section, "topic": "t",
                             "has_code": False, "url": f"https://x/{doc}#{section.lower()}"}}

    chunks = [
        chunk("password-storage", "Password Storage Cheat Sheet", "Peppering",
              "A pepper is a secret added to the password before hashing, stored separately."),
        chunk("password-storage", "Password Storage Cheat Sheet", "Argon2id",
              "Use Argon2id with a minimum configuration of 19 MiB of memory."),
        chunk("sql-injection", "SQL Injection Prevention Cheat Sheet", "Parameterized Queries",
              "Use prepared statements with parameterized queries to stop SQL injection."),
        chunk("session-management", "Session Management Cheat Sheet", "Cookies",
              "Set the Secure and HttpOnly attributes on the session cookie."),
    ]
    count = step3_index.build_index(chunks, reset=True)
    return chunks, count
