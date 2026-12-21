"""Build bricks-data's small files from Rebrickable's CSV downloads.

    python tools/build.py <folder with the .csv.gz files> <out folder>

Every file is something a skill fetches only when it is asked about it:
one part, one set, one bucket of element numbers. The two indexes are the
only files fetched up front, and they are kept small on purpose.
"""
import csv
import gzip
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

# Kinds of parts that are no use when looking for a brick by voice:
# stickers, minifig bits, Duplo, Modulex, non-system parts and the like.
SKIP_CATEGORIES = {4, 13, 41, 42, 43, 48, 50, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 70, 71, 72, 77, 78}
PRINTED = re.compile(r"(pr|pat|pb)\d", re.I)
SIZE = re.compile(r"\d+(?:/\d+)? x \d+(?:/\d+)?(?: x \d+(?:/\d+)?)?")


FILES = ["colors", "themes", "part_categories", "parts", "sets", "minifigs", "inventories",
         "inventory_parts", "inventory_minifigs", "inventory_sets", "elements"]


def source_hash(folder):
    """A hash of what Rebrickable sent, unpacked – the .gz files differ every day even when nothing changed."""
    h = hashlib.sha256()
    for name in FILES:
        with gzip.open(Path(folder) / f"{name}.csv.gz", "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
    return h.hexdigest()


def rows(folder, name):
    with gzip.open(Path(folder) / f"{name}.csv.gz", "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build(src, out):
    out = Path(out)
    colors = {int(r["id"]): r for r in rows(src, "colors")}
    write(out / "colors.json", [
        {"id": i, "name": r["name"], "rgb": r["rgb"], "trans": r["is_trans"] == "True"}
        for i, r in sorted(colors.items()) if i >= 0])
    write(out / "categories.json", {r["id"]: r["name"] for r in rows(src, "part_categories")})
    write(out / "themes.json", {r["id"]: {"name": r["name"], "parent": r["parent_id"] or None}
                                for r in rows(src, "themes")})

    parts = {r["part_num"]: r for r in rows(src, "parts")}
    sets = {r["set_num"]: r for r in rows(src, "sets")}
    minifigs = {r["fig_num"]: r for r in rows(src, "minifigs")}

    # Only the newest version of each set's inventory.
    newest = {}
    for r in rows(src, "inventories"):
        if r["set_num"] not in newest or int(r["version"]) > newest[r["set_num"]][1]:
            newest[r["set_num"]] = (r["id"], int(r["version"]))
    inv_set = {inv: s for s, (inv, _) in newest.items()}

    set_parts = defaultdict(list)          # set or minifig -> [[part, color, qty(, 1 if spare)]]
    part_sets = defaultdict(dict)          # part -> {color: {set: qty}}
    part_img = {}                          # (part, color) -> picture
    for r in rows(src, "inventory_parts"):
        s = inv_set.get(r["inventory_id"])
        if not s:
            continue
        p, c, q, spare = r["part_num"], int(r["color_id"]), int(r["quantity"]), r["is_spare"] == "True"
        set_parts[s].append([p, c, q, 1] if spare else [p, c, q])
        if r["img_url"]:
            part_img.setdefault((p, c), r["img_url"])
        if not spare and s in sets:     # minifigs have inventories too; count real sets only
            by_set = part_sets[p].setdefault(c, {})
            by_set[s] = by_set.get(s, 0) + q

    set_figs = defaultdict(list)
    for r in rows(src, "inventory_minifigs"):
        s = inv_set.get(r["inventory_id"])
        if s:
            set_figs[s].append([r["fig_num"], int(r["quantity"])])
    set_subsets = defaultdict(list)
    for r in rows(src, "inventory_sets"):
        s = inv_set.get(r["inventory_id"])
        if s:
            set_subsets[s].append([r["set_num"], int(r["quantity"])])

    # Element numbers – what LEGO's store and the parts lists in the
    # instructions use – in buckets by their first four digits.
    buckets = defaultdict(dict)
    part_elements = defaultdict(list)       # (part, color) -> [element]
    element_colors = defaultdict(set)       # part -> colours sold, also those in no set
    for r in rows(src, "elements"):
        e, p, c = r["element_id"], r["part_num"], int(r["color_id"])
        part_elements[(p, c)].append(e)
        element_colors[p].add(c)
        buckets[e[:4]][e] = [p, c]
    for bucket, items in buckets.items():
        write(out / "elements" / f"{bucket}.json", items)

    for num, r in parts.items():
        in_sets = part_sets.get(num, {})
        write(out / "parts" / f"{num}.json", {
            "num": num, "name": r["name"], "cat": int(r["part_cat_id"]),
            "colors": [{"id": c, "img": part_img.get((num, c)), "el": part_elements.get((num, c), []),
                        "sets": sorted(in_sets.get(c, {}).items())}
                       for c in sorted(set(in_sets) | element_colors.get(num, set()))],
        })

    for num, r in sets.items():
        write(out / "sets" / f"{num}.json", {
            "num": num, "name": r["name"], "year": int(r["year"]), "theme": int(r["theme_id"]),
            "parts_count": int(r["num_parts"]), "img": r["img_url"] or None,
            "parts": set_parts.get(num, []), "minifigs": set_figs.get(num, []),
            "sets": set_subsets.get(num, []),
        })
    for num, r in minifigs.items():
        write(out / "minifigs" / f"{num}.json", {
            "num": num, "name": r["name"], "parts_count": int(r["num_parts"]), "img": r["img_url"] or None,
            "parts": set_parts.get(num, []),
        })

    # The part index: the parts people look for by voice – number, name, kind,
    # size, how many sets they're in (so the common one comes first) and colours.
    index = []
    for num, r in parts.items():
        cat = int(r["part_cat_id"])
        if cat in SKIP_CATEGORIES or PRINTED.search(num) or num not in part_sets:
            continue
        size = SIZE.search(r["name"])
        uses = sum(len(v) for v in part_sets[num].values())
        index.append([num, r["name"], cat, size.group(0) if size else "", uses, sorted(part_sets[num])])
    index.sort(key=lambda x: (-x[4], x[0]))
    write(out / "index.json", index)

    # The set index: number, name, year, theme and number of parts – for "the Apollo
    # lander", and for weighing which sets you can (almost) build.
    write(out / "set-index.json", sorted(
        [n, r["name"], int(r["year"]), int(r["theme_id"]), int(r["num_parts"])] for n, r in sets.items()))

    write(out / "version.json", {
        "built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": source_hash(src),
        "parts": len(parts), "sets": len(sets), "minifigs": len(minifigs), "indexed_parts": len(index),
    })


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
