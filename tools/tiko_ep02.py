# Small But Brave, Ep 2: "Tiko vs the Hungry Giant Bear". exec'd by tiko3d.py after tiko_ep01.py (shares hz, cam, OFF, HC...).
def jar(loc, s=1.0, parent=None):
    e = empty(loc, parent)
    cyl((0, 0, .2 * s), .16 * s, .4 * s, (1, .62, .05), parent=e, verts=14)
    cyl((0, 0, .43 * s), .17 * s, .06 * s, (.95, .95, .92), parent=e, verts=14)
    return e

def bee_obj(loc):
    b = empty(loc)
    sphere((0, 0, 0), (.09, .12, .08), (1, .8, .05), b, seg=10, emit=.2)
    sphere((0, 0, 0), (.095, .03, .085), BLK, b, seg=8)
    for sx in (-1, 1): sphere((sx * .08, .02, .08), (.07, .035, .015), (.9, .95, 1), b, seg=6)
    return b

def ep_bear():
    here = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])))
    sj = json.load(open(os.path.join(here, "episodes", "sbb02-bear", "script.json")))
    tm = json.load(open(os.path.join(OUT, "timing.json"))); L = tm["lines"]; END = tm["duration"] + 1.5
    ids = [l["id"] for l in sj["lines"]]; who = {l["id"]: l.get("who") for l in sj["lines"]}
    st = {k: L[i]["start"] for i, k in enumerate(ids)}; en = {k: L[i]["end"] for i, k in enumerate(ids)}
    nx = {k: (L[i + 1]["start"] if i + 1 < len(L) else END) for i, k in enumerate(ids)}; st["hook"] = 0

    # ---------------- world: sunny festival, dark forest shots get a night-blue sky
    bg = world((.35, .65, 1), 1.0); sun, fill = lights(3.2, 300)
    SUNNY, DARK = ((.35, .65, 1), 1.0, 3.2), ((.06, .07, .16), .55, .7)
    def weather(t, w):
        bg.inputs["Color"].default_value = (*w[0], 1); bg.inputs["Color"].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t))
    def span(a, b, w, base=SUNNY):
        weather(a - 1 / FPS, base); weather(a, w); weather(b - 1 / FPS, w); weather(b, base)
    weather(0, DARK); weather(st["title"] - 1 / FPS, DARK); weather(st["title"], SUNNY)
    span(st["snap_run"], st["chase_line"], DARK); span(st["home"], st["party"], DARK)

    # ---------------- sets
    forest(avoid=lambda x, y: (x - HC[0]) ** 2 + (y - HC[1]) ** 2 < (HR + 1.5) ** 2 or (abs(x) < 9 and y < 11) or (-14 < x < -6 and 8 < y < 16))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(*HC, 0)); hill = bpy.context.object
    hill.scale = (HR, HR, HH); assign(hill, mat((.24, .58, .16), .85))
    for p in hill.data.polygons: p.use_smooth = True
    tiko_house(-4.5, 6.8)
    den = empty((5.2, 4.6, 0)); sphere((0, 0, 0), (1.5, 1.4, 1.1), (.55, .3, .12), den, seg=20, rough=.9)
    sphere((0, -1.15, .35), (.45, .2, .5), (.05, .03, .02), den, seg=14)
    # festival: table, jars, bunting
    TB = (0, 2.6)
    cube((TB[0], TB[1], .55), (1.6, .55, .05), (.75, .5, .28));
    for sx in (-1, 1):
        for sy in (-1, 1): cyl((TB[0] + sx * 1.4, TB[1] + sy * .4, .27), .05, .54, (.5, .3, .15), verts=8)
    jars = [jar((TB[0] - 1.25 + i * .36, TB[1] + (.15 if i % 2 else -.15), .6)) for i in range(8)]
    big = jar((TB[0] + 1.35, TB[1] - .05, .6), 1.6)
    for x0, x1 in ((-6, -2), (-2, 2), (2, 6)):
        for x in (x0, x1): cyl((x, 4.2, 1.4), .05, 2.8, (.5, .3, .15), verts=8)
        for k in range(9):
            u = k / 8; x = x0 + (x1 - x0) * u; z = 2.7 - .45 * math.sin(math.pi * u)
            c = [(1, .2, .2), (1, .85, .1), (.2, .6, 1), (.3, .85, .3)][k % 4]
            cone((x, 4.2, z - .12), .14, 0, .28, c, rot=(math.radians(180), 0, 0), verts=3)
    hide_bush = empty((3.6, 5.6, 0))
    for d, r in [((0, 0, .9), 1.4), ((1.1, .2, .7), 1.1), ((-1.0, .3, .7), 1.1), ((.2, .4, 1.8), 1.0)]:
        sphere(d, (r, r * .85, r * .9), (.13, .45, .12), hide_bush, seg=16, rough=.9)
    # hollow tree with the bee hive (left of the hill)
    HT = (-9.5, 12.0)
    ht = empty((HT[0], HT[1], 0)); cyl((0, 0, 2.2), 1.0, 4.4, (.36, .22, .1), parent=ht, verts=18)
    for dx, dz, r in [(0, 5.2, 2.2), (-1.4, 4.6, 1.5), (1.5, 4.7, 1.6)]: sphere((dx, 0, dz), (r, r, r * .85), (.15, .45, .13), ht, seg=14, rough=.85)
    sphere((0, -.92, 1.9), (.45, .15, .55), (.04, .02, .01), ht, seg=14)
    sphere((.4, -.7, 3.4), (.35, .3, .45), (.95, .7, .2), ht, seg=14)   # a hive bump peeking out
    # dark side of the forest (x = 60): dark trees, glowing mushrooms, Grumble's cave
    DX = 60
    bpy.ops.mesh.primitive_plane_add(size=60, location=(DX, 10, .01)); assign(bpy.context.object, mat((.08, .2, .08), .9))
    random.seed(31)
    for i in range(34):
        x, y = DX + random.uniform(-22, 22), random.uniform(-2, 30)
        if abs(x - DX) < 5 and y < 14: continue
        tree(x, y, random.uniform(1.1, 1.8), (.04, .16 + random.random() * .06, .07))
    for i in range(18):
        x, y = DX + random.uniform(-7, 7), random.uniform(-1, 13)
        m_ = empty((x, y, 0)); cyl((0, 0, .12), .04, .24, (.9, .9, .8), parent=m_, verts=8)
        sphere((0, 0, .26), (.14, .14, .08), (.3, .9, 1) if i % 2 else (.8, .4, 1), m_, seg=10, emit=2.5)
    cave = empty((DX, 12, 0)); sphere((0, 0, 0), (4.5, 3.5, 3.2), (.25, .24, .26), cave, seg=20, rough=.95)
    sphere((0, -3.2, .9), (1.6, .5, 1.6), (0, 0, 0), cave, seg=16)
    # next-episode teaser: a giant city skyline far away (x = 100)
    city = empty((100, 30, 0)); random.seed(4)
    for i in range(16):
        h_ = random.uniform(4, 14); x = -16 + i * 2.1
        cube((x, random.uniform(-2, 2), h_ / 2), (.9, .9, h_ / 2), (.35, .38, .48), city, bevel=0)
        for k in range(int(h_ / 1.4)):
            cube((x, -.95, 1 + k * 1.3), (.6, .02, .25), (1, .85, .45) if (i + k) % 3 else (.2, .22, .3), city, bevel=0)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(100, 10, 0)); assign(bpy.context.object, mat((.3, .32, .35), .8))

    # ---------------- cast
    T = Tiko((-1, .8, 0), .9); B = Bo((1.8, 2.0, 0), 1.0); S = Snap((6.5, .8, 0), .95); G = Grumble((DX, 12, -6), 2.0)
    C = {"tiko": T, "bo": B, "snap": S, "grumble": G}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def stomp(ch, t0, t1, every=.55):
        k = t0
        while k < t1: sfx(k, "stomp"); k += every
    # hook: Grumble rises out of the dark
    tele(G, 0, DX, 6, 0); cam(0, (DX + .5, -3.5, 1.0), (DX, 6, 5.0), 28, loc2=(DX + .3, -2.5, .8), t2=nx["hook"])
    G.walk(.5, DX, 3.5, 4.5, rz=0, bounce=.15, steps_per_s=2); stomp(G, .5, 5.0, .5); G.look(5.2, -12, 0); sfx(5.6, "roar")
    for p_ in G.pupils: ks(p_, 0, (1, 1, .7))
    # title
    t1 = text("SMALL BUT BRAVE", (100, 0, 3.6), 1.7, (1, .18, .08), emit=.35)
    t2 = text("Episode 2:  The Hungry Giant Bear", (100, 0, 1.6), .7, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .2, pop=.4); show(t2, st["title"] + .9, pop=.4); sfx(st["title"] + .2, "boing")
    cam(st["title"], (100, -12, 2.8), (100, 0, 2.7), 35, loc2=(100, -10.5, 2.8), t2=nx["title"])
    tele(G, st["title"], DX, 14, 0, z=-8)
    # festival morning
    a = st["morning"]; cam(a, (0, -9.5, 2.8), (0, 3, 1.2), 30, loc2=(0, -7.5, 2.3), t2=nx["morning"])
    tele(T, a, -4.5, 5.2, 0); T.walk(a + .5, -1, 1.2, 3.5); T.at(a + 4.2, rz=0); T.hop(a + 4.4)
    tele(B, a, 4, 1.6, -90); B.walk(a + .3, 1.6, 1.6, 3.0); B.at(a + 3.5, rz=-20)
    a = st["bo_jars"]; cam(a, (2.4, -1.6, 2.4), None, 36, follow=B, fz=2.3)
    hj = jar((0, -.2, -.95), 1.0, B.arms[0]); ks(hj, 0, 0); ks(hj, a, 1); ks(hj, nx["bo_jars"] + 2, 1); ks(hj, nx["bo_jars"] + 2.1, 0)
    kr(B.arms[0], a, (-80, 0, -10)); kr(B.head, a + .5, (12, 10, 0)); kr(B.head, a + 2.5, (-5, -10, 0)); kr(B.head, nx["bo_jars"], (0, 0, 0))
    kr(B.arms[0], nx["bo_jars"] + 1.5, (0, 0, -10))
    a = st["tiko_laugh"]; cam(a, (-1.2, -1.5, .8), None, 38, follow=T, fz=.85); T.at(a, rz=25)
    for i in range(5): T.lean(a + i * .2, 10 if i % 2 else 0, 0)
    T.hop(a + .3, .3, .35)
    a = st["snap_plan"]; tele(S, a, 5.0, 3.0, -60); cam(a, (7.5, -.5, 1.4), (5, 3, 1.1), 32, loc2=(7, 0, 1.4), t2=nx["snap_plan"]); S.swish(a, nx["snap_plan"])
    for A in S.arms: kr(A, a + .5, (-50, 0, A["side"] * 45))
    a = st["snap_sneak"]; cam(a, (6.0, 1.4, 1.5), None, 40, follow=S, fz=1.35)
    for p_ in S.pupils: ks(p_, a, (1, 1, .55))
    kr(S.head, a + .3, (5, -12, 0)); S.lean(a, -6, 0)
    for i in range(6):
        for A in S.arms: kr(A, a + .4 + i * .3, (-50, 0, A["side"] * (35 if i % 2 else 50)))
    a = st["snap_steal"]; cam(a, (1.5, -4.5, 1.2), (1.5, 2.6, .8), 30)
    tele(S, a, 4.2, 2.2, 90); S.squash(a, .8); S.walk(a + .1, 2.0, 2.2, 1.2, steps_per_s=6, bounce=.03)
    sj_ = jar((0, -.15, -.5), 1.4, S.arms[1]); ks(sj_, 0, 0); ks(sj_, a + 1.4, 0); ks(sj_, a + 1.45, 1); ks(big, a + 1.4, 1); ks(big, a + 1.45, 0)
    S.squash(a + 1.5, 1); S.walk(a + 1.6, 8, 1.0, 1.2, steps_per_s=7); sfx(a + 1.45, "whoosh")
    for p_ in S.pupils: ks(p_, a + 2.5, 1)
    ks(big, st["party"], 0); ks(big, st["party"] + .05, 1); ks(sj_, st["party"], 0)
    # dark forest
    a = st["snap_run"]; tele(S, a, DX + 8, 3, -90); cam(a, (DX + 2, -3, 1.4), (DX + 3, 3, 1.0), 28)
    S.walk(a + .2, DX + 1, 4.5, 3.0, steps_per_s=7); S.at(a + 3.4, rz=0)
    a = st["roar"]; cam(a, (DX + 1, 1, 1.3), (DX, 9, 2.5), 26); G.at(a, DX, 9.2, -5, 0)
    G.at(a + 1.5, DX, 9.2, 0); sfx(a + .5, "roar"); S.shake(a + .5, 1.5, 8)
    a = st["grumble_in"]; cam(a, (DX + 2.5, 1.5, .6), (DX, 9, 4.5), 24, loc2=(DX + 2.8, 1, .5), t2=nx["grumble_in"])
    G.walk(a + .5, DX, 7, 3.5, rz=0, steps_per_s=2, bounce=.1); stomp(G, a + .5, a + 4)
    a = st["grumble_talk"]; cam(a, (DX + .8, 1.5, 4.6), None, 32, follow=G, fz=2.4)
    for i in range(6): kr(G.head, a + i * .35, (-15 if i % 2 else -5, 0, 0))
    G.lean(a + 2, -10, 0)
    a = st["snap_scared"]; cam(a, (DX + .5, 3.0, 1.2), None, 38, follow=S, fz=1.3); S.at(a, DX + 1, 4.5, 0, 180)
    S.arms_up(a + .2); S.shake(a + .2, 1.5, 6)
    for p_ in S.pupils: ks(p_, a, 1.4)
    S.at(a + 2.6, rz=-90); S.walk(a + 2.7, DX + 9, 4.5, .8, steps_per_s=8)
    a = st["chase"]; cam(a, (DX + 2, -6, 1.5), (DX + 2, 4, 1.8), 24, loc2=(DX - 4, -6, 1.6), tgt2=(DX - 5, 4, 1.8), t2=nx["chase"])
    tele(S, a, DX + 6, 3, 90); S.walk(a, DX - 12, 3, 3.0, steps_per_s=8); tele(G, a, DX + 12, 5, 90)
    G.walk(a + .4, DX - 4, 5, 2.6, steps_per_s=3, bounce=.15); stomp(G, a + .4, a + 3)
    for A in S.arms: kr(A, a + .2, (0, 0, A["side"] * 150))
    S.arms_up(nx["chase"], False)
    # back at the festival
    a = st["chase_line"]; tele(S, a, 10, 2, 90); tele(G, a, 20, 4, 90); cam(a, (-3, -8, 2.5), (2, 2, 1.5), 28, loc2=(-2, -8, 2.5), t2=nx["chase_line"])
    S.walk(a + .2, -3, 1.0, 2.6, steps_per_s=8); G.walk(a + .5, 3.4, 3.3, 4.6, steps_per_s=2, bounce=.15); stomp(G, a + .5, a + 5.1)
    tele(T, a, -1, .8, 0); tele(B, a, 1.8, 1.6, 0)
    a = st["grumble_arrive"]; G.at(a, 3.4, 3.3, 0, 0); cam(a, (1, -3.5, .6), (2.8, 3.5, 4.2), 24)
    G.arms_up(a + .3); G.arms_up(nx["grumble_arrive"] - .2, False); sfx(a + .3, "roar")
    for A in G.arms: pass
    a = st["bo_hide"]; tele(B, a, 3.6, 6.9, 0, z=-.9); cam(a, (3.0, 1.5, 2.2), (3.6, 6.4, 1.8), 30)
    kr(B.head, a + .3, (0, 0, -15)); kr(B.head, a + 2, (0, 0, 15)); kr(B.head, nx["bo_hide"], (0, 0, 0))
    a = st["snap_hide"]; tele(S, a, -3.0, 6.0, 0); cam(a, (-2.0, 3.6, 1.4), None, 38, follow=S, fz=1.3); S.shake(a + .5, 2.0, 4)
    kr(S.tail, a, (-30, 0, 0))
    a = st["tiko_step"]; tele(T, a, -2, 0, 0); cam(a, (-5, -4, .5), (1, 3, 2.5), 22)
    T.walk(a + .3, .8, .9, 2.4); T.at(a + 2.8, rz=180 - 20); G.at(a, 3.4, 3.3, 0, -150); G.look(a + 2.5, -20, 0)
    a = st["tiko_brave"]; cam(a, (1.0, -1.2, .5), None, 34, follow=T, fz=1.0)
    T.at(a, .8, .9, 0, 150); T.look(a, -25, 0)
    for A in T.arms: kr(A, a + .3, (0, 0, A["side"] * 40))
    T.hop(a + 2.0, .3)
    a = st["grumble_laugh"]; G.at(a, 3.4, 3.3, 0, -150); cam(a, (1.6, .6, 5.2), None, 30, follow=G, fz=2.3)
    for i in range(10): G.lean(a + .2 + i * .25, 18 if i % 2 else 8, 0)
    G.lean(nx["grumble_laugh"], 0, 0); kr(G.head, a, (-15, 0, 0))
    a = st["tiko_think"]; cam(a, (.3, -1.3, .7), None, 36, follow=T, fz=.95); T.at(a, rz=-10); T.look(a + .5, 0, 0, 10)
    kr(T.arms[1], a + .5, (-60, 0, 30)); T.look(a + 3, 15, -30); kr(T.arms[1], nx["tiko_think"], (0, 0, 10))
    a = st["tiko_idea"]; cam(a, (.4, -1.2, .6), None, 36, follow=T, fz=.95); T.at(a, rz=150); T.arms_up(a + .2); T.hop(a + .3, .45)
    T.arms_up(nx["tiko_idea"], False)
    a = st["grumble_bet"]; cam(a, (1.6, .6, 5.2), None, 30, follow=G, fz=2.3); kr(G.head, a + .3, (10, 12, 0)); G.lean(a, 12, 0); G.lean(nx["grumble_bet"], 0, 0)
    # the secret plan (behind Tiko's house)
    a = st["trick_plan"]; tele(T, a, -4.0, 8.6, 180); tele(B, a, -3.0, 9.3, 150); tele(S, a, -5.0, 9.4, -150)
    cam(a, (-4, 12.5, 1.6), (-4, 8.9, .9), 32, loc2=(-4, 12, 1.4), t2=nx["trick_plan"])
    for ch in (B, S): ch.lean(a, 14, 0)
    kr(T.arms[0], a + 1, (0, 0, -90)); kr(T.arms[0], a + 2.5, (0, 0, -10))
    a = st["snap_help"]; cam(a, (-5.4, 11.5, 1.4), None, 38, follow=S, fz=1.3); S.lean(a, 0, 0); B.lean(a, 0, 0)
    for p_ in S.pupils: ks(p_, a, 1.15)
    S.arms_up(a + 2.6); S.hop(a + 2.6, .4)
    # the race to the hollow tree
    a = st["race"]; tele(T, a, .8, .9, 180); tele(G, a, 3.4, 3.3, 180); S.arms_up(a, False); tele(S, a, 6.5, 30, 0); tele(B, a, 3.6, 30, 0)
    cam(a, (9, 2, 4.5), (0, 8, 2), 26, loc2=(8, 5, 6), tgt2=(-2, 12, 3), t2=nx["race"])
    pathT = [(0, 5), (-.6, 9), (-1.5, 12.5)]; t_ = a + .1
    for (x, y) in pathT: t_ = T.walk(t_, x, y, 1.0, z1=hz(x, y), steps_per_s=8, bounce=.12)
    pathG = [(2, 6), (0, 9.5)]; t_ = a + .6
    for (x, y) in pathG: t_ = G.walk(t_, x, y, 1.2, z1=hz(x, y), steps_per_s=3, bounce=.15)
    stomp(G, a + .6, a + 3)
    a = st["race_line"]; cam(a, (-2, 4, 3.5), (-6, 11, 1.5), 26, loc2=(-4, 5, 3.0), tgt2=(-9, 11, 1.5), t2=nx["race_line"])
    pathT = [(-3, 13.5), (-5.5, 12.5), (-8, 10.5)]; t_ = a + .1
    for (x, y) in pathT: t_ = T.walk(t_, x, y, 1.5, z1=hz(x, y), steps_per_s=8, bounce=.12)
    pathG = [(-2, 12), (-4.5, 12), (-7.5, 9.2)]; t_ = a + 1.0
    for (x, y) in pathG: t_ = G.walk(t_, x, y, 1.6, z1=hz(x, y), steps_per_s=3, bounce=.15)
    stomp(G, a + 1, a + 5.8)
    a = st["tree"]; tele(T, a, -8.2, 10.5, -30); tele(G, a, -10.6, 8.6, -20)
    cam(a, (-6.5, 6.2, 1.6), (-9.2, 10.8, 1.6), 28)
    kr(T.arms[0], a + .3, (0, 0, -120)); kr(T.arms[0], nx["tree"], (0, 0, -10)); T.hop(a + 2.4, .3)
    G.walk(a + 1.6, -9.5, 9.6, 1.0, rz=0, steps_per_s=2); G.lean(a + 2.8, -8, 0); kr(G.head, a + 2.8, (-10, 0, 0))
    # bees!
    a = st["bees"]; cam(a, (-7.2, 5.0, 2.6), (-9.5, 10.5, 3.2), 26)
    random.seed(77); bees = []
    hole = Vector((HT[0], HT[1] - 1.0, 1.9))
    for i in range(36):
        b = bee_obj(tuple(hole)); bees.append(b)
        ks(b, 0, 0); ks(b, a + i * .04, 0); ks(b, a + i * .04 + .1, 1)
        kl(b, a + i * .04, tuple(hole))
    G.hop(a + .8, 1.2, .5); G.arms_up(a + .8); sfx(a + .1, "buzz"); sfx(a + 1.5, "buzz")
    for p_ in G.pupils: ks(p_, a + .8, 1.5)
    def head_pos(t):
        return Vector(G.root.location)
    # bees swarm around Grumble's head, then chase him away to the left
    gp = Vector((-9.5, 9.6, 0))
    for i, b in enumerate(bees):
        ang = i * 2.4; r = 1.0 + (i % 5) * .3
        for k in range(10):
            tk = a + .5 + k * .6 + (i % 4) * .05
            kl(b, tk, (gp.x + r * math.cos(ang + k * 1.3), gp.y - .5 + r * math.sin(ang + k * 1.3) * .6, 5.6 + .5 * math.sin(i + k)))
    a = st["bees_line"]; cam(a, (-8.2, 5.5, 5.0), (-9.5, 9.6, 5.0), 30)
    G.shake(a + .5, 4.5, 10)
    a = st["grumble_run"]; cam(a, (-8.5, 4.0, 4.6), (-9.5, 9.6, 4.6), 30)
    G.shake(a + .2, 2.5, 12)
    a = st["run_away"]; cam(a, (-6, 2, 4.5), (-20, 10, 2), 24)
    G.walk(a + .1, -34, 12, 3.2, steps_per_s=4, bounce=.3); stomp(G, a + .1, a + 3.2, .3)
    for i, b in enumerate(bees):
        kl(b, a + .4 + (i % 6) * .1, (-34 + (i % 6) * .8, 12 + (i % 5) * .4, 5.5 + (i % 3) * .4))
        ks(b, a + 3.2, 1); ks(b, a + 3.3, 0)
    T.at(a, rz=-90); T.look(a + 1, 0, 0); T.arms_up(a + 1.5); T.hop(a + 1.6, .4)
    a = st["home"]; tele(G, a, DX + 8, 6, -45); cam(a, (DX + 6, -3, 2.0), (DX + 1, 9, 2.5), 26)
    G.walk(a + .2, DX, 9.0, 2.5, steps_per_s=4, bounce=.25); G.at(a + 3.0, DX, 9.6, -6); sfx(a + 3, "bonk")
    for A in G.arms: kr(A, a + .3, (0, 0, A["side"] * 150))
    # party
    a = st["party"]; cam(a, (0, -8.5, 2.6), (0, 3, 1.2), 30, loc2=(0, -6.8, 2.2), t2=nx["party"])
    tele(T, a, -1, .8, 0); tele(B, a, 1.9, 1.5, -15, z=0); tele(S, a, -2.6, 1.1, 20); S.arms_up(a, False); kr(S.tail, a, (0, 0, 0))
    ks(sj_, a, 0)
    sj2 = jar((0, -.25, -.5), 1.4, S.arms[1]); ks(sj2, 0, 0); ks(sj2, a + 1.5, 0); ks(sj2, a + 1.6, 1); ks(sj2, nx["snap_sorry"], 1); ks(sj2, nx["snap_sorry"] + .1, 0)
    a = st["snap_sorry"]; cam(a, (-2.6, -1.2, 1.35), None, 38, follow=S, fz=1.3); kr(S.arms[1], a + .2, (-80, 0, 10)); kr(S.head, a + .4, (10, 8, 0))
    kr(S.arms[1], nx["snap_sorry"], (0, 0, 10)); kr(S.head, nx["snap_sorry"], (0, 0, 0))
    a = st["bo_cheer"]; cam(a, (.6, -3.6, 1.8), (.6, 1.2, 1.7), 30)
    T.at(a, -1, .8, 0); T.at(a + .5, 1.2, 1.0, 2.2); T.arms_up(a + .6)
    for A in B.arms: kr(A, a + .4, (0, 0, A["side"] * 140))
    for A in B.arms: kr(A, nx["bo_cheer"], (0, 0, A["side"] * 10))
    T.at(nx["bo_cheer"], 1.2, 1.0, 2.2); T.at(nx["bo_cheer"] + .4, -.3, .9, 0); T.arms_up(nx["bo_cheer"], False)
    a = st["moral"]; cam(a, (0, -2.5, 1.5), (.2, 2, 1.2), 28, loc2=(0, -7, 2.6), t2=nx["moral"])
    for ch in (T, B, S): ch.arms_up(a + 1.5); ch.hop(a + 1.5, .35)
    for ch in (T, B, S): ch.arms_up(nx["moral"] - .2, False)
    a = st["bee_gag"]; lb = bee_obj((4, -1, 2.6)); ks(lb, 0, 0); ks(lb, a - .3, 0); ks(lb, a - .2, 1)
    for i in range(10): kl(lb, a - .2 + i * .25, (3.6 - i * .17, -.2 + i * .1, 2.5 + .15 * math.sin(i * 2)))
    sfx(a - .2, "buzz"); cam(a, (2.2, -1.4, 2.4), (1.9, 1.5, 2.4), 30)
    for p_ in B.pupils: ks(p_, a + .5, 1.5)
    B.arms_up(a + 1.8); B.hop(a + 1.8, .5)
    a = st["tease"]; tele(T, a, 100, 18, 180, z=0); cam(a, (100, 14, 1.1), (100, 22, 4), 26, loc2=(100, 15.5, 1.1), t2=nx["tease"])
    T.look(a + .5, 25, 0); weather(a - 1 / FPS, SUNNY); weather(a, ((.95, .55, .35), .9, 2.0))
    mood(0, "storm"); mood(st["title"], "theme"); mood(st["morning"], "happy"); mood(st["snap_plan"], "sneaky"); mood(st["snap_run"], "tense")
    mood(st["chase"], "action"); mood(st["tiko_step"], "tense"); mood(st["tiko_think"], "hope"); mood(st["race"], "action")
    mood(st["bees"], "funny"); mood(st["home"], "funny"); mood(st["party"], "triumph"); mood(st["bee_gag"], "funny"); mood(st["tease"], "hope")
    CUES["rain"] = []
    finish(END, "sbb02-bear")
