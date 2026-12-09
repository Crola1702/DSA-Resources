"""ISIS1225 video 10, version 2: B+ trees. One story drives two scenes:

    EDA10BPlusV2      narrated video (normal narrate.py pipeline)
    EDA10BPlusSlides  manim-slides deck: every say() and beat() is a click, its text the speaker notes
"""
import ast
import copy
import math
import sys
from bisect import bisect_right, insort

from manim import *
from manim_slides import Slide

import eda_10_arboles_bplus as _ab
from eda_10_arboles_bplus import CH, CW, OVERROOT, S4, S8, S10, SEQ, build, draw, inner, leaf, leaves, sig
from eda_common import *

# ---------- course slide theme (colors sampled from the course decks "Presentaciones Base") ----------
# Overrides live only in this module (and in _ab's globals for this process): the other videos keep eda_common's look.
BG, CARD, INK = "#16242F", "#1F3240", "#16242F"
PINK, GREEN, PURPLE = "#EB8FD8", "#B9D4B4", "#BA94E9"
DOT_R, DOT_Y, DOT_G = "#F46659", "#FFBC3E", "#1CC549"
NODE_EDGE, KEY_RED = "#879B83", "#B3261E"
ACCENT, HL, OK, BAD, MUTED = PINK, DOT_Y, GREEN, DOT_R, "#9AA9B5"
MONO = "Liberation Mono"  # Consolas look
SANS = "Liberation Sans"  # Helvetica/Arial look
LEAF_C, INNER_C = GREEN, PURPLE
Text.set_default(font=SANS)
_ab.LEAF_C, _ab.INNER_C, _ab.BAD, _ab.MUTED = LEAF_C, INNER_C, BAD, MUTED


def node_mob(n):
    """Course-style node: rounded light cells with dark keys (green leaves, purple internal, coral when overflowing)."""
    slots = max(_ab.MAXK, len(n["keys"]))
    col = BAD if len(n["keys"]) > _ab.MAXK else (LEAF_C if n["leaf"] else INNER_C)
    cells = VGroup(*[RoundedRectangle(corner_radius=0.08, width=CW, height=CH, stroke_color=NODE_EDGE, stroke_width=2,
                                      fill_color=col, fill_opacity=1) for _ in range(slots)]).arrange(RIGHT, buff=0)
    for i in range(len(n["keys"]), slots):
        cells[i].set_fill(opacity=0.25).set_stroke(opacity=0.5)
    labels = VGroup(*[Text(str(k), font_size=22, color=INK, weight=BOLD).move_to(cells[i]) for i, k in enumerate(n["keys"])])
    return VGroup(cells, labels)


_ab.node_mob = node_mob  # draw() looks node_mob up in its own module globals


def card(w, h):
    """The course's lighter navy rounded "window" with red, yellow and green dots in its top-left corner."""
    box = RoundedRectangle(corner_radius=0.18, width=w, height=h, fill_color=CARD, fill_opacity=1, stroke_width=0)
    dots = VGroup(*[Dot(radius=0.06, color=c) for c in (DOT_R, DOT_Y, DOT_G)]).arrange(RIGHT, buff=0.1)
    dots.move_to(box.get_corner(UL) + P(0.22 + dots.width / 2, -0.22))
    return VGroup(box, dots)


def footnote():
    return Text("Cálculo y explicación simplificados", font_size=16, color=MUTED, slant=ITALIC).move_to(P(0, -3.68))

ORDER = 4

# ---------- course-style implementation (black -l 60): executed as shown on screen and traced line by line ----------
SRC = '''def new_map(order):
    return {"root": None, "order": order}


def new_node(is_leaf):
    return {
        "leaf": is_leaf,
        "next": None,
        "keys": al.new_list(),
        "values": al.new_list(),
        "children": al.new_list(),
    }


def default_compare(key, element):
    if key == element:
        return 0
    elif key > element:
        return 1
    return -1


def child_pos(node, key):
    keys = node["keys"]
    pos = 0
    while (
        pos < al.size(keys)
        and default_compare(key, al.get_element(keys, pos))
        >= 0
    ):
        pos += 1
    return pos


def get(my_bpt, key):
    return get_node(my_bpt["root"], key)


def get_node(node, key):
    if node is None:
        return None
    pos = child_pos(node, key)
    if not node["leaf"]:
        child = al.get_element(node["children"], pos)
        return get_node(child, key)
    if pos > 0:
        found = al.get_element(node["keys"], pos - 1)
        if default_compare(key, found) == 0:
            return al.get_element(node["values"], pos - 1)
    return None


def keys(my_bpt, key_initial, key_final):
    return keys_range(
        my_bpt["root"],
        key_initial,
        key_final,
        al.new_list(),
    )


def keys_range(node, key_initial, key_final, list_key):
    if node is None:
        return list_key
    if not node["leaf"]:
        pos = child_pos(node, key_initial)
        child = al.get_element(node["children"], pos)
        return keys_range(
            child, key_initial, key_final, list_key
        )
    while node is not None:
        for pos in range(al.size(node["keys"])):
            key = al.get_element(node["keys"], pos)
            if default_compare(key, key_final) > 0:
                return list_key
            if default_compare(key, key_initial) >= 0:
                al.add_last(list_key, key)
        node = node["next"]
    return list_key


def put(my_bpt, key, value):
    if my_bpt["root"] is None:
        my_bpt["root"] = new_node(True)
    split = insert_node(
        my_bpt["root"], key, value, my_bpt["order"]
    )
    if split is not None:
        root = new_node(False)
        al.add_last(root["keys"], split["key"])
        al.add_last(root["children"], my_bpt["root"])
        al.add_last(root["children"], split["right"])
        my_bpt["root"] = root
    return my_bpt


def insert_node(node, key, value, order):
    pos = child_pos(node, key)
    if node["leaf"]:
        al.insert_element(node["keys"], key, pos)
        al.insert_element(node["values"], value, pos)
    else:
        child = al.get_element(node["children"], pos)
        split = insert_node(child, key, value, order)
        if split is None:
            return None
        al.insert_element(node["keys"], split["key"], pos)
        al.insert_element(
            node["children"], split["right"], pos + 1
        )
    if al.size(node["keys"]) < order:
        return None
    if node["leaf"]:
        return split_leaf(node)
    return split_inner(node)


def split_leaf(node):
    keys, vals = node["keys"], node["values"]
    n = al.size(keys)
    mid = n // 2
    right = new_node(True)
    right["keys"] = al.sub_list(keys, mid, n - mid)
    right["values"] = al.sub_list(vals, mid, n - mid)
    node["keys"] = al.sub_list(keys, 0, mid)
    node["values"] = al.sub_list(vals, 0, mid)
    right["next"] = node["next"]
    node["next"] = right
    up = al.get_element(right["keys"], 0)
    return {"key": up, "right": right}


def split_inner(node):
    keys, kids = node["keys"], node["children"]
    n = al.size(keys)
    mid = n // 2
    up = al.get_element(keys, mid)
    right = new_node(False)
    right["keys"] = al.sub_list(keys, mid + 1, n - mid - 1)
    right["children"] = al.sub_list(kids, mid + 1, n - mid)
    node["keys"] = al.sub_list(keys, 0, mid)
    node["children"] = al.sub_list(kids, 0, mid + 1)
    return {"key": up, "right": right}
'''


class _ArrayList:
    """Just enough of the course array_list API (0-based positions, {'elements', 'size'} dicts)."""

    @staticmethod
    def new_list():
        return {"elements": [], "size": 0}

    @staticmethod
    def size(lst):
        return lst["size"]

    @staticmethod
    def get_element(lst, pos):
        return lst["elements"][pos]

    @staticmethod
    def add_last(lst, x):
        lst["elements"].append(x)
        lst["size"] += 1
        return lst

    @staticmethod
    def insert_element(lst, x, pos):
        lst["elements"].insert(pos, x)
        lst["size"] += 1
        return lst

    @staticmethod
    def sub_list(lst, pos, n):
        return {"elements": lst["elements"][pos:pos + n], "size": n}


NS = {"al": _ArrayList}
exec(compile(SRC, "<bpt>", "exec"), NS)
_TREE = ast.parse(SRC)
BLOCKS = {n.name: (n.lineno, n.end_lineno) for n in _TREE.body if isinstance(n, ast.FunctionDef)}
SRC_LINES = SRC.split("\n")
try:  # the code on screen is black-formatted; checked when black is installed
    import black

    assert black.format_str(SRC, mode=black.Mode(line_length=60)) == SRC
except ImportError:
    pass

# line -> (first, last) line of the statement it belongs to, so multi-line statements highlight as one unit
SPAN = {}
for _n in ast.walk(_TREE):
    if isinstance(_n, ast.stmt) and not isinstance(_n, ast.FunctionDef):
        body = getattr(_n, "body", None)
        end = body[0].lineno - 1 if body and isinstance(body, list) else _n.end_lineno
        for _l in range(_n.lineno, end + 1):
            if _l not in SPAN or SPAN[_l][1] - SPAN[_l][0] > end - _n.lineno:
                SPAN[_l] = (_n.lineno, end)


def block(*names):
    return "\n\n\n".join("\n".join(SRC_LINES[BLOCKS[n][0] - 1:BLOCKS[n][1]]) for n in names)


def stub(name):
    return SRC_LINES[BLOCKS[name][0] - 1] + "\n    pass"


def conv(n, idmap):
    """Course dict node -> drawing format of eda_10_arboles_bplus; idmap maps id(course node) -> drawn node."""
    ks = list(n["keys"]["elements"])
    c = leaf(*ks) if n["leaf"] else inner(ks, [conv(ch, idmap) for ch in n["children"]["elements"]])
    idmap[id(n)] = c
    return c


def course_build(keys):
    t = NS["new_map"](ORDER)
    for k in keys:
        NS["put"](t, k, f"reg{k}")
    return t


def run_traced(my_bpt, fn):
    """Runs fn() under a line tracer on the course code; each event keeps the line, locals and a tree snapshot."""
    events = []

    def tracer(frame, ev, arg):
        if frame.f_code.co_filename != "<bpt>":
            return None
        if ev == "line":
            stack, f = [], frame
            while f is not None and f.f_code.co_filename == "<bpt>":
                stack.append(f.f_code.co_name)
                f = f.f_back
            loc = frame.f_locals
            idmap = {}
            tree = conv(my_bpt["root"], idmap) if my_bpt["root"] else leaf()
            floating = []
            cands = [("right", loc.get("right")), ("nueva raíz", loc.get("root") if frame.f_code.co_name == "put" else None),
                     ("right", loc["split"].get("right") if isinstance(loc.get("split"), dict) else None)]
            for name, cand in cands:
                if isinstance(cand, dict) and "leaf" in cand and id(cand) not in idmap and all(c is not cand for _, c in floating):
                    floating.append((name, cand))
            node = loc.get("node") if isinstance(loc.get("node"), dict) else None
            pos = loc.get("pos") if isinstance(loc.get("pos"), int) else None
            child = None
            if node is not None and not node["leaf"] and pos is not None and pos < node["children"]["size"]:
                child = id(node["children"]["elements"][pos])
            vars_ = [f"{v} = {loc[v]}" for v in ("key", "pos") if isinstance(loc.get(v), int)]
            if isinstance(loc.get("list_key"), dict):
                vars_.append("list_key = [" + ", ".join(map(str, loc["list_key"]["elements"])) + "]")
            ints = {v: x for v, x in loc.items() if type(x) is int}
            if isinstance(loc.get("split"), dict):
                ints["split_key"] = loc["split"]["key"]
            if isinstance(loc.get("list_key"), dict):
                ints["list_key"] = list(loc["list_key"]["elements"])
            events.append({"ints": ints, "func": frame.f_code.co_name, "line": frame.f_lineno, "stack": stack[::-1], "tree": tree,
                           "idmap": idmap, "node": id(node) if node else None, "pos": pos, "child": child,
                           "floating": [(nm, conv(c, {})) for nm, c in floating], "vars": "   ".join(vars_)})
        return tracer

    sys.settrace(tracer)
    try:
        result = fn()
    finally:
        sys.settrace(None)
    return events, result


def leaf_insert(t, k):
    """Tree with k placed in its leaf but no split yet (the overflow the story shows before a split)."""
    t = copy.deepcopy(t)
    n = t
    while not n["leaf"]:
        n = n["kids"][bisect_right(n["keys"], k)]
    insort(n["keys"], k)
    return t


def max_keys(n):
    return max([len(n["keys"])] + ([] if n["leaf"] else [max_keys(c) for c in n["kids"]]))


# ---------- self-checks ----------
for _n in range(1, len(SEQ) + 1):
    _t = course_build(SEQ[:_n])
    assert sig(conv(_t["root"], {})) == sig(build(SEQ[:_n])), _n
    _chain, _x = [], _t["root"]
    while not _x["leaf"]:
        _x = _x["children"]["elements"][0]
    while _x is not None:
        _chain += _x["keys"]["elements"]
        _x = _x["next"]
    assert _chain == sorted(SEQ[:_n])
assert NS["get"](NS["new_map"](ORDER), 5) is None and NS["keys"](NS["new_map"](ORDER), 1, 9)["elements"] == []
assert sig(leaf_insert(build(SEQ[:8]), 90)) == sig(build(SEQ[:9])) and max_keys(OVERROOT) == ORDER
SPLITS = [k for i, k in enumerate(SEQ) if max_keys(leaf_insert(build(SEQ[:i]), k)) == ORDER]
assert SPLITS == [40, 60, 80, 95]

T8 = course_build(SEQ[:8])
EV_CHILD, RES_CHILD = run_traced(T8, lambda: NS["child_pos"](T8["root"], 65))
assert RES_CHILD == 2
EV_GET, RES_GET = run_traced(T8, lambda: NS["get"](T8, 60))
assert RES_GET == "reg60" and NS["get"](T8, 65) is None
EV_KEYS, RES_KEYS = run_traced(T8, lambda: NS["keys"](T8, 35, 65))
assert RES_KEYS["elements"] == [40, 50, 60]
T3 = course_build(SEQ[:3])
EV_PUT40, _ = run_traced(T3, lambda: NS["put"](T3, 40, "reg40"))
assert sig(conv(T3["root"], {})) == sig(S4)
T9 = course_build(SEQ[:9])
EV_PUT95, _ = run_traced(T9, lambda: NS["put"](T9, 95, "reg95"))
assert sig(conv(T9["root"], {})) == sig(S10)
assert any(e["func"] == "split_inner" for e in EV_PUT95) and not any(e["func"] == "split_inner" for e in EV_PUT40)


def step_note(e, r, prev_raw, shown):
    """Speaker note for one executed line, or None when the line is trivial and merges into the next step."""
    v, f = e["ints"], e["func"]
    key, pos = v.get("key"), v.get("pos")
    drawn = e["idmap"].get(e["node"]) if e["node"] else None
    nk = drawn["keys"] if drawn else []
    if f == "child_pos":
        if r.startswith("and default_compare") and prev_raw != ">= 0":
            k = nk[pos]
            return f"child_pos compara {key} con la llave {k} (posición {pos}): " + (
                "es mayor o igual, sigue a la derecha." if key >= k else "es menor, se detiene.")
        if r == "pos += 1" and "child_pos" in shown:
            return f"pos avanza a {pos + 1}."
        if r == "return pos":
            if drawn["leaf"]:
                return f"child_pos devuelve {pos}: en la hoja, {pos} es la posición justo después de las llaves menores o iguales a {key}."
            return f"child_pos devuelve {pos}: el camino sigue por el hijo {pos}."
        return None
    ki, kf, up, sk = v.get("key_initial"), v.get("key_final"), v.get("up"), v.get("split_key")
    right = next((n for nm, n in e["floating"] if nm == "right"), None)
    rules = [
        (r.startswith("return get_node(my_bpt"), "get llama a get_node con la raíz."),
        (f == "keys" and r.startswith("return keys_range("), "keys llama a keys_range con la raíz y una lista vacía."),
        (f == "put" and r.startswith("split = insert_node("), f"put llama a insert_node con la raíz, la llave {key} y el orden."),
        (r.startswith("child = al.get_element"), f"Toma el hijo en la posición {pos}, resaltado en el árbol."),
        (r.startswith(("return get_node(child", "split = insert_node(child")) or (f == "keys_range" and r.startswith("return keys_range(")),
         "Llamada recursiva: baja a ese hijo."),
        (r.startswith("if default_compare(key, found)"),
         lambda: f"En la hoja, la llave antes de pos es {nk[pos - 1]}: se compara con {key} y son iguales."),
        (r.startswith('return al.get_element(node["values"]'), f"Encontrada: devuelve el valor guardado junto al {key}."),
        (r.startswith("if default_compare(key, key_initial)"),
         lambda: f"Lee el {key}: " + (f"está entre {ki} y {kf}, entra al resultado." if key >= ki else f"es menor que {ki}, se salta.")),
        (r.startswith("al.add_last(list_key"), f"Agrega el {key} a list_key."),
        (r.startswith('node = node["next"]'), "Se acabó la hoja: sigue el enlace next a la hoja siguiente."),
        (r == "return list_key", lambda: f"El {key} pasa de {kf}: se detiene y devuelve list_key = {v['list_key']}."),
        (r.startswith('al.insert_element(node["keys"], key, pos)'), f"Inserta el {key} en la hoja, en la posición {pos}."),
        (f == "insert_node" and r == "al.insert_element(",
         lambda: f"El padre recibe la llave {sk} en la posición {pos} y el puntero a la mitad derecha en la posición {pos + 1}."),
        (r.startswith('if al.size(node["keys"]) < order'),
         lambda: f"¿El nodo tiene menos de {v['order']} llaves? Tiene {len(nk)}: "
         + ("cabe, no hay que dividir." if len(nk) < v["order"] else "se desborda, hay que dividirlo.")),
        (r == "return split_leaf(node)", "La hoja está llena: llama a split_leaf." + (
            "" if "split_leaf" in shown else " Sin ver su código, mira el árbol: la hoja se parte en dos y la primera llave de la derecha queda como copia para el padre.")),
        (r == "return split_inner(node)", "El nodo interno está lleno: llama a split_inner." + (
            "" if "split_inner" in shown else " Sin ver su código, mira el árbol: el nodo se parte en dos y la llave del medio sale para subir.")),
        (r.startswith("right = new_node("), "Crea el nodo derecho, todavía vacío."),
        (r.startswith('right["keys"] = al.sub_list'),
         lambda: f"La mitad derecha toma las llaves desde la posición {v['mid'] + (f == 'split_inner')}."),
        (r.startswith('node["keys"] = al.sub_list'), "El nodo original se queda con la mitad izquierda."),
        (r.startswith('node["next"] = right'), "Reenlaza las hojas: la izquierda apunta a la derecha, y la derecha a la que seguía."),
        (f == "split_leaf" and r.startswith("up = "),
         lambda: f"up = {right['keys'][0]}: la primera llave de la derecha se copia hacia arriba (también sigue en la hoja)."),
        (f == "split_inner" and r.startswith("up = "),
         lambda: f"up = {nk[v['mid']]}: la llave del medio sube y no queda en ninguna mitad."),
        (r.startswith('return {"key": up'), f"Devuelve al padre la llave {up} y la mitad derecha."),
        (r.startswith("root = new_node("), "La división llegó a la raíz: put crea una raíz nueva."),
        (r.startswith('al.add_last(root["children"], split["right"])'), f"La raíz nueva recibe la llave {sk} y apunta a las dos mitades."),
        (r.startswith('my_bpt["root"] = root'), "La raíz nueva pasa a ser la raíz del árbol: crece un nivel."),
        (r == "return my_bpt", "put termina: el árbol queda balanceado."),
    ]
    for hit, text in rules:
        if hit:
            return text() if callable(text) else text
    return None


def trace_steps(events, shown):
    """{event index: note} for the first event of each manual step. A step is a run of trivial lines that ends
    in a line that changes state (compare, choose child, insert, split, return); trailing trivial lines join the last."""
    steps, start, prev = {}, None, None
    for i, e in enumerate(events):
        if not (e["func"] in shown or e["func"] == "child_pos"):
            continue
        r = SRC_LINES[e["line"] - 1].strip()
        same = prev is not None and prev[0] == e["func"] and SPAN.get(prev[1]) == SPAN.get(e["line"]) and e["func"] != "child_pos"
        start = i if start is None else start
        note = None if same else step_note(e, r, prev[2] if prev else None, shown)
        if note:
            steps[start], start = note, None
        prev = (e["func"], e["line"], r)
    return steps


def _from(events, func):
    return events[next(i for i, e in enumerate(events) if e["func"] == func):]


TRACES = {"child": (EV_CHILD, {"child_pos"}), "get": (EV_GET, {"get_node"}), "keys": (EV_KEYS, {"keys_range"}),
          "put95_top": (EV_PUT95, {"put", "insert_node"}),
          "split_leaf": (_from(EV_PUT40, "split_leaf"), {"split_leaf"}), "split_inner": (_from(EV_PUT95, "split_inner"), {"split_inner"})}
STEPS = {k: trace_steps(*v) for k, v in TRACES.items()}
assert all(4 <= len(s) <= 40 and all("\u2014" not in n for n in s.values()) for s in STEPS.values()), {k: len(s) for k, s in STEPS.items()}
assert "child_pos devuelve 2: el camino sigue por el hijo 2." in STEPS["child"].values()
assert any("list_key = [40, 50, 60]" in n for n in STEPS["keys"].values())
assert sig(TRACES["split_leaf"][0][0]["tree"]) == sig(leaf(10, 20, 30, 40)) and sig(TRACES["split_inner"][0][0]["tree"]) == sig(OVERROOT)
assert "up = 30: la primera llave de la derecha se copia hacia arriba (también sigue en la hoja)." in STEPS["split_leaf"].values()
assert "up = 70: la llave del medio sube y no queda en ninguna mitad." in STEPS["split_inner"].values()
assert sig(EV_PUT95[-1]["tree"]) == sig(S10)

# numbers in the narration (all approximate on screen)
N = 40_000_000  # cédulas
BLOCKS_100 = N // 100
assert BLOCKS_100 == 400_000 and math.ceil(math.log2(BLOCKS_100)) == 19  # binary search over 400 000 blocks of 100
BIN_READS = round(math.log2(N))
assert 25.2 < math.log2(N) < 25.3 and BIN_READS == 25  # ideal balanced binary tree ≈ 25 levels
FAN = 200  # keys per node
BP_LEVELS = next(h for h in range(1, 10) if FAN ** h >= N)
assert FAN ** 3 == 8_000_000 < N <= FAN ** 4 == 1_600_000_000 and BP_LEVELS == 4
assert FAN ** 2 == 40_000
REC_KB = 25  # cédula with photo and personal data
assert N * REC_KB == 1_000_000_000  # KB: ≈ 1 TB, too big for RAM
READ_MS = 10  # one disk read
assert BIN_READS * READ_MS == 250 and BP_LEVELS * READ_MS == 40  # ms per search

TREE_SCALE, TREE_X, TREE_TOP = 0.62, 3.75, 1.45
CODE_FS, CODE_W, CODE_H, CODE_TOP, CODE_LEFT = 18, 6.3, 5.9, 2.8, -6.45


def parts(t, leaf_y):
    """draw() plus its edges keyed (id(parent), id(child)) and leaf links keyed (id(left), id(right)).
    The keys follow draw()'s own order: edges are added parent by parent in preorder, links left to right."""
    g, mobs = draw(t, leaf_y=leaf_y)
    pairs = []

    def walk(n):
        for c in ([] if n["leaf"] else n["kids"]):
            pairs.append((id(n), id(c)))
            walk(c)

    walk(t)
    ls = leaves(t)
    assert len(pairs) == len(g[0]) and len(ls) - 1 == len(g[1])
    return g, mobs, dict(zip(pairs, g[0])), dict(zip([(id(a), id(b)) for a, b in zip(ls, ls[1:])], g[1]))


def parent_of(t, n):
    return None if t["leaf"] else next((t for c in t["kids"] if c is n), None) or next(
        (p for c in t["kids"] if (p := parent_of(c, n)) is not None), None)


def node_box(keys, slots, color, cw=0.62, ch=0.55, fs=22):
    cells = VGroup(*[Rectangle(width=cw, height=ch, color=color, stroke_width=3) for _ in range(slots)]).arrange(RIGHT, buff=0)
    for i in range(len(keys), slots):
        cells[i].set_stroke(opacity=0.35)
    return VGroup(cells, VGroup(*[Text(str(k), font_size=fs).move_to(cells[i]) for i, k in enumerate(keys)]))


def bump(m, v):
    """Counter change; ChangeDecimalToValue breaks when the number of digits grows."""
    return Transform(m, Text(f"{v:,}".replace(",", " "), font_size=30, color=m.get_color()).move_to(m, aligned_edge=LEFT))


class BPlusStory:
    def construct(self):
        self.p0_title()
        self.p1_problem()
        self.p1a_trees()
        self.p1b_solution()
        self.p2_name()
        self.p2_order()
        self.p2a_structure()
        self.p2b_search()
        self.p2c_range()
        self.p2d_insert()
        self.p3_disk()
        self.p3_levels()
        self.p3_tradeoff()
        self.p4_summary()
        self.p5_skeleton()
        self.p5_struct()
        self.p5_child()
        self.p5_get()
        self.p5_keys()
        self.p5_put()
        self.p6_close()

    def sec(self, text):
        """Course-style slide title: large bold white, top left. text may be a ready Text (e.g. with an italic word)."""
        t = text if isinstance(text, Mobject) else Text(text, font_size=40, weight=BOLD)
        if t.width > 12.6:
            t.scale_to_fit_width(12.6)
        t.move_to(P(-6.35, 3.3), aligned_edge=LEFT)
        self.play(FadeIn(t), run_time=0.5)
        return t

    def p0_title(self):
        self.say("Esta clase trata sobre los árboles B más, la estructura detrás de los índices de las bases de datos.", block=False)
        big = card(8.6, 3.0).move_to(P(-1.2, 1.0))
        t = Text("Árboles B+", font_size=72, weight=BOLD).move_to(big[0]).shift(DOWN * 0.1)
        small = card(6.6, 1.1).move_to(P(2.4, -1.4))
        sub = Text("ISIS1225 · Estructuras de Datos y Algoritmos", font_size=20, weight=BOLD).move_to(small[0]).shift(DOWN * 0.08)
        self.play(FadeIn(big), FadeIn(t), FadeIn(small), FadeIn(sub))
        self.clear()

    # ---------- 1. the problem, before any tree ----------
    def p1_problem(self):
        self.sec("El problema")
        recs = Text("40 000 000 de cédulas", font_size=32, color=ACCENT).move_to(UP * 2.2)
        self.say("Imagina el registro nacional de identificación: cuarenta millones de cédulas, cada una con su número.", block=False)
        self.play(FadeIn(recs))
        needs = VGroup(
            Text("1. Buscar una cédula", font_size=26),
            Text("2. Listar las cédulas entre A y B", font_size=26),
            Text("3. Agregar cédulas nuevas", font_size=26),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(UP * 0.6)
        self.say("Necesitamos tres cosas: buscar una cédula, listar todas las cédulas de un rango, y agregar cédulas nuevas.", block=False)
        self.play(LaggedStart(*[FadeIn(n) for n in needs], lag_ratio=0.4))
        self.clear()

        self.sec("Primeras ideas")
        blocks = VGroup(*[Rectangle(width=1.0, height=0.7, color=MUTED) for _ in range(10)]).arrange(RIGHT, buff=0.12).move_to(UP * 1.6)
        dots = Text("…", font_size=40).next_to(blocks, RIGHT, buff=0.15)
        bl = Text("400 000 bloques de 100 cédulas (aprox.)", font_size=22, color=MUTED).next_to(blocks, UP, buff=0.25)
        self.say("Cuarenta millones de cédulas son cuatrocientos mil bloques. Si los leemos uno por uno, una búsqueda puede costar cuatrocientas mil lecturas.", block=False)
        self.play(FadeIn(blocks), FadeIn(dots), FadeIn(bl))
        reads = VGroup(Text("lecturas:", font_size=26), Integer(0, font_size=30, color=BAD)).arrange(RIGHT, buff=0.3).move_to(UP * 0.4)
        self.play(FadeIn(reads), run_time=0.4)
        self.play(LaggedStart(*[b.animate.set_fill(BAD, 0.4) for b in blocks], lag_ratio=0.15), bump(reads[1], BLOCKS_100), run_time=2.5)
        sorted_l = Text("bloques ordenados + búsqueda binaria: ≈ 19 lecturas", font_size=24, color=OK).move_to(DOWN * 0.6)
        self.say("Si los bloques están ordenados, la búsqueda binaria baja a unas diecinueve lecturas. Mucho mejor.", block=False)
        self.play(FadeIn(sorted_l), *[b.animate.set_fill(OK, 0.25) for b in blocks])
        ins = Text("pero insertar en orden obliga a mover la mitad de los bloques", font_size=24, color=BAD).move_to(DOWN * 1.4)
        self.say("Pero insertar una cédula nueva en orden obliga a correr, en promedio, la mitad de los bloques. Eso no sirve.", block=False)
        self.play(FadeIn(ins), blocks[5:].animate.shift(RIGHT * 0.25), run_time=1.2)
        self.clear()

    # ---------- 1a. the trees we already know ----------
    def p1a_trees(self):
        self.sec("¿Y con los árboles que ya conocemos?")
        pts, dots, edges = {}, VGroup(), VGroup()
        for d in range(4):
            for i in range(2 ** d):
                pts[(d, i)] = P(-6.0 + (i + 0.5) * 5.4 / 2 ** d, 2.0 - d * 1.05)
                dots.add(Dot(pts[(d, i)], radius=0.12, color=ACCENT))
                if d:
                    edges.add(Line(pts[(d - 1, i // 2)], pts[(d, i)], color=MUTED, stroke_width=2))
        more = Text("⋮", font_size=36, color=MUTED).move_to(P(-3.3, -1.6))
        self.say("Los árboles binarios de búsqueda resuelven las tres operaciones, y los balanceados lo hacen en tiempo logarítmico.", block=False)
        self.play(Create(edges), FadeIn(dots), FadeIn(more))
        note = Text("cada nodo = un bloque", font_size=24, color=HL).move_to(P(3.4, 2.3))
        cnt = VGroup(Text("lecturas:", font_size=26), Integer(0, font_size=30, color=BAD)).arrange(RIGHT, buff=0.3).move_to(P(3.4, 1.6))
        self.say("Pero ahora cada nodo es un bloque: queremos leer la menor cantidad de nodos posible, porque cada lectura es muy costosa.", block=False)
        self.play(FadeIn(note), FadeIn(cnt))
        for k, p in enumerate([(0, 0), (1, 0), (2, 1), (3, 2)]):
            self.play(dots[2 ** p[0] - 1 + p[1]].animate.set_color(HL).scale(1.4), bump(cnt[1], k + 1), run_time=0.5)
        rows = VGroup(
            Text("BST sin balancear, peor caso: 40 000 000", font_size=24, color=BAD),
            Text(f"balanceado ideal: ≈ {BIN_READS}", font_size=24, color=OK),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(P(3.4, 0.4))
        self.say("Un árbol binario de búsqueda sin balancear, en el peor caso, es una lista: cuarenta millones de lecturas.", block=False)
        self.play(FadeIn(rows[0]))
        self.say("Uno balanceado ideal tiene unos veinticinco niveles, el logaritmo en base dos de cuarenta millones. Siguen siendo demasiadas lecturas.", block=False)
        self.play(FadeIn(rows[1]), bump(cnt[1], BIN_READS))
        scattered = [(3, 1), (2, 0), (3, 2), (3, 3), (1, 0), (3, 4), (2, 2)]
        rng = Text("rango: sube y baja por bloques dispersos", font_size=24, color=BAD).move_to(P(3.4, -1.0))
        self.say("Y una consulta por rango es peor: recorre el árbol subiendo y bajando, y cada nodo visitado puede estar en un bloque distinto.", block=False)
        self.play(FadeIn(rng), LaggedStart(*[Indicate(dots[2 ** p[0] - 1 + p[1]], color=BAD, scale_factor=1.8) for p in scattered], lag_ratio=0.3), run_time=2.5)
        self.clear()

    # ---------- 1b. B+ as the solution ----------
    def p1b_solution(self):
        self.sec("La idea: nodos anchos")
        wide = VGroup(*[Rectangle(width=0.32, height=0.45, color=INNER_C) for _ in range(12)]).arrange(RIGHT, buff=0).move_to(P(0, 1.6))
        kids = VGroup(*[VGroup(*[Rectangle(width=0.16, height=0.3, color=LEAF_C) for _ in range(8)]).arrange(RIGHT, buff=0)
                        for _ in range(6)]).arrange(RIGHT, buff=0.18).move_to(P(0, -0.1))
        ks = VGroup(*[Line(wide.get_bottom() + RIGHT * (i - 2.5) * 0.6, k.get_top(), color=MUTED, stroke_width=2) for i, k in enumerate(kids)])
        lab = Text("1 nodo = 1 bloque con cientos de llaves", font_size=24, color=HL).move_to(P(0, 2.5))
        self.say("¿Y si cada nodo ocupara un bloque entero, con cientos de llaves y cientos de hijos?", block=False)
        self.play(FadeIn(wide), FadeIn(lab), Create(ks), FadeIn(kids))
        res = Text("árbol bajo y ancho: unas 4 lecturas", font_size=28, color=OK).move_to(P(0, -1.4))
        self.say("El árbol quedaría bajo y ancho: con cuarenta millones de cédulas, bastan unas cuatro lecturas. Esa es la idea del árbol B más.", block=False)
        self.play(FadeIn(res))
        self.clear()

    # ---------- 2. the name ----------
    def p2_name(self):
        self.sec("¿Por qué se llama B+?")
        who = Text("1970 · Rudolf Bayer y Edward McCreight · Boeing", font_size=26).move_to(UP * 2.1)
        self.say("El árbol B lo publicaron Rudolf Bayer y Edward McCreight en 1970, cuando trabajaban en los laboratorios de investigación de Boeing.", block=False)
        self.play(FadeIn(who))
        guesses = VGroup(*[Text(g, font_size=28, color=ACCENT) for g in ("¿balanced?", "¿broad?", "¿Bayer?", "¿Boeing?")]).arrange(RIGHT, buff=0.6).move_to(UP * 0.9)
        never = Text("los autores nunca explicaron la B", font_size=24, color=MUTED).move_to(UP * 0.1)
        self.say("¿Qué significa la B? Nadie lo sabe con certeza: los autores nunca lo explicaron. Balanceado, ancho, Bayer o Boeing son solo conjeturas.", block=False)
        self.play(LaggedStart(*[FadeIn(g) for g in guesses], lag_ratio=0.3), FadeIn(never))
        plus = VGroup(Text("+", font_size=60, color=LEAF_C, weight=BOLD),
                      VGroup(Text("todos los datos en las hojas", font_size=26, color=LEAF_C),
                             Text("hojas enlazadas en orden", font_size=26, color=LEAF_C)).arrange(DOWN, aligned_edge=LEFT, buff=0.2)).arrange(RIGHT, buff=0.5).move_to(DOWN * 1.3)
        self.say("El signo más sí tiene un significado claro: marca la variante que guarda todos los datos en las hojas y las enlaza en orden.", block=False)
        self.play(FadeIn(plus))
        self.clear()

    # ---------- 2a. order, then nodes ----------
    def p2_order(self):
        self.sec("El orden de un árbol B+")
        d1 = Text("orden m = máximo de hijos por nodo", font_size=30, color=HL).move_to(UP * 2.2)
        self.say("Antes de ver los nodos, definamos el orden. El orden de un árbol B más es el número máximo de hijos que puede tener un nodo.", block=False)
        self.play(FadeIn(d1))
        d2 = Text("máximo de llaves = m − 1", font_size=30).move_to(UP * 1.4)
        self.say("Si el orden es m, cada nodo guarda como máximo m menos una llaves, porque m menos una llaves separan m rangos.", block=False)
        self.play(FadeIn(d2))
        d3 = Text("regla mínima: todo nodo, salvo la raíz, al menos medio lleno", font_size=24, color=MUTED).move_to(UP * 0.6)
        self.say("Y para no desperdiciar espacio, todo nodo que no sea la raíz debe quedar al menos medio lleno.", block=False)
        self.play(FadeIn(d3))
        ex = VGroup()
        for m, col in ((3, ACCENT), (5, PURPLE_B)):
            box = node_box([f"k{i + 1}" for i in range(m - 1)], m - 1, col, fs=18)
            ptrs = VGroup(*[Line(P(box[0].get_left()[0] + i * 0.62, box[0].get_bottom()[1]), P(box[0].get_left()[0] + i * 0.62, box[0].get_bottom()[1] - 0.5),
                                 color=MUTED, stroke_width=2) for i in range(m)])
            lab = Text(f"orden {m}: {m - 1} llaves, {m} hijos", font_size=22, color=col)
            ex.add(VGroup(lab, VGroup(box, ptrs)).arrange(DOWN, buff=0.25))
        ex.arrange(RIGHT, buff=1.6).move_to(DOWN * 1.2)
        self.say("Por ejemplo, un nodo de orden tres tiene hasta dos llaves y tres hijos.", block=False)
        self.play(FadeIn(ex[0]))
        self.say("Uno de orden cinco tiene hasta cuatro llaves y cinco hijos.", block=False)
        self.play(FadeIn(ex[1]))
        self.clear()

    def p2a_structure(self):
        self.sec("Estructura de un nodo")
        conv_t = Text("Aquí: orden 4, hasta 3 llaves y 4 hijos por nodo", font_size=24, color=HL).move_to(UP * 2.5)
        self.say("En los ejemplos usaremos orden cuatro: hasta tres llaves y cuatro hijos por nodo.", block=False)
        self.play(FadeIn(conv_t))
        n = node_mob(inner([30, 50, 70], [])).scale(1.4).move_to(UP * 0.9)
        cells = n[0]
        ptrs, labs = VGroup(), VGroup()
        for i, r in enumerate(["< 30", "30 a 49", "50 a 69", "≥ 70"]):
            x = cells.get_left()[0] + i * CW * 1.4
            end = P(-3.6 + i * 2.4, -0.9)
            ptrs.add(Arrow(P(x, cells.get_bottom()[1]), end, buff=0.05, color=MUTED, stroke_width=3))
            labs.add(Text(r, font_size=22, color=ACCENT).next_to(end, DOWN, buff=0.15))
        self.say("Tres llaves dividen los valores en cuatro rangos, y cada rango tiene su propio puntero hacia un hijo.", block=False)
        self.play(FadeIn(n))
        self.play(LaggedStart(*[AnimationGroup(GrowArrow(p), FadeIn(l)) for p, l in zip(ptrs, labs)], lag_ratio=0.4), run_time=2.5)
        self.clear()
        self.sec("Nodos internos y hojas")
        g, mobs = draw(S8, cx=-1.6, leaf_y=-0.8)
        self.say("Este es un árbol B más completo. Arriba está un nodo interno, y abajo, las hojas.", block=False)
        self.play(FadeIn(g))
        notes = VGroup(
            Text("internos: solo guían", font_size=22, color=INNER_C),
            Text("hojas: todas las llaves", font_size=22, color=LEAF_C),
            Text("y su valor (dato o ubicación)", font_size=22, color=LEAF_C),
            Text("hojas enlazadas →", font_size=22, color=LEAF_C),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(P(4.9, 0.3))
        self.say("Los nodos internos solo guían la búsqueda. Sus llaves son copias que indican hacia dónde bajar.", block=False)
        self.play(FadeIn(notes[0]), Indicate(mobs[id(S8)], color=INNER_C))
        self.say("Las hojas, en cambio, contienen todas las llaves, cada una con su valor: el dato, o dónde encontrarlo. Todo se alcanza desde el último nivel.", block=False)
        self.play(FadeIn(notes[1]), FadeIn(notes[2]), *[Indicate(mobs[id(l)], color=LEAF_C) for l in leaves(S8)])
        self.say("Además, cada hoja apunta a la siguiente, formando una lista enlazada ordenada de izquierda a derecha.", block=False)
        self.play(FadeIn(notes[3]), LaggedStart(*[Indicate(a, color=HL) for a in g[1]], lag_ratio=0.3))
        self.clear()

    # ---------- 2b-2d. operations, each with a prediction pause ----------
    def ask(self, text, key=None, pos=P(4.9, 2.2)):
        """Instruction in a neutral color, a pause to predict, then the key alone in red."""
        lab = Text(text, font_size=28, color=WHITE).move_to(pos)
        self.play(FadeIn(lab))
        self.beat(f"Pausa: que la clase prediga el resultado de «{text}».")
        k = Text(str(key if key is not None else text), font_size=40, color=BAD, weight=BOLD).next_to(lab, DOWN, buff=0.3)
        self.play(FadeIn(k, scale=1.4))
        return lab, k

    def p2b_search(self):
        self.sec("Búsqueda")
        g, mobs = draw(S8, cx=-1.6, leaf_y=-0.8)
        self.add(g)
        self.say("Busquemos la llave sesenta. ¿Por qué hijo de la raíz deberíamos bajar?", block=False)
        lab, k = self.ask("Buscar 60", 60)
        root = mobs[id(S8)]
        self.say("Empezamos en la raíz y leemos sus llaves en orden: cincuenta es menor o igual que sesenta, pero setenta ya es mayor.", block=False)
        for i in range(3):
            self.play(root[0][i].animate.set_fill(HL if i < 2 else BAD, 1), run_time=0.7)
        step = Text("50 ≤ 60 < 70 → tercer hijo", font_size=24).move_to(P(4.9, 0.7))
        self.say("Así que bajamos por el tercer puntero, hasta la hoja que contiene los valores entre cincuenta y sesenta y nueve.", block=False)
        self.play(FadeIn(step), g[0][2].animate.set_color(HL).set_stroke(width=5), run_time=1.0)
        target = leaves(S8)[2]
        self.play(mobs[id(target)][0].animate.set_fill(HL, 1), run_time=0.8)
        found = Text("encontrada: 2 nodos leídos", font_size=24, color=OK).move_to(P(4.9, 0.0))
        self.say("En la hoja encontramos el sesenta. Leímos solo dos nodos: toda búsqueda cuesta la altura del árbol.", block=False)
        self.play(mobs[id(target)][0][1].animate.set_fill(PINK, 1), FadeIn(found), run_time=1.0)
        self.clear()

    def p2c_range(self):
        self.sec("Consultas por rango")
        g, mobs = draw(S8, cx=-1.6, leaf_y=-0.8)
        self.add(g)
        ls = leaves(S8)
        self.say("Ahora pidamos todas las llaves entre treinta y cinco y sesenta y cinco. ¿Cuántas hojas habrá que leer?", block=False)
        self.ask("Llaves entre 35 y 65", "35 … 65")
        self.say("Primero bajamos, como en una búsqueda normal, hasta la hoja donde estaría el treinta y cinco.", block=False)
        self.play(mobs[id(S8)][0][0].animate.set_fill(HL, 1), run_time=0.7)
        self.play(g[0][1].animate.set_color(HL).set_stroke(width=5), mobs[id(ls[1])][0].animate.set_fill(HL, 1), run_time=0.9)
        res = Text("40", font_size=26, color=OK).move_to(P(4.9, 0.4))
        self.say("Desde ahí avanzamos hacia la derecha por la lista de hojas, sin volver a subir al árbol.", block=False)
        self.play(mobs[id(ls[1])][0][0].animate.set_fill(MUTED, 1), run_time=0.6)
        self.play(mobs[id(ls[1])][0][1].animate.set_fill(PINK, 1), FadeIn(res), run_time=0.6)
        self.play(Indicate(g[1][1], color=HL), run_time=0.9)
        res2 = Text("40, 50, 60", font_size=26, color=OK).move_to(res)
        self.play(mobs[id(ls[2])][0][0].animate.set_fill(PINK, 1), run_time=0.6)
        self.play(mobs[id(ls[2])][0][1].animate.set_fill(PINK, 1), Transform(res, res2), run_time=0.6)
        self.play(Indicate(g[1][2], color=HL), run_time=0.9)
        stop = Text("70 > 65: parar", font_size=24, color=BAD).move_to(P(4.9, -0.3))
        self.say("Al llegar al setenta, que ya es mayor que sesenta y cinco, nos detenemos. El resultado es cuarenta, cincuenta y sesenta.", block=False)
        self.play(mobs[id(ls[3])][0][0].animate.set_fill(BAD, 1), FadeIn(stop), run_time=0.8)
        self.say("El costo es la altura del árbol más las hojas que recorremos. Por eso los árboles B más son ideales para consultas por rango.", block=False)
        self.play(Circumscribe(res, color=OK))
        self.clear()

    def show_tree(self, t, red=None, leaf_y=-0.8, run_time=1.0):
        g, mobs = draw(t, leaf_y=leaf_y)
        self.reds = []
        if red is not None:  # the key just inserted stays red until the next instruction
            for n in leaves(t):
                if red in n["keys"]:
                    self.reds.append(mobs[id(n)][1][n["keys"].index(red)].set_color(KEY_RED))
        if getattr(self, "tg", None) is None:
            self.play(FadeIn(g), run_time=run_time)
        else:
            self.play(FadeTransform(self.tg, g), run_time=run_time)
        self.tg = g
        return mobs

    INSERT_LINES = {
        10: ("Empezamos con un árbol vacío. Insertamos el diez.", "La raíz es una hoja con una sola llave."),
        20: ("Insertamos el veinte.", "Cabe en la misma hoja, en orden."),
        30: ("Insertamos el treinta.", "También cabe: la hoja queda llena, con tres llaves."),
        40: ("Insertamos el cuarenta. ¿Qué pasará con una hoja que ya está llena?", None),
        50: ("Insertamos el cincuenta. ¿Por qué hijo baja?", "Baja por la derecha y cabe en la hoja treinta, cuarenta."),
        60: ("Insertamos el sesenta.", None),
        70: ("Insertamos el setenta.", "Cabe en la última hoja."),
        80: ("Insertamos el ochenta.", None),
        90: ("Insertamos el noventa.", "Cabe en la última hoja sin problema."),
        95: ("Insertamos el noventa y cinco. ¿Qué pasará esta vez?", None),
    }
    def red_key(self, mobs, t, k):
        for n in leaves(t):
            if k in n["keys"]:
                self.reds = [mobs[id(n)][1][n["keys"].index(k)].set_color(KEY_RED)]

    def settle(self, t, leaf_y, k, *scraps):
        """Swaps the staged pieces for a clean drawing of t in the same layout (identical on screen)."""
        clean, cm = draw(t, leaf_y=leaf_y)
        self.red_key(cm, t, k)
        self.remove(*scraps)
        self.add(clean)
        self.tg = clean
        return cm

    def split_leaf_steps(self, k, key_mob, over, F, leaf_y, root_split):
        """Leaf split by hand, one click each: (a) overflow, (b) two halves, (c) separator copied up,
        (e) new root when the leaf was the root, (d) parent pointer and leaf links."""
        on = next(n for n in leaves(over) if len(n["keys"]) >= ORDER)
        lk, rk = on["keys"][:2], on["keys"][2:]
        fmt = lambda ks: "[" + ", ".join(map(str, ks)) + "]"
        self.say(f"(a) El {k} cae en la hoja {fmt([x for x in on['keys'] if x != k])} y la desborda: "
                 f"queda con {len(on['keys'])} llaves y el máximo es {ORDER - 1}.", block=False)
        self.play(FadeOut(key_mob), run_time=0.3)
        mobs = self.show_tree(over, red=k, leaf_y=leaf_y)
        self.play(Circumscribe(mobs[id(on)], color=BAD), run_time=1.0)

        g, mobs, edges, links = parts(F, leaf_y)
        ls = leaves(F)
        j = next(i for i, n in enumerate(ls) if n["keys"] == rk)
        L, R, nxt = ls[j - 1], ls[j], ls[j + 1] if j + 1 < len(ls) else None
        assert L["keys"] == lk
        par, sep = parent_of(F, L), rk[0]
        hidden = ([edges[(id(par), id(L))]] if root_split else []) + [edges[(id(par), id(R))], links[(id(L), id(R))]]
        if nxt is not None:
            hidden.append(links[(id(R), id(nxt))])
        for h in hidden:
            g[0].remove(h)
            g[1].remove(h)
        pm = mobs[id(par)]
        g.remove(pm)
        old = None
        if not root_split:  # the parent as it was, before receiving the separator
            old = node_mob(inner([x for x in par["keys"] if x != sep], [])).move_to(pm, aligned_edge=LEFT)
            g.add(old)
        self.red_key(mobs, F, k)
        self.say(f"(b) La hoja se corta en dos mitades: {fmt(lk)} y {fmt(rk)}. Todavía nadie apunta a la mitad derecha.", block=False)
        self.play(FadeTransform(self.tg, g), run_time=1.0)
        self.tg = g

        si = par["keys"].index(sep)
        moving = mobs[id(R)][1][0].copy().set_z_index(10)
        anims = [moving.animate.move_to(pm[1][si]).set_color(HL)]
        if root_split:
            self.say(f"(c) La primera llave de la mitad derecha, el {sep}, se copia hacia arriba. Es una copia: el {sep} sigue en la hoja. "
                     "Pero la hoja era la raíz: no hay un padre que la reciba.", block=False)
        else:
            target = pm.copy()
            target[1][si].set_opacity(0)
            anims.append(Transform(old, target))
            self.say(f"(c) La primera llave de la mitad derecha, el {sep}, se copia hacia el padre. Es una copia: el {sep} sigue en la hoja."
                     + (f" Ahora el padre tiene {len(par['keys'])} llaves." if len(par["keys"]) >= ORDER else ""), block=False)
        self.play(*anims, run_time=1.2)
        scraps = [g, moving, *hidden]
        if root_split:
            self.say(f"(e) Aparece una raíz nueva con el {sep}. El árbol crece un nivel: los árboles B+ crecen por la raíz.", block=False)
            self.play(FadeIn(pm[0]), run_time=0.8)
            scraps.append(pm[0])
            self.say(f"(d) Se actualizan los punteros: la raíz apunta a las dos mitades, y la hoja {fmt(lk)} apunta a {fmt(rk)}.", block=False)
        else:
            self.say(f"(d) Se actualizan los punteros: el padre apunta a la mitad derecha, y la lista de hojas se reenlaza: "
                     f"{fmt(lk)} → {fmt(rk)}" + (f" → {fmt(nxt['keys'])}." if nxt is not None else "."), block=False)
        self.play(*[Create(h) for h in hidden], run_time=1.2)
        return self.settle(F, leaf_y, k, *scraps)

    def split_root_inner_steps(self, cm, leaf_y, k):
        """Internal root split of OVERROOT into S10: the middle key moves up (no copy) into a new root."""
        self.say("(a) La raíz recibió el 90 y quedó con cuatro llaves: [30, 50, 70, 90]. También se desborda.", block=False)
        self.play(Circumscribe(cm[id(OVERROOT)], color=BAD), run_time=1.0)
        g, mobs, edges, _ = parts(S10, leaf_y)
        a, b = S10["kids"]
        hidden = [edges[(id(S10), id(a))], edges[(id(S10), id(b))]]
        for h in hidden:
            g[0].remove(h)
        rm = mobs[id(S10)]
        g.remove(rm)
        self.red_key(mobs, S10, k)
        mid = cm[id(OVERROOT)][1][OVERROOT["keys"].index(70)].copy().set_z_index(10)
        gap = P((mobs[id(a)].get_right()[0] + mobs[id(b)].get_left()[0]) / 2, mobs[id(a)].get_center()[1])
        self.say("(b) Un nodo interno se corta distinto: [30, 50] a la izquierda, [90] a la derecha, y la llave del medio, el 70, "
                 "queda aparte. Cada mitad se queda con sus hijos.", block=False)
        self.play(FadeTransform(self.tg, g), mid.animate.move_to(gap).set_color(BAD), run_time=1.2)
        self.tg = g
        self.say("(c) El 70 se mueve hacia arriba y no queda en ninguna mitad: en un nodo interno la llave se mueve, no se copia.", block=False)
        self.play(mid.animate.move_to(rm[1][0]).set_color(HL), run_time=1.0)
        self.say("(e) El nodo dividido era la raíz, así que aparece una raíz nueva con el 70. "
                 "El árbol gana un nivel y todas las hojas siguen a la misma profundidad.", block=False)
        self.play(FadeIn(rm[0]), run_time=0.8)
        self.say("(d) Se actualizan los punteros: la nueva raíz apunta a las dos mitades.", block=False)
        self.play(*[Create(h) for h in hidden], run_time=1.0)
        self.settle(S10, leaf_y, k, g, mid, rm[0], *hidden)

    def p2d_insert(self):
        self.sec("Inserción y división")
        self.tg = None
        done = []
        lab = None
        for k in SEQ:
            before = build(done)
            intro, after_line = self.INSERT_LINES[k]
            self.say(intro, block=False)
            new_lab = Text(f"Insertar {k}", font_size=28, color=WHITE).move_to(P(-4.6, 2.5))
            calm = [m.animate.set_color(INK) for m in getattr(self, "reds", [])]  # last step's red key goes neutral
            self.play(FadeOut(lab) if lab else Wait(0.01), FadeIn(new_lab), *calm, run_time=0.5)
            lab = new_lab
            self.beat(f"Pausa: ¿dónde cae el {k}? ¿Se desborda algún nodo?")
            key = Text(str(k), font_size=40, color=BAD, weight=BOLD).next_to(lab, RIGHT, buff=0.4)
            self.play(FadeIn(key, scale=1.4), run_time=0.6)
            over = leaf_insert(before, k) if done else leaf(k)
            final = build(done + [k])
            if k in SPLITS:
                ly = -1.2 if k == 95 else -0.8  # three levels after 95: the old root's row becomes the middle row
                cm = self.split_leaf_steps(k, key, over, OVERROOT if k == 95 else final, ly, root_split=before["leaf"])
                if k == 95:
                    self.split_root_inner_steps(cm, ly, k)
            else:
                self.say(after_line, block=False)
                self.play(FadeOut(key), run_time=0.3)
                self.show_tree(final, red=k)
            done.append(k)
        self.clear()

    # ---------- 3. reveal the assumption (simplified on purpose) ----------
    def p3_disk(self):
        self.sec("¿Por qué en disco?")
        self.add(footnote())
        c = card(12.2, 4.9).move_to(P(0.1, -0.15))
        rows = VGroup(
            Text("40 000 000 cédulas × ≈ 25 KB (foto y datos personales) ≈ 1 TB", font_size=26),
            Text("RAM: demasiado grande para caber", font_size=26, color=BAD),
            Text("RAM: volátil, al apagar se pierde todo", font_size=26, color=BAD),
            Text("los datos viven en disco, y leer el disco es lento", font_size=26),
            Text("lo que importa: leer el disco la menor cantidad de veces", font_size=28, color=HL, weight=BOLD),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.38).move_to(c[0]).shift(DOWN * 0.1)
        self.say("¿Por qué importa tanto cuántas lecturas hacemos? Cada cédula, con su foto y sus datos personales, ocupa unos veinticinco kilobytes. Cuarenta millones de cédulas son cerca de un terabyte.", block=False)
        self.play(FadeIn(c), FadeIn(rows[0]))
        self.say("¿Por qué no tenerlo todo en memoria RAM? Primero, porque con tantos datos es demasiado grande.", block=False)
        self.play(FadeIn(rows[1]))
        self.say("Y segundo, porque la RAM es volátil: si se apaga el computador, se pierde todo.", block=False)
        self.play(FadeIn(rows[2]))
        self.say("Así que los datos viven en disco, y leer del disco es mucho más lento que leer de la memoria.", block=False)
        self.play(FadeIn(rows[3]))
        self.say("Por eso lo que importa es minimizar las lecturas de disco. Por eso contamos lecturas y no comparaciones. Son cálculos simplificados.", block=False)
        self.play(FadeIn(rows[4]))
        self.clear()

    def p3_levels(self):
        self.sec("Cuatro niveles alcanzan")
        self.add(footnote())
        o = Text(f"cada nodo guarda unas {FAN} llaves", font_size=26, color=HL).move_to(UP * 2.4)
        self.say(f"Supongamos que cada nodo guarda unas doscientas llaves. Veamos cuánto crece el árbol por nivel.", block=False)
        self.play(FadeIn(o))
        sketch = VGroup()
        counts = ["1 nodo", "200 nodos", "40 000 nodos", "8 000 000 hojas"]
        for d in range(BP_LEVELS):
            y = 1.6 - d * 0.85
            n = 1 if d == 0 else 3
            row = VGroup(*[Rectangle(width=0.9, height=0.35, color=LEAF_C if d == 3 else INNER_C) for _ in range(n)]).arrange(RIGHT, buff=0.25)
            if d:
                row.add(Text("…", font_size=30, color=MUTED))
                row.add(Rectangle(width=0.9, height=0.35, color=LEAF_C if d == 3 else INNER_C))
                row.arrange(RIGHT, buff=0.25)
            row.move_to(P(-2.0, y))
            lab = Text(counts[d], font_size=24, color=ACCENT).move_to(P(2.8, y))
            sketch.add(VGroup(row, lab))
        links = VGroup(*[Line(sketch[d][0][0].get_bottom(), sketch[d + 1][0].get_top(), color=MUTED, stroke_width=2) for d in range(3)])
        self.say("La raíz tiene doscientos hijos, el siguiente nivel cuarenta mil nodos, y el cuarto nivel, ocho millones de hojas.", block=False)
        self.play(LaggedStart(*[FadeIn(s) for s in sketch], lag_ratio=0.5), Create(links), run_time=3)
        t3 = Text("3 niveles: 200³ = 8 000 000 llaves < 40 000 000", font_size=24, color=BAD).move_to(P(0, -1.95))
        t4 = Text("4 niveles: 200⁴ = 1 600 millones ≥ 40 000 000 → 4 lecturas", font_size=24, color=OK).move_to(P(0, -2.55))
        self.say("Con tres niveles caben solo ocho millones de llaves: no alcanza para cuarenta millones de cédulas.", block=False)
        self.play(FadeIn(t3))
        self.say("Con cuatro niveles caben mil seiscientos millones. Así que encontrar cualquier cédula cuesta unas cuatro lecturas de disco.", block=False)
        self.play(FadeIn(t4))
        self.clear()

    def p3_tradeoff(self):
        self.sec(Text("El tradeoff de un árbol B+", t2s={"tradeoff": ITALIC}, font_size=40, weight=BOLD))
        self.add(footnote())
        lat = Text(f"una lectura de disco ≈ {READ_MS} ms", font_size=24, color=MUTED).move_to(P(0, 2.3))
        c = card(12.2, 3.4).move_to(P(0.1, -0.2))
        pts = VGroup(
            Text("todo en RAM: ≈ 1 TB, y se pierde al apagar", font_size=26, color=BAD),
            Text(f"árbol binario en disco: ≈ {BIN_READS} lecturas × {READ_MS} ms ≈ {BIN_READS * READ_MS} ms", font_size=26, color=BAD),
            Text(f"árbol B+ (≈ {FAN} llaves por nodo): {BP_LEVELS} lecturas × {READ_MS} ms ≈ {BP_LEVELS * READ_MS} ms", font_size=26, color=OK, weight=BOLD),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.5).move_to(c[0]).shift(DOWN * 0.1)
        self.say("Comparemos tres opciones. Supongamos que una lectura de disco tarda unos diez milisegundos.", block=False)
        self.play(FadeIn(lat), FadeIn(c))
        self.say("Guardar todo en memoria exige cerca de un terabyte de RAM, y se pierde al apagar.", block=False)
        self.play(FadeIn(pts[0]))
        self.say("Un árbol binario balanceado en disco necesita unas veinticinco lecturas por búsqueda: unos doscientos cincuenta milisegundos.", block=False)
        self.play(FadeIn(pts[1]))
        self.say("El árbol B más, con unas doscientas llaves por nodo, necesita cuatro lecturas: unos cuarenta milisegundos. Por eso las bases de datos usan árboles B más en sus índices.", block=False)
        self.play(FadeIn(pts[2]))
        self.play(Circumscribe(pts[2], color=OK))
        self.clear()

    # ---------- 4. summary ----------
    def p4_summary(self):
        self.sec("En resumen")
        pts = VGroup(
            Text("1. El costo real son las lecturas de nodos", font_size=26),
            Text("2. Orden alto: muchas llaves por nodo, árbol bajo", font_size=26),
            Text("3. Internos guían, las hojas guardan todas las llaves", font_size=26),
            Text("4. Hojas enlazadas: rangos eficientes", font_size=26),
            Text("5. Divisiones que crecen por la raíz", font_size=26),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.38).move_to(P(0, 0.1))
        self.add(card(pts.width + 1.2, pts.height + 1.1).move_to(pts).shift(UP * 0.1))
        lines_ = [
            "Resumamos. Cuando leer un nodo es caro, lo que importa es cuántos nodos leemos.",
            "Un árbol B más de orden alto guarda muchas llaves por nodo, así que es bajo y ancho.",
            "Los nodos internos solo guían, y las hojas guardan todas las llaves, cada una con su valor.",
            "Las hojas enlazadas permiten recorrer rangos sin volver a subir.",
            "Y al insertar, los nodos llenos se dividen y el árbol crece por la raíz, siempre balanceado.",
        ]
        for p, s in zip(pts, lines_):
            self.say(s, block=False)
            self.play(FadeIn(p))
        self.clear()

    # ---------- 5. code, built step by step, side by side with the tree ----------
    def code_panel(self, src, top=CODE_TOP, left=CODE_LEFT):
        c = Code(code_string=src, language="python", formatter_style="monokai", add_line_numbers=False,
                 paragraph_config={"font": MONO, "font_size": CODE_FS}).code_lines
        if c.width > CODE_W:
            c.scale_to_fit_width(CODE_W)
        if c.height > CODE_H:  # insert_node is the tallest block; keep it above the captions
            c.scale_to_fit_height(CODE_H)
        return c.move_to(P(left, top), aligned_edge=UL)

    def line_box(self, code, start, line):
        a, b = SPAN.get(line, (line, line))
        rows = [code[i - start] for i in range(a, b + 1) if len(code[i - start])]
        return SurroundingRectangle(VGroup(*rows), color=HL, buff=0.05, stroke_width=2.5)

    def tree_mob(self, t, floating=()):
        g, mobs = draw(t, cx=0, leaf_y=0)
        g.scale(TREE_SCALE, about_point=ORIGIN)
        g.move_to(P(TREE_X, 0)).align_to(P(0, TREE_TOP), UP)
        extra = VGroup()
        for name, n in floating:  # nodes created but not yet linked into the tree
            m = node_mob(n).scale(TREE_SCALE)
            extra.add(VGroup(m, Text(name, font_size=16, color=HL).next_to(m, UP, buff=0.08)))
        if len(extra):
            extra.arrange(RIGHT, buff=0.4).move_to(P(TREE_X, -2.0))
        return VGroup(g, extra), mobs

    def mark(self, note):
        """Start of a manual step (a click in the slides); nothing in the video."""

    def fill(self, name, drop=None):
        """Shows the empty stub, then replaces it by the full function body. drop (the previous code) fades out at the
        start of this slide: a FadeOut played after fill() with no note pending would end the previous slide instead."""
        if drop is not None:
            self.play(FadeOut(drop), run_time=0.4)
        s = self.code_panel(stub(name))
        self.play(FadeIn(s), run_time=0.5)
        self.beat(f"Pausa: ¿qué debería hacer {name}?")
        full = self.code_panel(block(name))
        self.play(FadeTransform(s, full), run_time=1.2)
        return full

    def play_trace(self, events, shown, step=0.5, on_screen=None):
        """Debugger view: each executed line of the shown functions is highlighted while the tree shows the same
        moment: orange box on the current node, yellow box on the key being read or the child being chosen."""
        code, cur, hl = None, None, None
        tree, mobs = self.tree_mob(events[0]["tree"])
        shown_sig = (sig(events[0]["tree"]), ())
        drawn_t, idmap = events[0]["tree"], events[0]["idmap"]  # the snapshot on screen; mobs is keyed by its nodes
        node_m = slot_m = arrow = None
        vars_pos, stack_pos = P(TREE_X, 2.25), P(TREE_X, 2.75)  # explicit: an empty Text has no center to move_to
        vars_t = Text(".", font_size=20).set_opacity(0).move_to(vars_pos)
        stack_t = Text(".", font_size=18).set_opacity(0).move_to(stack_pos)
        if on_screen is not None:  # the block fill() just showed: keep it instead of fading out and back in
            code, cur = on_screen, next(e["func"] for e in events if e["func"] in shown)
        self.play(FadeIn(tree), run_time=0.4)
        self.add(vars_t, stack_t)
        steps = trace_steps(events, shown)
        for i, e in enumerate(events):
            if i in steps:
                self.mark(steps[i])  # slides: one click per manual execution step
            if e["func"] in shown and e["func"] != cur:
                new = self.code_panel(block(e["func"]))
                if code is not None:
                    self.play(FadeOut(code), FadeOut(hl), run_time=0.3)
                code, cur = new, e["func"]
                hl = self.line_box(code, BLOCKS[cur][0], e["line"])
                self.play(FadeIn(code), Create(hl), run_time=0.4)
                anims = []
            elif e["func"] == cur and hl is None:
                hl = self.line_box(code, BLOCKS[cur][0], e["line"])
                anims = [Create(hl)]
            elif e["func"] == cur:
                anims = [hl.animate.become(self.line_box(code, BLOCKS[cur][0], e["line"]))]
            elif e["func"] == "child_pos":
                anims = []  # stays on the caller's line; only the tree shows which key is read
            else:
                continue
            # the next visible moment: a call to a hidden helper shows its whole effect on the step that calls it
            after = next((x for x in events[i + 1:] if x["func"] in shown or x["func"] == "child_pos"), events[i + 1] if i + 1 < len(events) else e)
            st = (sig(after["tree"]), tuple((nm, sig(n)) for nm, n in after["floating"]))
            if st != shown_sig:
                new_tree, mobs = self.tree_mob(after["tree"], after["floating"])
                anims.append(FadeTransform(tree, new_tree))
                tree, shown_sig = new_tree, st
                drawn_t, idmap = after["tree"], after["idmap"]
            drawn = idmap.get(e["node"]) if e["node"] else None
            nm = mobs.get(id(drawn)) if drawn is not None else None
            if nm is not None:
                box = SurroundingRectangle(nm, color=ORANGE, buff=0.07, stroke_width=3)
                if node_m is None:  # explicit None checks: an empty VGroup is falsy
                    node_m = box
                    anims.append(Create(box))
                else:
                    anims.append(node_m.animate.become(box))
            # which key slot (or child) does this line read?
            a, b = SPAN.get(e["line"], (e["line"], e["line"]))
            text = " ".join(SRC_LINES[a - 1:b])
            slot_target = None
            if nm is not None and e["pos"] is not None:
                slot = e["pos"] - 1 if "], pos - 1" in text else e["pos"]
                reads_key = ("get_element(keys, pos)" in text or 'node["keys"], pos' in text or 'node["values"], pos' in text
                             or 'insert_element(node["keys"], key, pos)' in text)
                if reads_key and 0 <= slot < len(nm[0]):
                    slot_target = nm[0][slot]
            child_m = mobs.get(id(idmap.get(e["child"]))) if e["child"] and 'node["children"], pos' in text else None
            if child_m is not None:
                slot_target = child_m
            if slot_target is not None:
                sbox = SurroundingRectangle(slot_target, color=HL, buff=0.04, stroke_width=4)
                if slot_m is None:
                    slot_m = sbox
                    anims.append(Create(sbox))
                else:
                    anims.append(slot_m.animate.become(sbox))  # become() restores stroke; set_opacity(1) would also fill the box
            elif slot_m is not None:
                anims.append(slot_m.animate.set_stroke(opacity=0))
            if arrow is not None:
                anims.append(FadeOut(arrow))
                arrow = None
            if child_m is not None and hl is not None:  # link the code line that picks the child to that child
                arrow = Arrow(hl.get_right(), child_m.get_left() if child_m.get_center()[0] > hl.get_right()[0] else child_m.get_top(),
                              buff=0.08, color=HL, stroke_width=3, max_tip_length_to_length_ratio=0.06)
                anims.append(GrowArrow(arrow))
            anims.append(Transform(vars_t, Text(e["vars"] or ".", font_size=20, color=HL).set_opacity(1 if e["vars"] else 0).move_to(vars_pos)))
            anims.append(Transform(stack_t, Text(" → ".join(e["stack"]), font_size=18, color=MUTED).move_to(stack_pos)))
            self.play(*anims, run_time=step)
        self.wait(0.6)
        return code, mobs, drawn_t

    def p5_skeleton(self):
        self.sec("Implementación: el esqueleto")
        names = list(BLOCKS)
        half = (len(names) + 1) // 2
        cols = VGroup()
        for part, left in ((names[:half], CODE_LEFT), (names[half:], 0.3)):
            cols.add(self.code_panel("\n".join(stub(n) for n in part), left=left))
        self.say("Ahora construyamos el código paso a paso, con el estilo del curso: sin clases, solo diccionarios y funciones.", block=False)
        self.play(FadeIn(cols[0]))
        self.say("Empezamos con el esqueleto: todas las firmas, con pass. Luego llenaremos una función a la vez.", block=False)
        self.play(FadeIn(cols[1]))
        self.clear()

    def p5_struct(self):
        self.sec("Implementación: la estructura")
        self.say("Primero new map. Igual que la tabla de hash del curso guarda su capacidad, el árbol guarda su orden, y empieza sin raíz.", block=False)
        c1 = self.fill("new_map")
        self.say("Luego new node: si es hoja, sus llaves, los valores si es hoja o los hijos si es interno, y next para enlazar hojas.", block=False)
        c2 = self.fill("new_node", drop=c1)
        ex = VGroup(
            Text('{"root": None, "order": 4}', font=MONO, font_size=18, color=HL),
            Text("orden 4 → máximo 3 llaves por nodo", font_size=22, color=HL),
        ).arrange(DOWN, buff=0.35).move_to(P(3.6, 1.2))
        self.say("El orden se pasa como parámetro a las funciones que lo necesitan. Con orden cuatro, un nodo admite hasta tres llaves.", block=False)
        self.play(FadeIn(ex))
        self.clear()

    def p5_child(self):
        self.sec("Elegir el hijo: child_pos")
        self.say("La pieza que usan todas las operaciones es child pos: cuenta cuántas llaves del nodo son menores o iguales que la buscada.", block=False)
        c = self.fill("child_pos")
        q = Text("¿por dónde baja el 65?", font_size=24, color=WHITE).move_to(P(TREE_X, -1.3))
        self.say("Sigámosla para insertar el sesenta y cinco. Cada vez que lee una llave, la vemos resaltada en el árbol.", block=False)
        self.play(FadeIn(q))
        self.beat("Pausa: ¿qué posición devolverá child_pos para 65 en [30, 50, 70]?")
        code, mobs, t = self.play_trace(EV_CHILD, {"child_pos"}, step=0.7, on_screen=c)
        target = mobs[id(leaves(t)[2])]
        line = code[BLOCKS["child_pos"][1] - BLOCKS["child_pos"][0]]
        arrow = Arrow(line.get_right() + RIGHT * 0.1, target.get_left(), buff=0.1, color=HL, stroke_width=4)
        res = Text("pos = 2 → el 65 va a la hoja 50, 60", font_size=22, color=HL).move_to(P(TREE_X, -1.9))
        self.say("Devuelve la posición dos: el tercer hijo. Esa flecha une la línea de código con el lugar del árbol donde caerá la inserción.", block=False)
        self.play(GrowArrow(arrow), FadeIn(res), Indicate(target, color=HL))
        self.clear()

    def p5_get(self):
        self.sec("Implementación: búsqueda")
        self.say("Ahora get, que solo llama a get node sobre la raíz, y get node, que hace el trabajo.", block=False)
        c = self.fill("get_node")
        self.say("Busquemos el sesenta, despacio. En el árbol, el recuadro naranja es el nodo actual, y el amarillo la llave o el hijo que se está leyendo.", block=False)
        self.beat("Pausa: ¿cuántos nodos leerá get para encontrar el 60?")
        self.play_trace(EV_GET, {"get_node"}, step=0.7, on_screen=c)
        self.say("En un nodo interno baja recursivamente al hijo elegido. En la hoja compara la llave anterior a pos y devuelve su valor. Leyó dos nodos.", block=False)
        self.wait(0.5)
        self.clear()

    def p5_keys(self):
        self.sec("Implementación: consulta por rango")
        self.say("Keys llama a keys range con una lista vacía, que se va llenando con la respuesta.", block=False)
        c = self.fill("keys_range")
        self.say("Para el rango de treinta y cinco a sesenta y cinco, keys range baja recursivamente hasta la hoja inicial y luego camina por next.", block=False)
        self.beat("Pausa: ¿qué llaves terminarán en list_key, y cuándo se detiene?")
        self.play_trace(EV_KEYS, {"keys_range"}, step=0.5, on_screen=c)
        self.say("Agrega a list key las llaves del rango, y termina al ver la primera llave mayor que sesenta y cinco.", block=False)
        self.wait(0.5)
        self.clear()

    def p5_put(self):
        # (a) put and insert_node with code; the helpers act on the tree but their code waits
        self.sec("Implementación: inserción")
        self.say("Put crea la raíz si el árbol está vacío, y llama a insert node pasándole el orden.", block=False)
        c = self.fill("put")
        self.say("Insert node baja recursivamente, inserta en la hoja, y si el nodo llega a tener tantas llaves como el orden, lo divide. "
                 "Por ahora no veremos el código de child pos, split leaf ni split inner: solo su efecto sobre el árbol.", block=False)
        self.fill("insert_node", drop=c)
        self.clear()
        self.sec("Inserción completa: el 95")
        self.say("Insertemos el noventa y cinco, siguiendo solo put e insert node. Las divisiones las veremos como cambios en el árbol.", block=False)
        self.beat("Pausa: ¿qué nodos se dividirán, y qué llave terminará en la nueva raíz?")
        self.play_trace(*TRACES["put95_top"], step=0.5)
        self.say("La hoja se dividió, el padre recibió la copia del noventa y también se dividió, y put creó una raíz nueva con el setenta. El árbol creció un nivel.", block=False)
        self.wait(0.5)
        self.clear()
        # (b) each helper's code, one at a time, traced on the moment it runs
        self.sec("Ayudante: split_leaf")
        self.say("Ahora sí, el código de cada ayudante. Split leaf parte la hoja en dos y copia hacia arriba la primera llave de la derecha.", block=False)
        c = self.fill("split_leaf")
        self.say("Veámoslo con la hoja [10, 20, 30, 40], que se desborda al insertar el cuarenta.", block=False)
        self.beat("Pausa: ¿qué llave se copia hacia arriba?")
        self.play_trace(*TRACES["split_leaf"], step=0.55, on_screen=c)
        self.say("Split leaf devolvió el treinta y la mitad derecha. Con eso, put creó la raíz nueva.", block=False)
        self.wait(0.5)
        self.clear()
        self.sec("Ayudante: split_inner")
        self.say("Split inner parte un nodo interno, pero mueve hacia arriba la llave del medio, sin dejar copia.", block=False)
        c = self.fill("split_inner")
        self.say("Veámoslo con la raíz [30, 50, 70, 90], que se desbordó al insertar el noventa y cinco.", block=False)
        self.beat("Pausa: ¿qué llave sube, y con cuántos hijos queda cada mitad?")
        self.play_trace(*TRACES["split_inner"], step=0.55, on_screen=c)
        self.say("Split inner devolvió el setenta, que ya no está en ninguna mitad, y put lo usó para crear la nueva raíz.", block=False)
        self.wait(0.5)
        self.clear()

    def p6_close(self):
        c = card(7.4, 1.7).move_to(P(0, 2.35))
        t = Text("¿Preguntas?", font_size=60, weight=BOLD, color=PINK).move_to(c[0]).shift(DOWN * 0.08)
        g, _ = draw(S10, leaf_y=-2.2)
        lab = Text("árbol B+ de orden 4", font_size=22, color=MUTED).move_to(P(0, -3.0))
        self.say("Eso es el árbol B más: pocos niveles, hojas enlazadas, y divisiones que lo mantienen balanceado. "
                 "Imagen final: el árbol de orden cuatro de los ejemplos, para preguntas.", block=False)
        self.play(FadeIn(c), FadeIn(t), FadeIn(g), FadeIn(lab))
        self.wait(1)


class EDA10BPlusV2(BPlusStory, EDABase):
    def beat(self, note):
        """Prediction pause: let the narration end, then hold still."""
        if self.time < self.vo_end:
            self.wait(self.vo_end - self.time + 0.2)
        self.wait(1.5)


class EDA10BPlusSlides(BPlusStory, EDABase, Slide):
    """No voice and no captions: each say() and beat() is a click, and its text is that slide's speaker note."""

    skip_reversing = True  # PyAV crashed generating reversed clips ("Invalid argument: rev_*.mp4"); reverse playback unused in reveal.js

    def setup(self):
        super().setup()
        self.pending = []
        self.camera.background_color = ManimColor(BG)  # manim-slides calls .to_hex() on it
        side = Text("Estructuras de Datos y Algoritmos", font=MONO, font_size=13, weight=BOLD).rotate(PI / 2)
        self.side = side.move_to(P(-6.92, -3.75), aligned_edge=DOWN)
        self.page_t = self.page_mob(1)
        self.add(self.side, self.page_t)

    def page_mob(self, n):
        return Text(str(n), font_size=16, color=MUTED).move_to(P(6.85, -3.68))

    def next_slide(self, **kw):
        super().next_slide(**kw)
        new = self.page_mob(self._current_slide)  # measured: _current_slide already equals the 1-based number shown (an empty first slide is dropped)
        self.remove(self.page_t)
        self.add(new)
        self.page_t = new

    def say(self, text, **kw):
        self.pending.append(text)  # attached to the slide that starts with the next animation

    mark = say

    def wait(self, duration=1.0, *args, **kwargs):
        # slides advance on the teacher's click, so story pauses are cut to a frame or two
        super().wait(min(duration, 0.05), *args, **kwargs)

    def beat(self, note):
        if self.pending:  # the narration before the pause gets its own still slide
            notes, self.pending = "\n\n".join(self.pending), []
            self.next_slide(notes=notes)
            self.boundary = False
            self.flush_fade()
            super().wait(0.1)
        self.pending.append(note)

    def play(self, *args, **kw):
        if self.pending or getattr(self, "boundary", False):
            self.next_slide(notes="\n\n".join(self.pending) or "Siguiente sección.")
            self.pending, self.boundary = [], False
        self.flush_fade()
        super().play(*args, **kw)

    def clear(self):
        if self.pending:  # a line that talks over a still screen gets its own slide
            notes, self.pending = "\n\n".join(self.pending), []
            self.next_slide(notes=notes)
            super().wait(0.1)
        self.to_fade = [m for m in self.mobjects if m is not self.side and m is not self.page_t]
        self.boundary = True

    def flush_fade(self):
        fade, self.to_fade = getattr(self, "to_fade", []), []
        if fade:
            super().play(*[FadeOut(m) for m in fade], run_time=0.3)

    def tear_down(self):
        pass
