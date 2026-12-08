# Code reference (backend): typing_assist

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/typing_assist/routes.py`

Typing assist (read-only): /typing-assist/vocabulary and /typing-assist/similar.

- `vocabulary(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Words and word pairs from the names this user may already see.
- `similar(kind: str=Query(..., description='item \| vendor \| organization \| machine'), q: str=Query('', descr…`: Records whose name looks like `q` (typos, word order, legal-form words).

### `app/modules/typing_assist/service.py`

Typing assist: the word list the browser completes / spell-checks from, and

- `tokenize(text: str \| None)`: Lower-case words of 2 to 30 letters / digits. Numbers on their own
- `count_text(words: Counter, bigrams: Counter, texts)`: Add every text's words and consecutive word pairs (never across two
- `clear_cache()`: 
- `allowed_sources(db: Session, user: User)`: Source keys this user may read words from (same checks as the list routes).
- `get_vocabulary(db: Session, user: User)`: 
- `score_pairs(query: str, candidates, noise: bool)`: candidates: iterable of (id, code, name, alt_name \| None). Returns
- `ensure_kind_allowed(db: Session, user: User, kind: str)`: 403 with the real reason when the user can't read this kind of record.
- `similar_records(db: Session, user: User, kind: str, q: str \| None, limit: int=5)`: 
- _21 private name(s) not listed_

