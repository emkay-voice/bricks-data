import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build  # noqa: E402

CSV = {
    "colors": "id,name,rgb,is_trans,num_parts,num_sets,y1,y2\n-1,[Unknown],0033B2,False,1,1,2000,2000\n"
              "4,Red,C91A09,False,1,1,1950,2026\n15,White,FFFFFF,False,1,1,1950,2026\n",
    "themes": "id,name,parent_id\n1,Technic,\n2,Creator,\n",
    "part_categories": "id,name\n11,Bricks\n58,Stickers\n",
    "parts": "part_num,name,part_cat_id,part_material\n3001,Brick 2 x 4,11,Plastic\n"
             "3001pr0001,Brick 2 x 4 with print,11,Plastic\n99999,Sticker Sheet,58,Plastic\n",
    "sets": "set_num,name,year,theme_id,num_parts,img_url\n1-1,Small house,2020,2,5,https://img/1.jpg\n"
            "2-1,Big house,2021,2,9,\n",
    "minifigs": "fig_num,name,num_parts,img_url\nfig-1,Builder,4,\n",
    "inventories": "id,version,set_num\n10,1,1-1\n11,2,1-1\n12,1,2-1\n13,1,fig-1\n",
    "inventory_parts": "inventory_id,part_num,color_id,quantity,is_spare,img_url\n"
                       "10,3001,15,9,False,\n"          # old version of 1-1: ignored
                       "11,3001,4,2,False,https://img/3001-4.jpg\n11,3001,4,1,True,\n"
                       "12,3001,4,4,False,\n12,3001,15,1,False,\n12,3001pr0001,4,1,False,\n"
                       "13,3001,4,1,False,\n",       # a minifig's part: not a set
    "inventory_minifigs": "inventory_id,fig_num,quantity\n12,fig-1,1\n",
    "inventory_sets": "inventory_id,set_num,quantity\n12,1-1,1\n",
    "elements": "element_id,part_num,color_id,design_id\n300121,3001,4,\n300101,3001,15,\n4211111,3001,1,\n",
}


def make(tmp_path):
    src, out = tmp_path / "csv", tmp_path / "out"
    src.mkdir()
    for name, text in CSV.items():
        with gzip.open(src / f"{name}.csv.gz", "wt", encoding="utf-8") as f:
            f.write(text)
    build.build(src, out)
    return src, out


def load(out, path):
    return json.loads((out / path).read_text(encoding="utf-8"))


def test_part_has_colours_elements_and_sets(tmp_path):
    _, out = make(tmp_path)
    part = load(out, "parts/3001.json")
    assert part["name"] == "Brick 2 x 4" and part["cat"] == 11
    colors = {c["id"]: c for c in part["colors"]}
    # red: in two sets (newest inventory of 1-1 only, spares and minifigs not counted)
    assert colors[4]["sets"] == [["1-1", 2], ["2-1", 4]]
    assert colors[4]["el"] == ["300121"] and colors[4]["img"] == "https://img/3001-4.jpg"
    # white: only in 2-1 now; blue: sold as an element but in no set
    assert colors[15]["sets"] == [["2-1", 1]]
    assert colors[1]["sets"] == [] and colors[1]["el"] == ["4211111"]


def test_set_has_parts_minifigs_and_subsets(tmp_path):
    _, out = make(tmp_path)
    s = load(out, "sets/2-1.json")
    assert s["name"] == "Big house" and s["img"] is None
    assert ["3001", 4, 4] in s["parts"] and s["minifigs"] == [["fig-1", 1]] and s["sets"] == [["1-1", 1]]
    assert ["3001", 4, 1, 1] in load(out, "sets/1-1.json")["parts"]      # spare marked
    assert load(out, "minifigs/fig-1.json")["parts"] == [["3001", 4, 1]]


def test_elements_in_buckets(tmp_path):
    _, out = make(tmp_path)
    assert load(out, "elements/3001.json") == {"300121": ["3001", 4], "300101": ["3001", 15]}
    assert load(out, "elements/4211.json") == {"4211111": ["3001", 1]}


def test_index_leaves_out_prints_and_stickers(tmp_path):
    _, out = make(tmp_path)
    index = load(out, "index.json")
    assert [row[0] for row in index] == ["3001"]
    assert index[0][3] == "2 x 4" and index[0][4] == 3 and index[0][5] == [4, 15]
    assert load(out, "set-index.json")[0] == ["1-1", "Small house", 2020, 2, 5]
    assert [c["id"] for c in load(out, "colors.json")] == [4, 15]


def test_source_hash_ignores_gzip_timestamps(tmp_path):
    src, out = make(tmp_path)
    first = load(out, "version.json")["source"]
    for name, text in CSV.items():                       # same content, packed again
        with gzip.open(src / f"{name}.csv.gz", "wt", encoding="utf-8", compresslevel=1) as f:
            f.write(text)
    assert build.source_hash(src) == first
