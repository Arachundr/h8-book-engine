# h8-book-engine

Движок переписывания/перевода длинных книг. Схема H8: сухой факт-лист → проза → чистка → проверка канона и объёма. Проверен на англоязычной модели Iceman free (`iceman-contributor-free#low`) на 250 главах китайской веб-книги «Мир Бога и Дьявола» / 神魔系統 (2.9 МБ итогового текста).

## Ограничения и честность

- Промпт писательский универсальный, но собран под работу по факт-листу. На другой модели сначала прогоните одну пробную главу и сравните с эталоном.
- У Iceman low болезнь слова «будто» — нужен проход чистки (clean-этап).
- Режим (а) перевод/переписывание по оригиналу: лорбук НЕ нужен. Нужны факт-лист + глоссарий-канон + лор-выборка главы + сверка.
- Режим (б) продолжение своей книги / книга с нуля: сначала модель строит лорбук по имеющемуся тексту/синопсису человека, ведёт память 2–3 прошлых глав, потом пишет по факт-листу сцены. В H8 это не реализовано — концепт/требуемый шаг.

## Структура

- `h8_engine/` — скрипты: `make_facts_prompt.py`, `make_h8_prompt.py`, `make_clean_prompt.py`, `check_chapter.py`, `h8_canon.py`, `run_rewrite.py`, `templates/base.txt`, `RUNBOOK.md`.
- `skill/` — навык `book-adaptation-team` (почищенный).
- `example/` — готовые главы 1–250 (`glavy_H8_01-250.md`, `kniga_H8_01-250.fb2`).
- Сравнение «до/после»: `BEFORE_AFTER.md`.
## Быстрый старт

1. Положите проект в `<project>/`, движок в `<project>/h8_engine/`.
2. Подготовьте `source/`, `final/`, `glossary/`, `lore/` (см. RUNBOOK).
3. `python h8_engine/run_rewrite.py --first 1 --last 1 --dry-run`
4. Ключ API: переменная окружения `OPENCODE_API_KEY` или `~/.config/opencode/opencode.jsonc`.

## Лицензия

MIT.

---

# h8-book-engine (English)

Long-form book rewriting/translation engine. H8 pipeline: dry fact sheet → prose → cleanup → canon/volume check. Tested on the free English-language model Iceman (`iceman-contributor-free#low`) across 250 chapters of the Chinese web novel "World of Gods and Devils" / 神魔系統 (≈2.9 MB of final text).

## Limits and honesty

- The writing prompt is universal but built for fact-sheet-driven work. On another model, run one trial chapter and compare against a reference first.
- Iceman low has a "as if" (будто) tic — a cleanup pass is required.
- Mode (a) translation/rewrite from original: no lorebook needed. Needs fact sheet + glossary-canon + chapter lore selection + verification.
- Mode (b) continuing your own book / from scratch: the model first builds a lorebook from the human's existing text/synopsis, keeps memory of the last 2–3 chapters, then writes scenes from fact sheets. Not implemented in H8 — concept/required step.

## Structure

- `h8_engine/` — scripts: `make_facts_prompt.py`, `make_h8_prompt.py`, `make_clean_prompt.py`, `check_chapter.py`, `h8_canon.py`, `run_rewrite.py`, `templates/base.txt`, `RUNBOOK.md`.
- `skill/` — `book-adaptation-team` skill (sanitized).
- `example/` — finished chapters 1–250 (`glavy_H8_01-250.md`, `kniga_H8_01-250.fb2`).
- Before/after comparison: `BEFORE_AFTER.md`.
## Quick start

1. Put your project in `<project>/`, engine in `<project>/h8_engine/`.
2. Prepare `source/`, `final/`, `glossary/`, `lore/` (see RUNBOOK).
3. `python h8_engine/run_rewrite.py --first 1 --last 1 --dry-run`
4. API key: env `OPENCODE_API_KEY` or `~/.config/opencode/opencode.jsonc`.

## License

MIT.

## Keywords (EN)

novel translation, book rewriting, long-form fiction, chapter pipeline, glossary canon, fact sheet, Iceman, H8 engine, Chinese web novel.