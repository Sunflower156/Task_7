"""Запитання для калібрування порогу та порівняння налаштувань.

expected - slug шпаргалки, де є відповідь (None - стороннє запитання)."""

IN_BASE = [
    ("How to setup session attributes?", "session-management"),
    ("Який алгоритм хешування паролів рекомендує OWASP і з якими параметрами?", "password-storage"),
    ("What is a pepper and where should it be stored?", "password-storage"),
    ("Як запобігти SQL-ін'єкціям у Java?", "sql-injection"),
    ("How to safely insert untrusted data into an HTML attribute?", "xss-prevention"),
    ("Які події безпеки потрібно записувати в журнал?", "logging"),
    ("How to defend an LLM application against indirect prompt injection?", "llm-prompt-injection"),
    ("Як перевіряти вхідні дані: allowlist чи denylist?", "input-validation"),
]

OUT_OF_BASE = [
    ("Як зварити борщ?", None),
    ("Who won the football World Cup in 2018?", None),
    ("Яка столиця Австралії?", None),
]

# Нові запитання, на які відповідає лише дев'ята шпаргалка (CSRF Prevention).
CSRF = [
    ("Що таке synchronizer token pattern?", "csrf-prevention"),
    ("Чи достатньо атрибута SameSite для захисту від CSRF?", "csrf-prevention"),
    ("How to use Fetch Metadata headers against CSRF?", "csrf-prevention"),
]
