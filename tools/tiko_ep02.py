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
    forest(avoid=lambda x, y: (x - HC[0]) ** 2 + (y - HC[1]) ** 2 < (HR + 1.5) ** 2 or (abs(x) < 9 and y < 11) or (-14 < x < -6 and 8 < y < 16) or (-16 < x < -3 and -1 < y < 11))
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
    jar0 = [tuple(j.location) for j in jars]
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
    # gag props
    bm = empty((DX - 2.2, 4.5, 0)); cyl((0, 0, .25), .12, .5, (.9, .9, .8), parent=bm, verts=10)      # bouncy mushroom
    sphere((0, 0, .55), (.55, .55, .25), (1, .35, .8), bm, seg=16, emit=2.0)
    TT = (DX + 3.5, 1.0); cyl((TT[0], TT[1], 1.8), .32, 3.6, (.2, .12, .06), verts=12)                 # thin hiding tree
    sphere((TT[0], TT[1], 4.0), (1.2, 1.2, 1.0), (.05, .2, .08), seg=12, rough=.9)
    ROCK = (-9.5, 6.0); sphere((ROCK[0], ROCK[1], .15), (.45, .38, .3), (.5, .5, .52), seg=12, rough=.9)
    PD = (-37, 12); cyl((PD[0], PD[1], .02), 3.2, .06, (.2, .5, .95), verts=32)                # pond
    for k in range(6): sphere((PD[0] + 3.0 * math.cos(k), PD[1] + 3.0 * math.sin(k), .05), (.4, .4, .08), (.2, .6, .2), seg=8)

    # ---------------- cast
    T = Tiko((-1, .8, 0), .9); B = Bo((1.8, 2.0, 0), 1.0); S = Snap((6.5, .8, 0), .95); G = Grumble((DX, 12, -6), 2.0)
    C = {"tiko": T, "bo": B, "snap": S, "grumble": G}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in (T, B, S, G): ch.face(0, "neutral")
    G.face(0, "angry")
    def splash(t, x, y, n=10, big=1.0, z=.1):
        sfx(t, "splash")
        for i in range(n):
            d = sphere((x, y, z), (.09 * big, .09 * big, .12 * big), (.75, .88, 1), seg=6, rough=.1); S0 = tuple(d.scale)
            ang = i * 2 * math.pi / n; r = (.8 + .4 * (i % 3)) * big
            ks(d, 0, 0); ks(d, t - .02, 0); ks(d, t, S0); kl(d, t, (x, y, z))
            kl(d, t + .3, (x + r * .6 * math.cos(ang), y + r * .6 * math.sin(ang), z + (1.0 + .3 * (i % 2)) * big))
            kl(d, t + .6, (x + r * math.cos(ang), y + r * math.sin(ang), z)); ks(d, t + .5, tuple(v * .8 for v in S0)); ks(d, t + .62, 0)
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
    T.hop(a + .3, .3, .35); T.face(a, "laugh"); B.face(a + .2, "happy"); T.face(nx["tiko_laugh"] - .2, "happy")
    # balancing contest
    a = st["games"]; cam(a, (.3, -5.2, 1.7), (.4, 1.4, 1.2), 30, loc2=(.3, -4.6, 1.8), t2=nx["topple"])
    tele(T, a, -1, .8, 10); tele(B, a, 1.7, 1.4, -10); B.face(a, "determined"); T.face(a, "happy")
    tj = jar((0, 0, 1.38), .8, T.rig); ks(tj, 0, 0); ks(tj, a + .3, 0); ks(tj, a + .45, 1)
    for i in range(3): T.hop(a + .8 + i * .9, .35, .45)
    for A in T.arms: kr(A, a + .6, (0, 0, A["side"] * 80))
    bjs = [jar((0, 0, 2.75 + i * .46), 1.0, B.rig) for i in range(3)]
    for i, j_ in enumerate(bjs): ks(j_, 0, 0); ks(j_, a + 1.0 + i * .4, 0); ks(j_, a + 1.15 + i * .4, 1)
    for A in B.arms: kr(A, a + 1.0, (0, 0, A["side"] * 70))
    a = st["bo_games"]; T.arms_up(a, False); T.face(a, "happy")
    k = a + .3; i = 0
    while k < nx["bo_games"]:
        B.lean(k, 0, (5 + 3 * i) * (1 if i % 2 else -1)); k += .45 - min(.25, i * .03); i += 1
    B.face(nx["bo_games"] - 1.6, "shock"); T.face(nx["bo_games"] - 1.2, "shock")
    a = st["topple"]; B.lean(a, 0, 28); B.lean(a + .6, 0, 0); B.squash(a + .7, .82); B.squash(a + .9, 1); B.face(a + .8, "sad")
    for i, j_ in enumerate(bjs):
        ks(j_, a, 1); ks(j_, a + .05, 0)
        fj = jar((B.root.location.x, B.root.location.y, 3), 1.0); ks(fj, 0, 0); ks(fj, a, 0); ks(fj, a + .05, 1)
        end_ = ((2.8, 1.0, 0), (.9, .7, 0), (1.7, 1.4, 2.55))[i]
        kl(fj, a + .05, (1.7 + .3 * i, 1.4, 3.0 + .4 * i)); kl(fj, a + .45, (end_[0], end_[1], end_[2] + .9)); kl(fj, a + .75 + .15 * i, end_)
        kr(fj, a + .05, (0, 0, 0)); kr(fj, a + .75 + .15 * i, (0, 180 if i == 2 else 90, 0)); sfx(a + .75 + .15 * i, "bonk")
        ks(fj, nx["bo_stuck"], 1); ks(fj, nx["bo_stuck"] + .05, 0)
    B.arms_up(a + .9, False); T.face(a + .9, "laugh"); T.lean(a + 1.0, 12, 0); T.lean(a + 1.4, 4, 0); T.lean(a + 1.8, 12, 0)
    ks(tj, a + 1.0, 1); ks(tj, a + 1.05, 0); B.face(nx["topple"] - .3, "laugh")
    # Bo sneaks some honey
    a = st["bo_sneak"]; cam(a, (.2, 3.9, 1.7), (1.4, 1.7, 1.5), 22); T.lean(a, 0, 0)
    tele(B, a, 1.6, 1.8, 160); tele(T, a, -.6, .9, -100); T.face(a, "happy"); T.look(a + .3, 10, 0)
    B.face(a + .2, "smirk"); B.look(a + .4, 0, 20); kr(B.arms[0], a + .9, (-70, 0, -30))
    sh = jar((0, -.1, -.85), .9, B.arms[0]); ks(sh, 0, 0); ks(sh, a + 1.3, 0); ks(sh, a + 1.35, 1)
    kr(B.arms[0], a + 1.8, (-120, 0, -10)); B.look(a + 1.8, 20, 0); B.face(a + 1.9, "happy")
    T.at(a + 3.0, rz=-100); T.at(a + 3.3, rz=40); T.face(a + 3.3, "smirk"); B.at(a + 3.3, rz=160); B.at(a + 3.6, rz=-68)
    kr(B.arms[0], a + 3.35, (40, 0, -10)); B.look(a + 3.4, 0, 0); B.face(a + 3.45, "shock"); B.face(a + 3.9, "happy")
    a = st["bo_caught"]; cam(a, (.5, -.7, 2.3), None, 36, follow=B, fz=2.2); B.eyes_to(a + .3, .02, .03); T.face(a, "smirk")
    a = st["bo_stuck"]; cam(a, (3.0, -4.6, 2.3), (3.0, 2.0, 1.6), 30); tele(S, a, 4.4, 2.4, -40); S.face(a, "smirk")
    T.at(a, rz=30); B.face(a, "determined"); B.at(a, rz=-68); B.at(a + .3, rz=-60)
    for i in range(6): kr(B.arms[0], a + .2 + i * .22, (-90 if i % 2 else -40, 0, -10))
    ks(sh, a + 1.5, 1); ks(sh, a + 1.55, 0); sfx(a + 1.55, "whoosh")
    fl = jar((2.1, 1.3, 1.9), .9); ks(fl, 0, 0); ks(fl, a + 1.5, 0); ks(fl, a + 1.55, 1)
    kl(fl, a + 1.55, (2.1, 1.3, 1.9)); kl(fl, a + 1.95, (3.4, 1.9, 3.6)); kl(fl, a + 2.3, (4.4, 2.4, 2.3))
    kr(fl, a + 1.55, (0, 0, 0)); kr(fl, a + 2.3, (180, 0, 0)); sfx(a + 2.3, "bonk"); S.squash(a + 2.3, .85); S.squash(a + 2.45, 1)
    S.face(a + 2.32, "shock"); S.arms_up(a + 2.4); S.shake(a + 2.5, 1.0, 5); S.face(a + 3.4, "angry")
    B.face(a + 2.4, "shock"); T.face(a + 2.5, "laugh"); B.face(a + 3.2, "laugh"); kr(B.arms[0], a + 1.8, (0, 0, -10))
    ks(fl, nx["bo_stuck"], 1); ks(fl, nx["bo_stuck"] + .05, 0)
    a = st["snap_plan"]; S.arms_up(a, False); S.face(a, "smirk"); T.face(a, "neutral"); B.face(a, "neutral"); tele(S, a, 5.0, 3.0, -60); cam(a, (7.5, -.5, 1.4), (5, 3, 1.1), 32, loc2=(7, 0, 1.4), t2=nx["snap_plan"]); S.swish(a, nx["snap_plan"])
    for A in S.arms: kr(A, a + .5, (-50, 0, A["side"] * 45))
    a = st["snap_sneak"]; cam(a, (6.0, 1.4, 1.5), None, 40, follow=S, fz=1.35)
    for p_ in S.pupils: ks(p_, a, (1, 1, .55))
    kr(S.head, a + .3, (5, -12, 0)); S.lean(a, -6, 0); S.face(a, "smirk")
    for i in range(6):
        for A in S.arms: kr(A, a + .4 + i * .3, (-50, 0, A["side"] * (35 if i % 2 else 50)))
    a = st["snap_steal"]; cam(a, (1.5, -4.5, 1.2), (1.5, 2.6, .8), 30)
    tele(S, a, 4.2, 2.2, 90); S.squash(a, .8); S.walk(a + .1, 2.0, 2.2, 1.2, steps_per_s=6, bounce=.03)
    sj_ = jar((0, -.15, -.5), 1.4, S.arms[1]); ks(sj_, 0, 0); ks(sj_, a + 1.4, 0); ks(sj_, a + 1.45, 1); ks(big, a + 1.4, 1); ks(big, a + 1.45, 0)
    S.squash(a + 1.5, 1); S.walk(a + 1.6, 8, 1.0, 1.2, steps_per_s=7); sfx(a + 1.45, "whoosh"); S.face(a + 1.45, "laugh")
    for p_ in S.pupils: ks(p_, a + 2.5, 1)
    ks(big, st["party"], 0); ks(big, st["party"] + .05, 1); ks(sj_, st["party"], 0)
    # dark forest
    a = st["snap_run"]; tele(S, a, DX + 8, 3, -90); cam(a, (DX + 2, -3, 1.4), (DX + 3, 3, 1.0), 28)
    S.walk(a + .2, DX + 1, 4.5, 3.0, steps_per_s=7); S.at(a + 3.4, rz=0); S.face(a, "happy")
    a = st["snap_mushroom"]; cam(a, (DX - 1.2, -2.2, 1.8), (DX - 2.4, 4.5, 2.0), 26); S.face(a, "happy")
    S.walk(a + .1, DX - 1.6, 4.5, .7, steps_per_s=7); S.face(a + .8, "shock"); sfx(a + .85, "boing")
    S.hop(a + .8, 2.6, .9, DX - 3.0, 4.6); sfx(a + 1.95, "boing"); S.hop(a + 2.0, .9, .5, DX - 4.2, 4.6)
    for A in S.arms[:1]: kr(A, a + .9, (0, 0, A["side"] * 150)); kr(A, a + 2.7, (0, 0, A["side"] * 10))
    S.face(a + 2.9, "smirk"); kr(bm, a + .85, (0, 0, 0)); ks(bm, a + .85, (1, 1, .6)); ks(bm, a + 1.0, (1, 1, 1.2)); ks(bm, a + 1.2, 1)
    a = st["snap_brag"]; cam(a, (DX - 3.0, 2.4, 1.4), None, 38, follow=S, fz=1.3); S.at(a, rz=-20); S.face(a, "smirk"); S.lean(a, -8, 0); S.lean(nx["snap_brag"], 0, 0)
    a = st["roar"]; tele(S, a, DX + 1, 4.5, 0); S.face(a + .5, "scared"); cam(a, (DX + 1, 1, 1.3), (DX, 9, 2.5), 26); G.at(a, DX, 9.2, -5, 0)
    G.at(a + 1.5, DX, 9.2, 0); sfx(a + .5, "roar"); S.shake(a + .5, 1.5, 8)
    a = st["grumble_in"]; cam(a, (DX + 2.5, 1.5, .6), (DX, 9, 4.5), 24, loc2=(DX + 2.8, 1, .5), t2=nx["grumble_in"])
    G.walk(a + .5, DX, 7, 3.5, rz=0, steps_per_s=2, bounce=.1); stomp(G, a + .5, a + 4)
    a = st["grumble_talk"]; cam(a, (DX + .8, 1.5, 4.6), None, 32, follow=G, fz=2.4)
    for i in range(6): kr(G.head, a + i * .35, (-15 if i % 2 else -5, 0, 0))
    G.lean(a + 2, -10, 0); G.face(a, "angry"); G.face(a + 1.5, "smirk")
    a = st["snap_scared"]; cam(a, (DX + .5, 3.0, 1.2), None, 38, follow=S, fz=1.3); S.at(a, DX + 1, 4.5, 0, 180)
    S.arms_up(a + .2); S.shake(a + .2, 1.5, 6); S.face(a, "scared"); S.face(a + 1.6, "happy"); S.face(a + 2.5, "scared")
    for p_ in S.pupils: ks(p_, a, 1.4)
    S.at(a + 2.6, rz=-90); S.walk(a + 2.7, DX + 9, 4.5, .8, steps_per_s=8)
    a = st["chase"]; cam(a, (DX + 2, -6, 1.5), (DX + 2, 4, 1.8), 24, loc2=(DX - 4, -6, 1.6), tgt2=(DX - 5, 4, 1.8), t2=nx["chase"])
    tele(S, a, DX + 6, 3, 90); S.walk(a, DX - 12, 3, 3.0, steps_per_s=8); tele(G, a, DX + 12, 5, 90)
    G.walk(a + .4, DX - 4, 5, 2.6, steps_per_s=3, bounce=.15); stomp(G, a + .4, a + 3)
    for A in S.arms: kr(A, a + .2, (0, 0, A["side"] * 150))
    S.arms_up(nx["chase"], False); G.face(a, "angry"); S.face(a, "scared")
    a = st["snap_hide_tree"]; cam(a, (DX - 1.5, -5.5, 2.2), (TT[0] + .6, 1.2, 2.0), 26)
    tele(S, a, TT[0] + .05, TT[1] + .75, -90); S.face(a, "scared"); kr(S.tail, a, (0, 0, 0))
    for i in range(8): kr(S.tail, a + .3 + i * .4, (0, 0, 25 if i % 2 else -25))
    tele(G, a, DX + 10, 1.4, -90); G.walk(a + .2, TT[0] + 2.2, .8, 2.4, steps_per_s=2, bounce=.12); stomp(G, a + .2, a + 2.6)
    G.look(a + 2.9, 20, 0); G.look(a + 3.3, 25, -20); G.look(a + 3.8, 20, 15); G.face(a + 2.9, "smirk")
    a = st["grumble_sniff"]; cam(a, (DX + 1.0, -2.8, 4.4), None, 32, follow=G, fz=2.4)
    for i in range(7): kr(G.head, a + i * .3, (25 if i % 2 else 12, 0, -20 + i * 5))
    G.face(nx["grumble_sniff"] - 1.2, "shock")
    a = st["snap_flee"]; cam(a, (DX - 2, -4.5, 1.6), None, 28, follow=S, fz=1.0)
    S.face(a, "scared"); S.hop(a + .1, .5, .3); S.walk(a + .45, DX - 10, .5, 1.6, steps_per_s=9); sfx(a + .4, "whoosh")
    for A in S.arms: kr(A, a + .5, (0, 0, A["side"] * 150))
    G.look(a + .3, 0, 60); G.arms_up(a + .5); G.face(a + .4, "angry"); sfx(a + .9, "roar"); S.arms_up(nx["snap_flee"], False)
    # back at the festival
    a = st["chase_line"]; tele(S, a, 10, 2, 90); tele(G, a, 20, 4, 90); cam(a, (-3, -8, 2.5), (2, 2, 1.5), 28, loc2=(-2, -8, 2.5), t2=nx["chase_line"])
    S.walk(a + .2, -3, 1.0, 2.6, steps_per_s=8); G.walk(a + .5, 3.4, 3.3, 4.6, steps_per_s=2, bounce=.15); stomp(G, a + .5, a + 5.1)
    tele(T, a, -1, .8, 0); tele(B, a, 1.8, 1.6, 0)
    a = st["grumble_arrive"]; G.at(a, 3.4, 3.3, 0, 0); cam(a, (1, -3.5, .6), (2.8, 3.5, 4.2), 24)
    G.arms_up(a + .3); G.arms_up(nx["grumble_arrive"] - .2, False); sfx(a + .3, "roar"); G.face(a, "angry"); G.look(a, 0, 0)
    T.face(a, "scared"); B.face(a, "scared"); S.face(a, "scared")
    a = st["grumble_eat"]; tele(G, a, 2.9, 3.6, -60); tele(B, a, 3.6, 6.9, 0, z=-.9); cam(a, (-5.6, -2.6, 3.0), (2.0, 3.0, 3.4), 24, loc2=(-5.0, -2.2, 3.2), t2=nx["grumble_eat"])
    G.face(a, "happy")
    for k, j in enumerate(reversed(jars[4:])):
        t0 = a + .3 + k * 1.05; p0 = Vector(j.location); mo = Vector((1.9, 3.0, 6.0))
        kl(j, t0, tuple(p0)); kl(j, t0 + .3, (p0.x * .5 + mo.x * .5, p0.y, 3.6)); kl(j, t0 + .55, tuple(mo))
        ks(j, t0 + .5, 1); ks(j, t0 + .58, 0); sfx(t0 + .58, "gulp"); kr(G.head, t0 + .3, (-25, 0, 0)); kr(G.head, t0 + .7, (0, 0, 0))
        ks(G.rig, t0 + .6, (1 + .07 * (k + 1), 1 + .07 * (k + 1), 1)); G.squash(t0 + .62, 1.0) if False else None
    G.face(a + 4.6, "laugh")
    a = st["bo_hide"]; tele(B, a, 3.6, 6.9, 0, z=-.9); cam(a, (4.4, 10.6, 3.0), (3.2, 5.0, 1.6), 26)
    kr(B.head, a + .3, (0, 0, -15)); kr(B.head, a + 2, (0, 0, 15)); kr(B.head, nx["bo_hide"], (0, 0, 0)); B.face(a, "scared")
    a = st["bush_gag"]; cam(a, (14.0, 0.0, 4.0), (3.4, 5.2, 2.4), 22); B.face(a, "scared")
    B.at(a + .6, z=-.9); B.at(a + .9, z=.5); B.face(a + 1.0, "happy"); B.at(a + 1.7, z=.5); B.face(a + 1.75, "shock"); B.at(a + 1.95, z=-.9)
    G.look(a + 1.5, 0, -60); G.face(a + 1.5, "smirk"); G.look(a + 2.8, 0, 0); G.face(a + 2.9, "angry")
    for i in range(6): kr(hide_bush, a + 2.0 + i * .12, (0, 4 if i % 2 else -4, 0))
    kr(hide_bush, a + 2.8, (0, 0, 0)); kr(G.arms[0], a + 2.2, (0, 0, -150)); kr(G.arms[0], a + 3.2, (0, 0, -10))
    a = st["snap_hide"]; tele(S, a, -3.0, 6.0, 0); cam(a, (-2.0, 3.6, 1.4), None, 38, follow=S, fz=1.3); S.shake(a + .5, 2.0, 4)
    kr(S.tail, a, (-30, 0, 0))
    a = st["tiko_step"]; tele(T, a, -2, 0, 0); T.face(a, "determined"); cam(a, (-5, -4, .5), (1, 3, 2.5), 22)
    T.walk(a + .3, .8, .9, 2.4); T.at(a + 2.8, rz=180 - 20); tele(G, a, 3.4, 3.3, -47); G.look(a + 2.5, -20, 0)
    a = st["tiko_brave"]; cam(a, (.6, 3.6, 1.7), None, 30, follow=T, fz=1.0)
    T.at(a, .8, .9, 0, 150); T.look(a, -25, 0)
    for A in T.arms: kr(A, a + .3, (0, 0, A["side"] * 40))
    T.hop(a + 2.0, .3); T.face(a, "determined")
    a = st["grumble_laugh"]; G.face(a, "laugh"); G.at(a, 3.4, 3.3, 0, -47); cam(a, (-.6, -1.0, 5.0), None, 30, follow=G, fz=2.3)
    for i in range(10): G.lean(a + .2 + i * .25, 18 if i % 2 else 8, 0)
    G.lean(nx["grumble_laugh"], 0, 0); kr(G.head, a, (-15, 0, 0))
    a = st["tiko_roll"]; cam(a, (-2.6, -4.4, 1.7), (.6, 1.6, 1.3), 28); G.lean(a, -12, 0); G.face(a, "laugh"); sfx(a + .2, "whoosh")
    T.face(a + .2, "shock"); T.at(a + .2, .8, .9, 0, 150)
    for i in range(1, 4): kr(T.root, a + .2 + i * .35, (360 * i, 0, 150)); T.at(a + .2 + i * .35, .8 - .55 * i, .9 - .45 * i, 0)
    T.face(a + 1.6, "sad"); T.lean(a + 1.6, 0, 10); T.lean(a + 1.9, 0, -10); T.lean(a + 2.2, 0, 0); G.lean(a + 1.4, 0, 0)
    kr(T.root, nx["tiko_roll"] - 1 / FPS, (1080, 0, 150)); kr(T.root, nx["tiko_roll"], (0, 0, 150)); T.face(nx["tiko_roll"] - .3, "determined")
    a = st["tiko_think"]; cam(a, (.3, -1.3, .7), None, 36, follow=T, fz=.95); T.at(a, rz=-10); T.look(a + .5, 0, 0, 10)
    kr(T.arms[1], a + .5, (-60, 0, 30)); T.look(a + 3, 15, -30); T.face(a, "neutral"); T.face(a + 3, "happy"); kr(T.arms[1], nx["tiko_think"], (0, 0, 10))
    a = st["tiko_idea"]; cam(a, (1.6, -1.6, .9), None, 36, follow=T, fz=.95); T.at(a, rz=131); T.face(a, "smirk"); T.arms_up(a + .2); T.hop(a + .3, .45)
    T.arms_up(nx["tiko_idea"], False)
    a = st["grumble_bet"]; cam(a, (-.6, -1.0, 5.0), None, 30, follow=G, fz=2.3); kr(G.head, a + .3, (10, 12, 0)); G.lean(a, 12, 0); G.lean(nx["grumble_bet"], 0, 0); G.face(a, "smirk")
    # the secret plan (behind Tiko's house)
    a = st["trick_plan"]; tele(T, a, -4.0, 8.6, 180); tele(B, a, -3.0, 9.3, 150); tele(S, a, -5.0, 9.4, -150)
    cam(a, (-4, 10.9, 3.4), (-4, 9.0, .9), 24, loc2=(-4, 10.6, 3.0), t2=nx["trick_plan"])
    for ch in (B, S): ch.lean(a, 14, 0)
    T.face(a, "smirk"); B.face(a, "happy"); S.face(a, "neutral")
    kr(T.arms[0], a + 1, (0, 0, -90)); kr(T.arms[0], a + 2.5, (0, 0, -10))
    a = st["snap_help"]; cam(a, (-5.4, 11.5, 1.4), None, 38, follow=S, fz=1.3); S.lean(a, 0, 0); B.lean(a, 0, 0)
    for p_ in S.pupils: ks(p_, a, 1.15)
    S.arms_up(a + 2.6); S.hop(a + 2.6, .4); S.face(a, "neutral"); S.face(a + 2.4, "laugh")
    # Bo hides the rest of the honey
    a = st["bo_hide_jars"]; cam(a, (.8, -3.2, 1.7), (-1.0, 1.8, 1.2), 28); S.arms_up(a, False)
    for j in jars[:4]: ks(j, a - .05, 1); ks(j, a, 0)
    tele(B, a, -.2, 3.3, -20); B.face(a, "scared"); B.lean(a, 10, 0)
    hs = [jar((0, -1.0, 1.15 + i * .42), .9, B.rig) for i in range(3)]
    for j in hs: ks(j, 0, 0); ks(j, a - .05, 0); ks(j, a, 1); ks(j, nx["bo_hide_jars"], 1); ks(j, nx["bo_hide_jars"] + .05, 0)
    for A in B.arms: kr(A, a, (-80, 0, A["side"] * 20))
    B.walk(a + .1, -1.2, 1.3, 2.0, steps_per_s=3, bounce=.03)
    ks(hs[2], a + 2.2, 1); ks(hs[2], a + 2.25, 0); dj = jar((-1.2, 1.1, 2.0), .9); ks(dj, 0, 0); ks(dj, a + 2.2, 0); ks(dj, a + 2.25, 1)
    kl(dj, a + 2.25, (-1.2, 1.1, 2.0)); kl(dj, a + 2.65, (-1.0, .7, 0)); sfx(a + 2.65, "bonk"); ks(dj, nx["bo_hide_jars"], 1); ks(dj, nx["bo_hide_jars"] + .05, 0)
    B.face(a + 2.7, "shock"); B.shake(a + 2.75, .6, 3); B.face(a + 3.4, "scared"); B.walk(a + 3.4, -3.8, .2, 1.0, steps_per_s=6)
    for A in B.arms: kr(A, nx["bo_hide_jars"], (0, 0, A["side"] * 10))
    B.lean(nx["bo_hide_jars"], 0, 0)
    # the race to the hollow tree
    a = st["race"]; tele(T, a, .8, .9, 180); tele(G, a, 3.4, 3.3, 180); S.arms_up(a, False); tele(S, a, 6.5, 30, 0); tele(B, a, 3.6, 30, 0)
    cam(a, (9, 2, 4.5), (0, 8, 2), 26, loc2=(8, 5, 6), tgt2=(-2, 12, 3), t2=nx["race"])
    pathT = [(0, 5), (-.6, 9), (-1.5, 12.5)]; t_ = a + .1
    for (x, y) in pathT: t_ = T.walk(t_, x, y, 1.0, z1=hz(x, y), steps_per_s=8, bounce=.12)
    pathG = [(2, 6), (0, 9.5)]; t_ = a + .6
    for (x, y) in pathG: t_ = G.walk(t_, x, y, 1.2, z1=hz(x, y), steps_per_s=3, bounce=.15)
    stomp(G, a + .6, a + 3); T.face(a, "happy"); G.face(a, "determined")
    a = st["race_line"]; cam(a, (-2, 4, 3.5), (-6, 11, 1.5), 26, loc2=(-4, 5, 3.0), tgt2=(-9, 11, 1.5), t2=nx["race_line"])
    pathT = [(-3, 13.5), (-5.5, 12.5), (-8, 10.5)]; t_ = a + .1
    for (x, y) in pathT: t_ = T.walk(t_, x, y, 1.5, z1=hz(x, y), steps_per_s=8, bounce=.12)
    pathG = [(-2, 12), (-4.5, 12), (-7.5, 9.2)]; t_ = a + 1.0
    for (x, y) in pathG: t_ = G.walk(t_, x, y, 1.6, z1=hz(x, y), steps_per_s=3, bounce=.15)
    stomp(G, a + 1, a + 5.8)
    # Grumble trips over a rock
    a = st["rock_trip"]; cam(a, (-16.0, 4.0, 2.2), (-9.4, 5.6, 1.8), 18); tele(T, a, -8.7, 3.0, 0); tele(G, a, -7.9, .4, 0)
    T.face(a, "happy"); G.face(a, "determined"); T.walk(a + .05, -9.3, 5.4, .7, steps_per_s=8)
    T.hop(a + .8, .6, .45, -9.7, 6.7); T.walk(a + 1.4, -10.3, 8.4, 1.0, steps_per_s=8)
    rzG = math.degrees(math.atan2(-9.2 - -7.9, -(5.3 - .4)))
    G.walk(a + .3, -9.2, 5.3, 1.8, rz=rzG, steps_per_s=3, bounce=.12); stomp(G, a + .3, a + 2.1)
    kr(G.root, a + 2.2, (0, 0, rzG)); kr(G.root, a + 2.5, (-80, 0, rzG)); G.at(a + 2.5, -9.4, 6.0, .2); sfx(a + 2.5, "stomp"); sfx(a + 2.55, "bonk")
    G.face(a + 2.3, "shock"); G.arms_up(a + 2.3); G.face(a + 2.8, "sad"); kr(G.root, a + 3.6, (-80, 0, rzG))
    T.at(a + 2.6, rz=170); T.face(a + 2.7, "laugh")
    a = st["grumble_grr"]; cam(a, (-14.5, 8.5, 3.8), None, 28, follow=G, fz=2.3)
    kr(G.root, a + .3, (0, 0, rzG)); G.at(a + .3, -9.3, 5.6, 0); G.arms_up(a + .3, False); G.face(a + .4, "angry")
    for i in range(6): kr(G.arms[1], a + .6 + i * .2, (0, 0, 150 if i % 2 else 110))
    kr(G.arms[1], nx["grumble_grr"], (0, 0, 10))
    # Snap's good trick: a honey leaf
    a = st["snap_trick"]; cam(a, (-16.5, 7.5, 3.2), (-10.5, 9.5, 1.8), 24, loc2=(-16.0, 8.0, 3.3), t2=nx["snap_trick"])
    tele(S, a, -11.8, 10.0, 45); S.face(a, "smirk"); tele(T, a, -8.2, 10.5, -30); T.face(a, "happy")
    lf = empty((0, -.1, -.9), S.arms[1]); cyl((0, 0, -.2), .015, .5, (.4, .25, .1), parent=lf, verts=6)
    sphere((0, 0, -.55), (.22, .03, .3), (.2, .75, .15), lf, seg=10)
    ks(lf, 0, 0); ks(lf, a, 0); ks(lf, a + .05, 1); ks(lf, nx["leaf_follow"], 1); ks(lf, nx["leaf_follow"] + .05, 0)
    S.wave(a + .3, 1, 8); G.look(a + .5, -15, 0); G.face(a + .5, "happy")
    G.walk(a + .8, -9.6, 8.0, 4.0, steps_per_s=2, bounce=.08)
    a = st["leaf_follow"]; cam(a, (-14.0, 7.2, 4.2), None, 32, follow=G, fz=2.4); G.face(a, "happy")
    for i in range(6): kr(G.head, a + i * .4, (-18, 0, 12 if i % 2 else -8))
    S.wave(a, 1, 4); G.walk(a + .4, -10.6, 8.6, 2.4, steps_per_s=2, bounce=.08)
    a = st["tree"]; tele(T, a, -8.2, 10.5, -30); tele(G, a, -10.6, 8.6, -20)
    cam(a, (-3.5, 8.5, 3.0), (-9.0, 10.5, 2.4), 20)
    kr(T.arms[0], a + .3, (0, 0, -120)); kr(T.arms[0], nx["tree"], (0, 0, -10)); T.hop(a + 2.4, .3); T.face(a, "smirk"); G.face(a, "happy")
    G.walk(a + 1.6, -9.5, 9.6, 1.0, rz=0, steps_per_s=2); G.lean(a + 2.8, -8, 0); kr(G.head, a + 2.8, (-10, 0, 0))
    # bees!
    a = st["bees"]; cam(a, (-4.0, 4.5, 3.5), (-9.5, 10.5, 3.5), 22)
    random.seed(77); bees = []
    hole = Vector((HT[0], HT[1] - 1.0, 1.9))
    for i in range(36):
        b = bee_obj(tuple(hole)); bees.append(b)
        ks(b, 0, 0); ks(b, a + i * .04, 0); ks(b, a + i * .04 + .1, 1)
        kl(b, a + i * .04, tuple(hole))
    G.hop(a + .8, 1.2, .5); G.arms_up(a + .8); sfx(a + .1, "buzz"); sfx(a + 1.5, "buzz")
    G.face(a + .8, "shock"); T.face(a + 1.0, "laugh")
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
    G.shake(a + .5, 4.5, 10); G.face(a, "scared")
    a = st["grumble_run"]; cam(a, (-8.5, 4.0, 4.6), (-9.5, 9.6, 4.6), 30)
    G.shake(a + .2, 2.5, 12)
    a = st["run_away"]; cam(a, (-6, 2, 4.5), (-20, 10, 2), 24)
    G.walk(a + .1, -34, 12, 3.2, steps_per_s=4, bounce=.3); stomp(G, a + .1, a + 3.2, .3); G.face(a, "scared"); ks(G.rig, a + .1, 1)
    for i, b in enumerate(bees):
        kl(b, a + .4 + (i % 6) * .1, (-34 + (i % 6) * .8, 12 + (i % 5) * .4, 5.5 + (i % 3) * .4))
    # pond splash
    p_a = st["pond"]; cam(p_a, (-43.5, 8.0, 3.0), (-37, 12, 1.8), 28)
    G.hop(p_a + .2, 2.4, .8, PD[0], PD[1]); G.face(p_a + .2, "shock"); G.at(p_a + 1.0, PD[0], PD[1], 0); G.at(p_a + 1.25, PD[0], PD[1], -2.6)
    splash(p_a + 1.1, PD[0], PD[1], 14, 2.2)
    lily = sphere((0, -.2, 1.55), (.35, .35, .05), (.2, .6, .2), G.head, seg=10); ks(lily, 0, 0); ks(lily, p_a + 2.0, 0); ks(lily, p_a + 2.05, (.35, .35, .05))
    G.at(p_a + 2.0, PD[0], PD[1], -2.6); G.at(p_a + 2.4, PD[0], PD[1], -1.4); G.face(p_a + 2.4, "sad"); G.eyes_to(p_a + 2.6, 0, .02)
    for i, b in enumerate(bees):
        ang = i * 2.4; kl(b, p_a + .9 + (i % 5) * .05, (PD[0] + 2 * math.cos(ang), PD[1] + 2 * math.sin(ang), 4.0 + (i % 3) * .3))
        kl(b, p_a + 2.6 + (i % 5) * .08, (PD[0] + 3 * math.cos(ang + 1), PD[1] + 3 * math.sin(ang + 1), 4.6))
        kl(b, p_a + 3.6, (PD[0] - 15, PD[1] + 10 + i * .2, 9)); ks(b, p_a + 3.6, 1); ks(b, p_a + 3.65, 0)
    ks(lily, st["home"], (.35, .35, .05)); ks(lily, st["home"] + .05, 0)
    T.at(a, rz=-90); T.look(a + 1, 0, 0); T.arms_up(a + 1.5); T.hop(a + 1.6, .4)
    a = st["home"]; tele(G, a, DX + 8, 6, -45); cam(a, (DX + 6, -3, 2.0), (DX + 1, 9, 2.5), 26)
    G.walk(a + .2, DX, 9.0, 2.5, steps_per_s=4, bounce=.25); G.at(a + 3.0, DX, 9.6, -6); sfx(a + 3, "bonk")
    for A in G.arms: kr(A, a + .3, (0, 0, A["side"] * 150))
    G.face(a, "scared"); G.face(a + 3.1, "sad"); T.face(a, "happy")
    # party
    a = st["party"]; cam(a, (0, -8.5, 2.6), (0, 3, 1.2), 30, loc2=(0, -6.8, 2.2), t2=nx["party"])
    tele(T, a, -1, .8, 0); tele(B, a, 1.9, 1.5, -15, z=0); tele(S, a, -2.6, 1.1, 20); S.arms_up(a, False); kr(S.tail, a, (0, 0, 0))
    ks(sj_, a, 0); T.face(a, "happy"); B.face(a, "happy"); S.face(a, "neutral")
    for i_, j in enumerate(jars):
        ks(j, a, 0); ks(j, a + .05, 1); kl(j, a + .05, jar0[i_])
    sj2 = jar((0, -.25, -.5), 1.4, S.arms[1]); ks(sj2, 0, 0); ks(sj2, a + 1.5, 0); ks(sj2, a + 1.6, 1); ks(sj2, nx["snap_sorry"], 1); ks(sj2, nx["snap_sorry"] + .1, 0)
    a = st["snap_sorry"]; cam(a, (-2.6, -1.2, 1.35), None, 38, follow=S, fz=1.3); kr(S.arms[1], a + .2, (-80, 0, 10)); kr(S.head, a + .4, (10, 8, 0))
    kr(S.arms[1], nx["snap_sorry"], (0, 0, 10)); kr(S.head, nx["snap_sorry"], (0, 0, 0)); S.face(a, "sad"); S.face(a + 2.0, "happy")
    # Bo's head in the big jar
    a = st["bo_jar_gag"]; cam(a, (.6, -4.4, 2.2), (1.2, 1.6, 1.9), 30); B.face(a, "happy"); B.at(a, rz=-15)
    B.lean(a + .3, 25, 0); hj2 = jar((0, 0, 3.75), 4.2, B.rig); ks(hj2, 0, 0); ks(hj2, a + .7, 0); ks(hj2, a + .75, 1); kr(hj2, 0, (180, 0, 0))
    ks(big, a + .7, 1); ks(big, a + .75, 0); B.lean(a + 1.0, 0, 0); sfx(a + .75, "bonk"); ks(B.cap, a + .7, 1); ks(B.cap, a + .75, 0)
    for i in range(4): B.walk(a + 1.1 + i * .7, 1.9 + (.5 if i % 2 else -.3), 1.5 + (.2 if i % 2 else -.2), .6, rz=-15 + (25 if i % 2 else -25), steps_per_s=4, bounce=.05)
    for A in B.arms: kr(A, a + 1.0, (0, 0, A["side"] * 120))
    T.face(a + 1.0, "laugh"); S.face(a + 1.2, "laugh")
    a = st["bo_muffled"]; cam(a, (.6, -4.0, 2.2), (1.6, 1.5, 2.0), 28); ks(B.cap, nx["bo_muffled"], 0); ks(B.cap, nx["bo_muffled"] + .05, 1); B.wave(a + .4, 0, 3); B.wave(a + .4, 1, 3)
    ks(hj2, nx["bo_muffled"], 1); ks(hj2, nx["bo_muffled"] + .05, 0); ks(big, nx["bo_muffled"], 0); ks(big, nx["bo_muffled"] + .05, 1); sfx(nx["bo_muffled"], "boing")
    B.at(nx["bo_muffled"], 1.9, 1.5, 0, -15)
    a = st["bo_cheer"]; cam(a, (.6, -3.6, 1.8), (.6, 1.2, 1.7), 30)
    T.at(a, -1, .8, 0); T.at(a + .5, 1.2, 1.0, 2.2); T.arms_up(a + .6)
    for A in B.arms: kr(A, a + .4, (0, 0, A["side"] * 140))
    for A in B.arms: kr(A, nx["bo_cheer"], (0, 0, A["side"] * 10))
    B.face(a, "laugh"); T.face(a + .5, "laugh"); S.face(a, "happy")
    T.at(nx["bo_cheer"], 1.2, 1.0, 2.2); T.at(nx["bo_cheer"] + .4, -.3, .9, 0); T.arms_up(nx["bo_cheer"], False)
    a = st["moral"]; cam(a, (0, -2.5, 1.5), (.2, 2, 1.2), 28, loc2=(0, -7, 2.6), t2=nx["moral"])
    for ch in (T, B, S): ch.arms_up(a + 1.5); ch.hop(a + 1.5, .35)
    for ch in (T, B, S): ch.arms_up(nx["moral"] - .2, False)
    a = st["bee_gag"]; lb = bee_obj((4, -1, 2.6)); ks(lb, 0, 0); ks(lb, a - .3, 0); ks(lb, a - .2, 1)
    for i in range(10): kl(lb, a - .2 + i * .25, (3.6 - i * .17, -.2 + i * .1, 2.5 + .15 * math.sin(i * 2)))
    sfx(a - .2, "buzz"); cam(a, (2.2, -1.4, 2.4), (1.9, 1.5, 2.4), 30)
    B.face(a + .5, "shock"); B.arms_up(a + 1.8); B.hop(a + 1.8, .5); B.face(a + 1.8, "scared")
    a = st["tease"]; tele(T, a, 100, 18, 180, z=0); cam(a, (100, 14, 1.1), (100, 22, 4), 26, loc2=(100, 15.5, 1.1), t2=nx["tease"])
    T.look(a + .5, 25, 0); T.face(a + .5, "shock"); weather(a - 1 / FPS, SUNNY); weather(a, ((.95, .55, .35), .9, 2.0))
    a = st["end"]; weather(a, SUNNY); e1 = text("SUBSCRIBE", (200, 0, 3.0), 1.5, (1, .18, .08), emit=.4); e2 = text("Next: Tiko in the Giant City!", (200, 0, 1.3), .8, (1, 1, 1), emit=.8)
    show(e1, a + .1, pop=.4); show(e2, a + .7, pop=.4); sfx(a + .1, "boing"); cam(a, (200, -12, 2.4), (200, 0, 2.3), 35)
    mood(0, "storm"); mood(st["title"], "theme"); mood(st["morning"], "happy"); mood(st["snap_plan"], "sneaky"); mood(st["snap_run"], "tense")
    mood(st["chase"], "action"); mood(st["tiko_step"], "tense"); mood(st["tiko_think"], "hope"); mood(st["race"], "action")
    mood(st["games"], "funny"); mood(st["tiko_roll"], "funny"); mood(st["rock_trip"], "funny"); mood(st["bo_jar_gag"], "funny"); mood(st["bo_cheer"], "triumph")
    mood(st["bees"], "funny"); mood(st["home"], "funny"); mood(st["party"], "triumph"); mood(st["bee_gag"], "funny"); mood(st["tease"], "hope")
    CUES["rain"] = []
    finish(END, "sbb02-bear")
