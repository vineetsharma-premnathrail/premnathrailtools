"""Item Master › Find duplicates (owner, 2026-11-23): same name + same technical
specification is a duplicate; same name with another size is not."""
from app.modules.store.models.item import StoreItem
from app.modules.store.services.item_duplicates import find_duplicate_groups, spec_key


def _item(db, code, name, spec=None):
    it = StoreItem(item_code=code, item_name=name, specification=spec, uom="NOS", status="active")
    db.add(it)
    db.flush()
    return it


def test_spec_key_ignores_spacing_and_separator_but_keeps_order():
    assert spec_key("M6*20") == spec_key("m6 X 20") == spec_key("M6x20") == spec_key("M6 × 20")
    assert spec_key("M6*20") != spec_key("M20*6")
    assert spec_key("M6*20") != spec_key("M6*25")


def test_groups_same_name_spec_and_similar_names(db):
    a = _item(db, "9001", "HEX BOLT", "M6*20")
    b = _item(db, "9002", "Hex  Bolt", "M6 x 20")
    _item(db, "9003", "HEX BOLT", "M6*25")          # other size: not a duplicate
    c = _item(db, "9004", "HEX BOLTS", "M6X20")      # typo in the name, same spec
    d = _item(db, "9005", "Gear Oil", None)
    e = _item(db, "9006", "gear oil", None)
    _item(db, "9007", "Gear Oils", None)             # no spec: similar name alone is not enough
    _item(db, "9008", "MALE ELBOW", "M6*20")         # opposite word: another item
    _item(db, "9009", "FEMALE ELBOW", "M6*20")
    _item(db, "9010", "4 PIN PLUG", "M6*20")         # another number: another item
    _item(db, "9011", "5 PIN PLUG", "M6*20")
    _item(db, "9012", "SS HEX BOLT", "M6*20")        # extra word: another item
    db.commit()
    groups, checked = find_duplicate_groups(db)
    assert checked >= 7
    sets = {(g["kind"], frozenset(i["id"] for i in g["items"])) for g in groups}
    assert ("same_name_spec", frozenset({a.id, b.id})) in sets
    assert ("same_name_spec", frozenset({d.id, e.id})) in sets
    assert ("similar_name", frozenset({a.id, b.id, c.id})) in sets
    assert not any(any(i["item_code"] in ("9003", "9007", "9008", "9009", "9010", "9011", "9012") for i in g["items"])
                   for g in groups)
