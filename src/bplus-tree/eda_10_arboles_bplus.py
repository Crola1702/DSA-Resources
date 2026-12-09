from bisect import bisect_right, insort

from manim import *

from eda_common import *

MAXK = 3  # order 4: at most 3 keys and 4 children per node (shown on screen)
CW, CH = 0.62, 0.55
INNER_C = BLUE_C
LEAF_C = GREEN_C


# ---------- real B+ tree (leaf split copies the separator up, internal split moves it up) ----------
def leaf(*keys):
    return {"leaf": True, "keys": list(keys)}


def inner(keys, kids):
    return {"leaf": False, "keys": list(keys), "kids": kids}


def _ins(n, k):
    if n["leaf"]:
        insort(n["keys"], k)
        if len(n["keys"]) > MAXK:
            right = leaf(*n["keys"][2:])
            n["keys"] = n["keys"][:2]
            return right["keys"][0], right  # copy: the separator stays in the right leaf
        return None
    i = bisect_right(n["keys"], k)
    res = _ins(n["kids"][i], k)
    if res:
        sep, r = res
        n["keys"].insert(i, sep)
        n["kids"].insert(i + 1, r)
        if len(n["keys"]) > MAXK:
            up = n["keys"][2]  # move: the separator leaves this level
            right = inner(n["keys"][3:], n["kids"][3:])
            n["keys"], n["kids"] = n["keys"][:2], n["kids"][:3]
            return up, right
    return None


def insert(t, k):
    res = _ins(t, k)
    return inner([res[0]], [t, res[1]]) if res else t


def build(keys):
    t = leaf()
    for k in keys:
        t = insert(t, k)
    return t


def sig(n):
    return tuple(n["keys"]) if n["leaf"] else (tuple(n["keys"]), tuple(sig(c) for c in n["kids"]))


def leaves(n):
    return [n] if n["leaf"] else [l for c in n["kids"] for l in leaves(c)]


def range_query(t, lo, hi):
    n = t
    while not n["leaf"]:
        n = n["kids"][bisect_right(n["keys"], lo)]
    ls = leaves(t)
    out = []
    for l in ls[next(i for i, x in enumerate(ls) if x is n):]:
        for k in l["keys"]:
            if k > hi:
                return out
            if k >= lo:
                out.append(k)
    return out


SEQ = [10, 20, 30, 40, 50, 60, 70, 80, 90, 95]
S3 = leaf(10, 20, 30)
S4 = inner([30], [leaf(10, 20), leaf(30, 40)])
S8 = inner([30, 50, 70], [leaf(10, 20), leaf(30, 40), leaf(50, 60), leaf(70, 80)])
S9 = inner([30, 50, 70], [leaf(10, 20), leaf(30, 40), leaf(50, 60), leaf(70, 80, 90)])
S10 = inner([70], [inner([30, 50], [leaf(10, 20), leaf(30, 40), leaf(50, 60)]), inner([90], [leaf(70, 80), leaf(90, 95)])])
# self-check: every tree drawn after an insert is what the real algorithm produces
for n, s in ((3, S3), (4, S4), (8, S8), (9, S9), (10, S10)):
    assert sig(build(SEQ[:n])) == sig(s), n
assert range_query(build(SEQ[:8]), 35, 65) == [40, 50, 60]
assert bisect_right(S8["keys"], 60) == 2  # search 60 goes to the third child
assert 200 ** 3 * 200 == 1_600_000_000

# overflow snapshots (drawn only for the instant before a split)
OVER4 = leaf(10, 20, 30, 40)
OVER95 = inner([30, 50, 70], [leaf(10, 20), leaf(30, 40), leaf(50, 60), leaf(70, 80, 90, 95)])
OVERROOT = inner([30, 50, 70, 90], [leaf(10, 20), leaf(30, 40), leaf(50, 60), leaf(70, 80), leaf(90, 95)])


def height(n):
    return 1 if n["leaf"] else 1 + height(n["kids"][0])


def node_mob(n):
    slots = max(MAXK, len(n["keys"]))
    over = len(n["keys"]) > MAXK
    col = BAD if over else (LEAF_C if n["leaf"] else INNER_C)
    cells = VGroup(*[Rectangle(width=CW, height=CH, color=col, stroke_width=3) for _ in range(slots)]).arrange(RIGHT, buff=0)
    for i in range(len(n["keys"]), slots):
        cells[i].set_stroke(opacity=0.35)
    labels = VGroup(*[Text(str(k), font_size=22).move_to(cells[i]) for i, k in enumerate(n["keys"])])
    return VGroup(cells, labels)


def draw(t, cx=0.0, leaf_y=-1.2, dy=1.45, gap=0.45):
    """Returns (group, mobs) with mobs[id(node)] = node mobject."""
    ls = leaves(t)
    ws = [max(MAXK, len(l["keys"])) * CW for l in ls]
    x = cx - (sum(ws) + gap * (len(ls) - 1)) / 2
    xs = {}
    for l, w in zip(ls, ws):
        xs[id(l)] = x + w / 2
        x += w + gap
    h = height(t)
    mobs, edges = {}, VGroup()

    def place(n, d):
        if not n["leaf"]:
            for c in n["kids"]:
                place(c, d + 1)
            xs[id(n)] = (xs[id(n["kids"][0])] + xs[id(n["kids"][-1])]) / 2
        mobs[id(n)] = node_mob(n).move_to(P(xs[id(n)], leaf_y + (h - 1 - d) * dy))

    place(t, 0)

    def wire(n):
        if n["leaf"]:
            return
        m = mobs[id(n)][0]
        for i, c in enumerate(n["kids"]):
            start = P(m.get_left()[0] + i * CW, m.get_bottom()[1], ) if i < len(m) else m.get_corner(DR)
            edges.add(Line(start, mobs[id(c)].get_top(), color=MUTED, stroke_width=2.5))
            wire(c)

    wire(t)
    links = VGroup(*[Arrow(mobs[id(a)].get_right(), mobs[id(b)].get_left(), buff=0.04, color=LEAF_C, stroke_width=3,
                           max_tip_length_to_length_ratio=0.35) for a, b in zip(ls, ls[1:])])
    return VGroup(edges, links, *mobs.values()), mobs


class EDA10ArbolesBPlus(EDABase):
    def construct(self):
        self.s1_title()
        self.s2_why()
        self.s3_structure()
        self.s4_search()
        self.s5_range()
        self.s6_insert()
        self.s7_disk()
        self.s8_close()

    def swap(self, t, **kw):
        g, mobs = draw(t, **kw)
        self.play(FadeTransform(self.tg, g), run_time=0.9)
        self.tg = g
        return mobs

    def s1_title(self):
        self.title_scene(10, "Árboles B+")
        self.say("Los árboles que hemos visto guardan una llave por nodo. Funcionan muy bien mientras todo cabe en la memoria.")
        self.say("Pero las bases de datos guardan millones de registros en disco. Para ellas existe el árbol B más.")
        self.clear()

    def s2_why(self):
        self.sec("¿Por qué otro árbol?")
        dots = VGroup()
        edges = VGroup()
        pts = {}
        for d in range(4):
            for i in range(2 ** d):
                x = -4.0 + (i + 0.5) * 4.6 / 2 ** d - 2.3 + 0.0
                pts[(d, i)] = P(x + 0.3, 1.6 - d * 1.0)
                dots.add(Dot(pts[(d, i)], radius=0.11, color=ACCENT))
                if d:
                    edges.add(Line(pts[(d - 1, i // 2)], pts[(d, i)], color=MUTED, stroke_width=2))
        bin_lab = Text("binario: altura ≈ log₂ N", font_size=24, color=ACCENT).move_to(P(-4.0, -2.0))
        self.say("En un árbol binario balanceado, la altura crece como el logaritmo en base dos de N.", block=False)
        self.play(Create(edges), FadeIn(dots), FadeIn(bin_lab))
        disk = Text("cada nivel = una lectura de disco", font_size=22, color=HL).move_to(P(-4.0, 2.4))
        self.say("Si el árbol vive en disco, bajar un nivel significa leer un bloque del disco, y eso es miles de veces más lento que leer la memoria.", block=False)
        self.play(FadeIn(disk))
        wide = VGroup(*[Rectangle(width=0.32, height=0.45, color=INNER_C) for _ in range(9)]).arrange(RIGHT, buff=0).move_to(P(3.4, 1.4))
        kids = VGroup(*[VGroup(*[Rectangle(width=0.16, height=0.3, color=LEAF_C) for _ in range(6)]).arrange(RIGHT, buff=0) for _ in range(5)])
        kids.arrange(RIGHT, buff=0.15).move_to(P(3.4, -0.2))
        ks = VGroup(*[Line(wide.get_bottom() + RIGHT * (i - 2) * 0.55, k.get_top(), color=MUTED, stroke_width=2) for i, k in enumerate(kids)])
        bp_lab = Text("B+: altura ≈ log₂₀₀ N", font_size=24, color=LEAF_C).move_to(P(3.4, -2.0))
        self.say("La idea del árbol B más es poner muchas llaves en cada nodo. Así cada nodo tiene muchos hijos, y el árbol queda bajo y ancho.", block=False)
        self.play(FadeIn(wide), Create(ks), FadeIn(kids), FadeIn(bp_lab))
        self.say("Con doscientos hijos por nodo, la altura crece como el logaritmo en base doscientos: muy pocos niveles, muy pocas lecturas.")
        self.clear()

    def s3_structure(self):
        self.sec("Estructura de un nodo")
        conv = Text("En este video: orden 4, hasta 3 llaves y 4 hijos por nodo", font_size=24, color=HL).move_to(UP * 2.5)
        self.say("Cada nodo guarda varias llaves ordenadas. En este video usaremos árboles de orden cuatro: hasta tres llaves y cuatro hijos por nodo.", block=False)
        self.play(FadeIn(conv))
        n = node_mob(inner([30, 50, 70], [])).scale(1.4).move_to(UP * 0.9)
        self.play(FadeIn(n))
        ranges = ["< 30", "30 a 49", "50 a 69", "≥ 70"]
        cells = n[0]
        ptrs, labs = VGroup(), VGroup()
        for i, r in enumerate(ranges):
            x = cells.get_left()[0] + i * CW * 1.4
            end = P(-3.6 + i * 2.4, -0.9)
            ptrs.add(Arrow(P(x, cells.get_bottom()[1], ), end, buff=0.05, color=MUTED, stroke_width=3))
            labs.add(Text(r, font_size=22, color=ACCENT).next_to(end, DOWN, buff=0.15))
        self.say("Tres llaves dividen los valores en cuatro rangos, y cada rango tiene su propio puntero hacia un hijo.", block=False)
        self.play(LaggedStart(*[AnimationGroup(GrowArrow(p), FadeIn(l)) for p, l in zip(ptrs, labs)], lag_ratio=0.4), run_time=2.5)
        self.say("Por ejemplo, todo valor entre cincuenta y sesenta y nueve se busca bajando por el tercer puntero.")
        self.clear()
        self.sec("Nodos internos y hojas")
        g, mobs = draw(S8, cx=-1.6, leaf_y=-0.8)
        self.tg = g
        self.say("Este es un árbol B más completo. Arriba está un nodo interno, y abajo, las hojas.", block=False)
        self.play(FadeIn(g))
        notes = VGroup(
            Text("internos: solo guían", font_size=22, color=INNER_C),
            Text("hojas: todas las llaves", font_size=22, color=LEAF_C),
            Text("y sus datos", font_size=22, color=LEAF_C),
            Text("hojas enlazadas →", font_size=22, color=LEAF_C),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(P(4.9, 0.3))
        self.say("Los nodos internos solo guían la búsqueda. Sus llaves son copias que indican hacia dónde bajar.", block=False)
        self.play(FadeIn(notes[0]), Indicate(mobs[id(S8)], color=INNER_C))
        self.say("Las hojas, en cambio, contienen todas las llaves junto con sus datos. Toda la información vive en el último nivel.", block=False)
        self.play(FadeIn(notes[1]), FadeIn(notes[2]), *[Indicate(mobs[id(l)], color=LEAF_C) for l in leaves(S8)])
        self.say("Además, cada hoja apunta a la siguiente, formando una lista enlazada ordenada de izquierda a derecha.", block=False)
        self.play(FadeIn(notes[3]), LaggedStart(*[Indicate(a, color=HL) for a in g[1]], lag_ratio=0.3))
        self.say("Esa es la diferencia con el árbol B clásico, que guarda datos en todos sus nodos y no enlaza sus hojas.")
        self.clear()

    def s4_search(self):
        self.sec("Búsqueda")
        g, mobs = draw(S8, cx=-1.6, leaf_y=-0.8)
        self.tg = g
        self.add(g)
        q = Text("buscar 60", font_size=28, color=HL).move_to(P(4.9, 1.6))
        self.say("Busquemos la llave sesenta. Empezamos siempre en la raíz.", block=False)
        self.play(FadeIn(q), mobs[id(S8)][0].animate.set_fill(HL, 0.25))
        step1 = Text("50 ≤ 60 < 70", font_size=24).move_to(P(4.9, 0.8))
        step2 = Text("→ tercer hijo", font_size=24).move_to(P(4.9, 0.3))
        self.say("Sesenta es mayor o igual que cincuenta y menor que setenta, así que bajamos por el tercer puntero.", block=False)
        self.play(FadeIn(step1), FadeIn(step2), g[0][2].animate.set_color(HL).set_stroke(width=5))
        target = leaves(S8)[2]
        self.play(mobs[id(target)][0].animate.set_fill(HL, 0.25))
        found = Text("encontrada en la hoja", font_size=24, color=OK).move_to(P(4.9, -0.5))
        self.say("En la hoja recorremos sus pocas llaves y encontramos el sesenta.", block=False)
        self.play(mobs[id(target)][0][1].animate.set_fill(OK, 0.6), FadeIn(found))
        self.say("Toda búsqueda termina en una hoja, y todas las hojas están a la misma profundidad. El costo es siempre la altura del árbol.")
        self.clear()

    def s5_range(self):
        self.sec("Consultas por rango")
        g, mobs = draw(S8, cx=-1.6, leaf_y=-0.8)
        self.tg = g
        self.add(g)
        q = Text("llaves entre 35 y 65", font_size=26, color=HL).move_to(P(4.9, 1.6))
        self.say("Las hojas enlazadas brillan en las consultas por rango. Pidamos todas las llaves entre treinta y cinco y sesenta y cinco.", block=False)
        self.play(FadeIn(q))
        ls = leaves(S8)
        self.say("Primero bajamos, como en una búsqueda normal, hasta la hoja donde estaría el treinta y cinco.", block=False)
        self.play(mobs[id(S8)][0].animate.set_fill(HL, 0.25), g[0][1].animate.set_color(HL).set_stroke(width=5))
        self.play(mobs[id(ls[1])][0].animate.set_fill(HL, 0.25))
        res = Text("40", font_size=26, color=OK).move_to(P(4.9, 0.6))
        self.say("Desde ahí avanzamos hacia la derecha por la lista de hojas, sin volver a subir al árbol.", block=False)
        self.play(mobs[id(ls[1])][0][0].animate.set_fill(GRAY, 0.5), mobs[id(ls[1])][0][1].animate.set_fill(OK, 0.6), FadeIn(res))
        self.play(Indicate(g[1][1], color=HL))
        res2 = Text("40, 50, 60", font_size=26, color=OK).move_to(res)
        self.play(mobs[id(ls[2])][0][0].animate.set_fill(OK, 0.6), mobs[id(ls[2])][0][1].animate.set_fill(OK, 0.6), Transform(res, res2))
        self.play(Indicate(g[1][2], color=HL))
        stop = Text("70 > 65: parar", font_size=24, color=BAD).move_to(P(4.9, -0.2))
        self.say("Al llegar al setenta, que ya es mayor que sesenta y cinco, nos detenemos. El resultado es cuarenta, cincuenta y sesenta.", block=False)
        self.play(mobs[id(ls[3])][0][0].animate.set_fill(BAD, 0.5), FadeIn(stop))
        self.say("El costo es la altura del árbol más las hojas que recorremos. Por eso los árboles B más son ideales para consultas por rango.")
        self.clear()

    def s6_insert(self):
        self.sec("Inserción y división")
        lab = Text("insertar 10, 20, 30", font_size=24, color=HL).move_to(P(-4.6, 2.55))
        g, _ = draw(S3, leaf_y=-0.2)
        self.tg = g
        self.say("Construyamos un árbol desde cero. Insertamos diez, veinte y treinta: caben en una sola hoja, que también es la raíz.", block=False)
        self.play(FadeIn(lab), FadeIn(g))
        lab2 = Text("insertar 40", font_size=24, color=HL).move_to(lab)
        self.say("Al insertar cuarenta, la hoja queda con cuatro llaves. Eso supera el máximo de tres: hay que dividirla.", block=False)
        self.play(Transform(lab, lab2))
        self.swap(OVER4, leaf_y=-0.2)
        self.say("La hoja se parte en dos hojas de dos llaves. La primera llave de la hoja derecha, el treinta, se copia hacia arriba.", block=False)
        self.swap(S4, leaf_y=-0.8)
        note = Text("hoja: el 30 se copia y sigue en la hoja", font_size=22, color=LEAF_C).move_to(P(0, -2.0))
        self.say("Fíjate en que el treinta sigue en la hoja: en un árbol B más, toda llave debe estar en una hoja. Arriba solo queda una copia.", block=False)
        self.play(FadeIn(note))
        self.wait(0.5)
        self.play(FadeOut(note))
        lab3 = Text("insertar 50, 60, 70, 80", font_size=24, color=HL).move_to(lab)
        self.say("Al insertar cincuenta, sesenta, setenta y ochenta, ocurren dos divisiones más del mismo tipo. La raíz se llena.", block=False)
        self.play(Transform(lab, lab3))
        self.swap(S8, leaf_y=-0.8)
        lab4 = Text("insertar 90", font_size=24, color=HL).move_to(lab)
        self.say("El noventa cabe en la última hoja sin problema.", block=False)
        self.play(Transform(lab, lab4))
        self.swap(S9, leaf_y=-0.8)
        lab5 = Text("insertar 95", font_size=24, color=HL).move_to(lab)
        self.say("Ahora insertamos noventa y cinco. La última hoja se desborda con cuatro llaves.", block=False)
        self.play(Transform(lab, lab5))
        self.swap(OVER95, leaf_y=-0.8)
        self.say("Se divide igual que antes, y el noventa se copia hacia arriba. Pero ahora la raíz queda con cuatro llaves: también se desborda.", block=False)
        self.swap(OVERROOT, leaf_y=-0.8)
        self.say("Un nodo interno se divide distinto: la llave del medio, el setenta, sube y deja de estar en ese nivel. No se copia, se mueve.", block=False)
        self.swap(S10, leaf_y=-1.2)
        note2 = Text("interno: el 70 sube y no se repite", font_size=22, color=INNER_C).move_to(P(0, -2.1))
        self.play(FadeIn(note2))
        self.say("Como el setenta sube a una raíz nueva, el árbol gana un nivel. Los árboles B más crecen por la raíz, no por las hojas.")
        self.say("Por eso todas las hojas siguen a la misma profundidad. El árbol está siempre balanceado, sin rotaciones.")
        self.clear()

    def s7_disk(self):
        self.sec("¿Por qué en disco y bases de datos?")
        page = VGroup(Rectangle(width=5.2, height=0.7, color=LEAF_C), Text("1 nodo = 1 página de disco", font_size=24, color=LEAF_C)).move_to(UP * 2.3)
        page[1].move_to(page[0])
        self.say("En la práctica, cada nodo ocupa una página de disco. Leer un nodo es una sola lectura, sin importar cuántas llaves tenga.", block=False)
        self.play(FadeIn(page))
        rows = [("nivel 1 (raíz)", "1 nodo"), ("nivel 2", "200 nodos"), ("nivel 3", "40 000 nodos"), ("nivel 4 (hojas)", "8 000 000 hojas")]
        tbl = VGroup()
        for k, (a, b) in enumerate(rows):
            tbl.add(VGroup(Text(a, font_size=24).move_to(P(-3.0, 1.2 - k * 0.6)), Text(b, font_size=24, color=ACCENT).move_to(P(1.0, 1.2 - k * 0.6))))
        self.say("Supongamos que en una página caben unas doscientas llaves. Contemos cuántos nodos hay por nivel.", block=False)
        self.play(FadeIn(tbl[0]))
        self.say("La raíz tiene doscientos hijos. Cada uno de ellos tiene otros doscientos: cuarenta mil. Y en el cuarto nivel hay ocho millones de hojas.", block=False)
        self.play(LaggedStart(*[FadeIn(r) for r in tbl[1:]], lag_ratio=0.6), run_time=3)
        total = Text("8 000 000 hojas × 200 llaves = 1 600 millones de llaves", font_size=26, color=HL).move_to(P(0, -1.3))
        self.say("Con doscientas llaves por hoja, son mil seiscientos millones de llaves, alcanzables con solo cuatro lecturas de disco.", block=False)
        self.play(FadeIn(total))
        cmp = Text("árbol binario balanceado: unos 31 niveles", font_size=24, color=BAD).move_to(P(0, -2.0))
        self.say("Un árbol binario balanceado con las mismas llaves tendría unos treinta y un niveles.", block=False)
        self.play(FadeIn(cmp))
        self.say("Por eso los índices de muchas bases de datos, como InnoDB de MySQL, usan árboles B más.")
        self.clear()

    def s8_close(self):
        self.sec("En resumen")
        pts = VGroup(
            Text("1. Muchas llaves por nodo: árbol bajo y ancho", font_size=26),
            Text("2. Internos guían, las hojas guardan todo", font_size=26),
            Text("3. Hojas enlazadas: rangos eficientes", font_size=26),
            Text("4. Divisiones que crecen por la raíz", font_size=26),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to(UP * 0.4)
        self.say("Resumamos. El árbol B más guarda muchas llaves por nodo, así que es bajo y ancho.", block=False)
        self.play(FadeIn(pts[0]))
        self.say("Los nodos internos solo guían, y las hojas guardan todas las llaves con sus datos.", block=False)
        self.play(FadeIn(pts[1]))
        self.say("Las hojas enlazadas permiten recorrer rangos sin volver a subir.", block=False)
        self.play(FadeIn(pts[2]))
        self.say("Y al insertar, los nodos llenos se dividen y el árbol crece por la raíz, siempre balanceado.", block=False)
        self.play(FadeIn(pts[3]))
        self.say("En el próximo video veremos las colas de prioridad y los montículos, otra forma de organizar datos en un árbol.")
        self.clear()
        self.wait(1)
