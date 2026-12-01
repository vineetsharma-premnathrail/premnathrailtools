"""Store › Item Master › Find duplicates (owner, 2026-11-23).

One click lists groups of items that are probably the same thing, so the
Item Master owner can block the extra one (same idea as Procurement › Vendors
› Find duplicates):

* same_name_spec — the same name (case, punctuation and word order ignored)
                   AND the same technical specification ("M6*20" = "M6 x 20" =
                   "m6X20"); two items with the same name and no
                   specification at all count here too;
* similar_name   — the same technical specification and a name with a spelling
                   slip ("TAPER WASHER" / "TAPPER WASHER", "HEX BOLT" / "HEX BOLTS");
                   an extra word, another number or an opposite (MALE / FEMALE)
                   is a different item and is not listed.

The same name with a DIFFERENT specification (HEX BOLT M6*20 / HEX BOLT M6*25)
is not a duplicate and is never listed. Read-only: nothing is changed."""
from __future__ import annotations

import re
from collections import defaultdict
from difflib import SequenceMatcher

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.store.models.item import StoreItem
from app.modules.store.models.stock_transaction import StoreStockTransaction
from app.modules.store.models.valuation import StoreItemValuation
from app.modules.store.services.item_similar import name_key, words

WORD_SIMILAR_AT = 0.7
KINDS = ("same_name_spec", "similar_name")
# Word pairs that look alike but name different items.
_OPPOSITES = {frozenset(p) for p in (("male", "female"), ("left", "right"), ("lh", "rh"), ("inner", "outer"),
                                     ("upper", "lower"), ("front", "rear"), ("inlet", "outlet"), ("input", "output"),
                                     ("top", "bottom"), ("open", "close"), ("hot", "cold"), ("min", "max"))}


def _word_typo(x: str, y: str) -> bool:
    if any(ch.isdigit() for ch in x + y) or min(len(x), len(y)) < 3 or frozenset((x, y)) in _OPPOSITES:
        return False  # a number / size, a one-letter type (TYPE C / F) or an opposite is a real difference
    return SequenceMatcher(None, x, y, autojunk=False).ratio() >= WORD_SIMILAR_AT


def spelling_variant(a: str, b: str) -> bool:
    """Two name keys that differ only by a spelling slip in one or two words
    ("TAPER WASHER" / "TAPPER WASHER", "SHORT BEND" / "SHORT BAND"). An extra
    word (HEX NUT / SS HEX NUT), another number (4 PIN / 5 PIN) or another
    colour (BLACK / BLUE) is a different item."""
    wa, wb = a.split(), b.split()
    if len(wa) != len(wb):
        return False
    da = [w for w in wa if w not in wb]
    db = [w for w in wb if w not in wa]
    if not da or len(da) != len(db) or len(da) > 2:
        return False
    return all(any(_word_typo(x, y) for y in db) for x in da)


def spec_key(text: str | None) -> str:
    """Specification with case, spaces and the size separator ignored but the
    ORDER kept: "M6*20", "M6 x 20" and "m6X20" match; "M20*6" does not."""
    s = (text or "").lower().replace("×", "x")
    s = re.sub(r"(?<=\d)\s*[x*]\s*(?=[a-z]?\d)", " ", s)
    return " ".join(words(s))


def _spec(it: StoreItem) -> str | None:
    return it.specification or it.description


def _code_order(code: str | None) -> tuple:
    c = code or ""
    return (0, len(c), c) if c.isdigit() else (1, 0, c)


def find_duplicate_groups(db: Session) -> tuple[list[dict], int]:
    items = db.query(StoreItem).all()
    stock = dict(db.query(StoreItemValuation.item_id, func.sum(StoreItemValuation.qty))
                 .group_by(StoreItemValuation.item_id).all())
    moves = dict(db.query(StoreStockTransaction.item_id, func.count(StoreStockTransaction.id))
                 .group_by(StoreStockTransaction.item_id).all())
    rows = {it.id: {"id": it.id, "item_code": it.item_code, "item_name": it.item_name,
                    "specification": _spec(it), "category": it.category, "subcategory": it.subcategory,
                    "uom": it.uom, "status": it.status, "legacy_code": it.legacy_code,
                    "stock_qty": float(stock.get(it.id) or 0), "movements": int(moves.get(it.id) or 0)}
            for it in items}
    groups: list[dict] = []

    def add(kind: str, reason: str, ids) -> None:
        ids = sorted(set(ids), key=lambda i: _code_order(rows[i]["item_code"]))
        if len(ids) > 1:
            groups.append({"kind": kind, "reason": reason, "items": [rows[i] for i in ids]})

    # spec key -> name key -> item ids
    by_spec: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for it in items:
        nk = name_key(it.item_name)
        if nk:
            by_spec[spec_key(_spec(it))][nk].append(it.id)

    for sk, names in by_spec.items():
        for ids in names.values():
            first = rows[ids[0]]
            add("same_name_spec",
                f"Same name and specification: {first['item_name']} · {first['specification']}" if sk
                else f"Same name, no specification: {first['item_name']}", ids)
        if not sk or len(names) < 2:
            continue  # without a specification a similar name says too little
        keys = sorted(names)
        parent = {k: k for k in keys}

        def root(k: str) -> str:
            while parent[k] != k:
                parent[k] = parent[parent[k]]
                k = parent[k]
            return k

        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                if spelling_variant(a, b):
                    parent[root(b)] = root(a)
        clusters: dict[str, list[str]] = defaultdict(list)
        for k in keys:
            clusters[root(k)].append(k)
        for cluster in clusters.values():
            if len(cluster) > 1:
                ids = [i for k in cluster for i in names[k]]
                add("similar_name", f"Same specification {rows[ids[0]]['specification']}, similar names", ids)

    order = {k: n for n, k in enumerate(KINDS)}
    groups.sort(key=lambda g: (order[g["kind"]], _code_order(g["items"][0]["item_code"])))
    return groups, len(items)
