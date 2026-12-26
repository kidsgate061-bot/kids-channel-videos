# Small But Brave, Ep 3: "Tiko Gets Lost in the Giant City". exec'd by tiko3d.py after tiko_ep01/02 (shares cam, hz, HC, jar, ...).

def truck_obj(col=(.85, .12, .1)):
    e = empty((0, 0, -60)); dk = tuple(c * .7 for c in col); glass = (.12, .2, .32)
    cube((-1.0, 0, .55), (1.6, 1.0, .05), dk, e, bevel=0)                      # hollow cargo box: floor, roof, sides, front
    cube((-1.0, 0, 2.6), (1.62, 1.02, .05), col, e, bevel=.02)
    for sy in (-1, 1): cube((-1.0, sy * .98, 1.57), (1.6, .04, 1.05), col, e, bevel=.02)
    cube((.58, 0, 1.57), (.04, 1.0, 1.05), col, e, bevel=0)
    for k, (x, y) in enumerate(((-.3, .45), (.1, -.4), (-1.6, .5))):         # cookie crates inside
        cube((x, y, .85), (.3, .3, .25), (.62, .4, .2), e, bevel=.02)
    cube((1.35, 0, 1.15), (.65, .95, .75), col, e, bevel=.08)                  # cab
    cube((2.0, 0, 1.45), (.03, .8, .3), glass, e, bevel=0)
    for sy in (-1, 1): cube((1.45, sy * .96, 1.5), (.35, .02, .25), glass, e, bevel=0)
    for x in (-1.9, -.3, 1.4):
        for sy in (-1, 1): cyl((x, sy * 1.0, .42), .42, .3, (.08, .08, .08), rot=(math.radians(90), 0, 0), parent=e, verts=16)
    for sy, rz in ((-1, 0), (1, 180)):
        t = text("COOKIES", (-1.0, sy * 1.05, 1.7), .55, (1, .85, .2), rot=(90, 0, rz), emit=.5); t.parent = e
    door = empty((-2.62, -1.0, 1.57), e); cube((0, 1.0, 0), (.04, 1.0, 1.04), dk, door, bevel=.02)
    return e, door

def bus_obj():
    col = (1, .72, .08); e = empty((0, 0, -60))
    cube((0, 0, .98), (4.5, 1.2, .62), col, e, bevel=.08)
    cube((0, 0, 2.78), (4.55, 1.22, .08), col, e, bevel=.05)
    for x in [-4.45 + i * 1.48 for i in range(7)]:
        for sy in (-1, 1): cube((x, sy * 1.17, 2.18), (.06, .04, .55), col, e, bevel=0)
    for sy in (-1, 1): cube((4.47, sy * .9, 2.18), (.05, .25, .55), col, e, bevel=0)
    cube((3.2, 1.21, 1.5), (.55, .03, 1.15), (.35, .3, .2), e, bevel=0)        # door
    cube((0, 0, .5), (4.4, 1.1, .1), (.25, .25, .28), e, bevel=0)
    for x in (-3.2, 3.0):
        for sy in (-1, 1): cyl((x, sy * 1.2, .42), .42, .3, (.08, .08, .08), rot=(math.radians(90), 0, 0), parent=e, verts=16)
    t = text("CITY BUS", (-.5, -1.24, 1.15), .45, (.1, .2, .6), rot=(90, 0, 0), emit=.1); t.parent = e
    return e

def car_obj(col):
    e = empty((0, 0, -60))
    cube((0, 0, .65), (1.8, .85, .38), col, e, bevel=.12)
    cube((-.2, 0, 1.25), (1.0, .75, .3), (.15, .2, .3), e, bevel=.1)
    for x in (-1.15, 1.15):
        for sy in (-1, 1): cyl((x, sy * .85, .35), .35, .25, (.08, .08, .08), rot=(math.radians(90), 0, 0), parent=e, verts=14)
    for sy in (-1, 1): sphere((1.78, sy * .55, .7), (.05, .14, .1), (1, 1, .8), e, seg=8, emit=1.5)
    return e

class Pigeon:
    def __init__(self, loc, parent=None, rz=0):
        self.root = empty(loc, parent); kr(self.root, 0, (0, 0, rz)); r = self.root
        sphere((0, 0, .22), (.16, .22, .15), (.56, .58, .64), r, seg=12)
        sphere((0, .25, .25), (.08, .13, .03), (.38, .4, .46), r, seg=8)
        self.head = empty((0, -.2, .38), r); h = self.head
        sphere((0, 0, 0), (.1, .1, .1), (.5, .52, .6), h, seg=10)
        sphere((0, .04, -.08), (.1, .08, .06), (.3, .55, .5), h, seg=8)
        cone((0, -.12, 0), .035, 0, .09, (1, .6, .2), rot=(math.radians(90), 0, 0), parent=h, verts=6)
        for sx in (-1, 1): sphere((sx * .065, -.06, .03), (.025, .02, .025), BLK, h, seg=6)
        self.wings = []
        for sx in (-1, 1):
            w = empty((sx * .14, 0, .28), r); sphere((sx * .04, .03, 0), (.05, .18, .1), (.46, .48, .54), w, seg=8); w["sx"] = sx; self.wings.append(w)
        for sx in (-1, 1): cyl((sx * .05, 0, .04), .015, .1, (1, .55, .2), parent=r, verts=6)
    def peck(self, t):
        kr(self.head, t, (0, 0, 0)); kr(self.head, t + .1, (45, 0, 0)); kr(self.head, t + .22, (0, 0, 0))
    def flap(self, t0, t1):
        k = t0; i = 0
        while k < t1:
            for w in self.wings: kr(w, k, (0, w["sx"] * (60 if i % 2 else -10), 0))
            k += .08; i += 1
        for w in self.wings: kr(w, k, (0, 0, 0))

def building(x, y, w, d, h, face_y, rnd):
    col = rnd.choice([(.62, .55, .5), (.45, .5, .62), (.7, .62, .45), (.55, .58, .6), (.68, .45, .4), (.4, .55, .55)])
    cube((x, y, h / 2), (w / 2, d / 2, h / 2), col, bevel=0)
    cube((x, y, h + .15), (w / 2 + .15, d / 2 + .15, .15), tuple(c * .75 for c in col), bevel=0)
    fy = y + face_y * (d / 2 + .02); cols = max(2, int(w / 1.8)); rows = int((h - 2) / 2.6)
    for r_ in range(rows):
        for c_ in range(cols):
            wx = x - w / 2 + (c_ + .5) * w / cols
            lit = rnd.random() < .35
            cube((wx, fy, 2.6 + r_ * 2.6), (w / cols * .3, .03, .55), (1, .86, .5) if lit else (.2, .3, .42), bevel=0)
    if face_y < 0:  # shop door + awning at street level
        cube((x, fy, 1.1), (.6, .04, 1.1), (.25, .15, .1), bevel=0)
        cube((x, fy - .5, 2.4), (w / 2 * .8, .5, .05), rnd.choice([(.9, .2, .2), (.2, .5, .9), (.2, .7, .3), (1, .6, .1)]), bevel=0)

def ep_city():
    here = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])))
    sj = json.load(open(os.path.join(here, "episodes", "sbb03-city", "script.json")))
    tm = json.load(open(os.path.join(OUT, "timing.json"))); L = tm["lines"]; END = tm["duration"] + 1.5
    ids = [l["id"] for l in sj["lines"]]; who = {l["id"]: l.get("who") for l in sj["lines"]}
    st = {k: L[i]["start"] for i, k in enumerate(ids)}; en = {k: L[i]["end"] for i, k in enumerate(ids)}
    nx = {k: (L[i + 1]["start"] if i + 1 < len(L) else END) for i, k in enumerate(ids)}; st["hook"] = 0

    # ---------------- world / time of day
    bg = world((.35, .65, 1), 1.0); sun, fill = lights(3.2, 300)
    DAY, DUSK, NIGHTSNOW = ((.35, .65, 1), 1.0, 3.2), ((.95, .55, .35), .9, 2.0), ((.7, .75, .85), .9, 1.6)
    def weather(t, w):
        bg.inputs["Color"].default_value = (*w[0], 1); bg.inputs["Color"].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t))
    weather(0, DAY); weather(st["tiko_sad"] - 1 / FPS, DAY); weather(st["tiko_sad"], DUSK); weather(nx["tiko_crumb"] - 1 / FPS, DUSK)
    weather(nx["tiko_crumb"], DAY); weather(st["tiko_think"] - 1 / FPS, DAY); weather(st["tiko_think"], DUSK)
    weather(st["tease"] - 1 / FPS, DUSK); weather(st["tease"], NIGHTSNOW); weather(st["end"] - 1 / FPS, NIGHTSNOW); weather(st["end"], DAY)

    # ---------------- forest set (Whisper Forest, with a dirt road along y = -4.5)
    forest(avoid=lambda x, y: (x - HC[0]) ** 2 + (y - HC[1]) ** 2 < (HR + 1.5) ** 2 or (abs(x) < 9 and y < 11))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(*HC, 0)); hill = bpy.context.object
    hill.scale = (HR, HR, HH); assign(hill, mat((.24, .58, .16), .85))
    for p in hill.data.polygons: p.use_smooth = True
    tiko_house(-4.5, 6.8)
    cube((0, -4.5, .012), (60, 1.6, .012), (.55, .4, .25), bevel=0)
    # ---------------- the giant city (x = 100)
    CX = 100
    bpy.ops.mesh.primitive_plane_add(size=80, location=(CX, 0, .005)); assign(bpy.context.object, mat((.18, .18, .2), .8))
    cube((CX, 2.5, .06), (40, 3.5, .06), (.62, .62, .6), bevel=0)               # north sidewalk y -1..6
    cube((113, 10, .06), (9, 4.0, .06), (.66, .64, .6), bevel=0)                # plaza
    cube((CX, -9.5, .06), (40, 1.5, .06), (.62, .62, .6), bevel=0)              # south sidewalk
    for k in range(20): cube((62 + k * 4, -5.7, .012), (.9, .08, .01), (.95, .95, .9), bevel=0)
    for k in range(7): cube((CX, -1.6 - k * 1.0, .013), (1.4, .3, .01), (.95, .95, .9), bevel=0)   # crosswalk
    rnd = random.Random(7)
    for x in range(64, 138, 7):
        h = rnd.uniform(14, 38)
        if 102 < x < 124: building(x, 19, 6.4, 8, h, -1, rnd)
        else: building(x, 10, 6.4, 8, h, -1, rnd)
        building(x + 3, -15, 6.4, 8, rnd.uniform(14, 38), 1, rnd)
    FT = (113, 6.6)
    cyl((FT[0], FT[1], .35), 2.0, .5, (.7, .68, .64), verts=32); cyl((FT[0], FT[1], .58), 1.85, .06, (.3, .6, 1), verts=32)
    cyl((FT[0], FT[1], 1.2), .25, 1.4, (.7, .68, .64), verts=16); cyl((FT[0], FT[1], 1.9), .8, .15, (.7, .68, .64), verts=24)
    sphere((FT[0], FT[1], 2.15), (.25, .25, .35), (.6, .85, 1), seg=12, emit=.4)
    BN = (109.3, 3.6)
    cube((BN[0], BN[1], .55), (1.1, .3, .05), (.55, .32, .15), bevel=.02); cube((BN[0], BN[1] + .3, .95), (1.1, .04, .35), (.55, .32, .15), bevel=.02)
    for sx in (-1, 1): cube((BN[0] + sx * .9, BN[1], .3), (.05, .25, .25), (.15, .15, .15), bevel=0)
    LP = (116.5, 2.3)
    cyl((LP[0], LP[1], 2.85), .1, 5.6, (.1, .3, .22), verts=12); sphere((LP[0], LP[1], 5.85), (.35, .35, .3), (1, .95, .7), seg=14, emit=2.0)
    cyl((LP[0], LP[1], 5.6), .3, .12, (.1, .3, .22), verts=12)
    MH = (106.5, .9); cyl((MH[0], MH[1], .13), .45, .02, (.1, .1, .1), verts=20)
    stop = empty((86.5, .2, 0)); cyl((0, 0, 1.4), .06, 2.8, (.2, .2, .25), parent=stop, verts=8); cube((0, 0, 2.7), (.35, .04, .25), (.1, .4, .8), stop, bevel=0)
    # bus interior set (x = 150) for the ride home
    bpy.ops.mesh.primitive_plane_add(size=30, location=(150, 0, 0)); assign(bpy.context.object, mat((.3, .3, .32), .8))
    cube((150, 1.4, .55), (4, .1, .55), (1, .72, .08), bevel=0); cube((150, -1.6, .55), (4, .1, .55), (1, .72, .08), bevel=0)
    cube((150, .9, .5), (2.6, .45, .08), (.2, .35, .7), bevel=.03); cube((150, 1.3, 1.0), (2.6, .08, .5), (.2, .35, .7), bevel=.03)
    for x in (146.5, 148.5, 151.5, 153.5): cube((x, 1.42, 1.9), (.08, .08, .8), (1, .72, .08), bevel=0)

    # ---------------- vehicles, pigeons
    TRK, DOOR = truck_obj(); BUS = bus_obj()
    def door(t, ang): kr(DOOR, t, (0, 0, ang))
    def place(o, t, x, y, z=0, rz=0): kl(o, t, (x, y, z)); kr(o, t, (0, 0, rz))
    def jump(o, t, x, y, z=0, rz=0):
        p = tuple(o.location); r = tuple(math.degrees(a) for a in o.rotation_euler)
        kl(o, t - 1 / FPS, p); kr(o, t - 1 / FPS, r); place(o, t, x, y, z, rz)
    door(0, 0)
    CARS = [car_obj(c) for c in ((.2, .45, .9), (.95, .8, .15), (.2, .7, .35), (.9, .3, .6), (.95, .5, .1), (.6, .2, .8))]
    WINDOWS = [(0, st["title"]), (st["city_arrive"], st["tiko_sad"]), (st["meanwhile"], st["tiko_think"]), (st["flag_line"], st["home"])]
    passes = []
    for i, c in enumerate(CARS):
        lane_y, d = (-4.6, 1) if i % 2 == 0 else (-6.8, -1); v = 13 + 2 * (i % 3); span_ = 76 / v
        for (w0, w1) in WINDOWS:
            t = w0 - (i * 1.7 % span_)
            kl(c, w0 - 2 / FPS, (0, 0, -60)); kr(c, w0 - 2 / FPS, (0, 0, 0 if d > 0 else 180))
            while t < w1:
                x0, x1 = (CX - 38, CX + 38) if d > 0 else (CX + 38, CX - 38)
                a, b = max(t, w0), min(t + span_, w1)
                xa = x0 + (x1 - x0) * (a - t) / span_; xb = x0 + (x1 - x0) * (b - t) / span_
                kl(c, a, (xa, lane_y, 0)); kl(c, b - 1 / FPS, (xb, lane_y, 0))
                passes.append((t + span_ * (96 - x0) / (x1 - x0), i))
                t += span_
            kl(c, w1, (0, 0, -60))
        for fc in c.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT" if fc.data_path == "rotation_euler" else "LINEAR"
    PG = [Pigeon((104.2 + .9 * k, 1.3 + .55 * (k % 2), .12), rz=rnd.uniform(-60, 60)) for k in range(5)]
    HEADP = Pigeon((0, 0, .36)); ks(HEADP.root, 0, 0)

    # ---------------- cast
    T = Tiko((-1, -1.8, 0), .9); B = Bo((1.8, -1.2, 0), 1.0); S = Snap((-6, -1.2, 0), .95)
    C = {"tiko": T, "bo": B, "snap": S}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in (T, B, S): ch.face(0, "neutral")
    HEADP.root.parent = T.head; HEADP.root.location = (0, 0, .36); ks(HEADP.root, 0, 0)
    BOP = Pigeon((0, 0, .8)); BOP.root.parent = B.head; ks(BOP.root, 0, 0)
    scarf = T.scarf_tail.parent
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def face_to(x0, y0, x1, y1): return math.degrees(math.atan2(x1 - x0, -(y1 - y0)))
    OFFP = (0, 40, -30)
    def splash(t, x, y, n=10, big=1.0, z=.1):
        sfx(t, "splash")
        for i in range(n):
            d = sphere((x, y, z), (.09 * big, .09 * big, .12 * big), (.75, .88, 1), seg=6, rough=.1); S0 = tuple(d.scale)
            ang = i * 2 * math.pi / n; r = (.8 + .4 * (i % 3)) * big
            ks(d, 0, 0); ks(d, t - .02, 0); ks(d, t, S0); kl(d, t, (x, y, z))
            kl(d, t + .3, (x + r * .6 * math.cos(ang), y + r * .6 * math.sin(ang), z + (1.0 + .3 * (i % 2)) * big))
            kl(d, t + .6, (x + r * math.cos(ang), y + r * math.sin(ang), z)); ks(d, t + .5, tuple(v * .8 for v in S0)); ks(d, t + .62, 0)
    def pjump(pg, t, loc):
        kl(pg.root, t - 1 / FPS, tuple(pg.root.location)); kl(pg.root, t, loc)

    # ---------------- hook: tiny Tiko, giant city
    tele(T, 0, CX, .3, 180); tele(B, 0, *OFFP[:2], 0, z=OFFP[2]); tele(S, 0, OFFP[0] + 3, OFFP[1], 0, z=OFFP[2])
    T.face(0, "shock"); T.look(.5, 18, -15); T.look(3.0, 18, 20); T.look(5.5, 0, 0)
    cam(0, (CX + 1.6, 3.4, .45), (CX, .3, 1.6), 22, loc2=(CX + 1.2, 2.6, .5), t2=nx["hook"])
    for t in (1.0, 3.2, 5.6): sfx(t, "whoosh")
    sfx(4.2, "honk")
    # title
    t1 = text("SMALL BUT BRAVE", (-200, 0, 3.6), 1.7, (1, .18, .08), emit=.35)
    t2 = text("Episode 3:  Lost in the Giant City", (-200, 0, 1.6), .7, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .2, pop=.4); show(t2, st["title"] + .9, pop=.4); sfx(st["title"] + .2, "boing")
    cam(st["title"], (-200, -12, 2.8), (-200, 0, 2.7), 35, loc2=(-200, -10.5, 2.8), t2=nx["title"])

    # ---------------- forest: the cookie truck
    a = st["morning"]; tele(T, a, -1.0, -1.6, -60); tele(B, a, 1.4, -.9, -40); tele(S, a, -9, 2.5, 0)
    place(TRK, a - 1 / FPS, -40, -4.5, 0); place(TRK, a, -40, -4.5, 0); place(TRK, a + 3.8, 6, -4.5, 0); sfx(a, "vroom")
    cam(a, (-3.5, -14, 3.0), (2, -3, 1.4), 28, loc2=(-2.5, -12.5, 2.6), t2=nx["morning"])
    T.face(a + 4, "happy"); B.face(a + 4.2, "happy"); T.at(a + 4.0, rz=-90); B.at(a + 4.0, rz=-80)
    a = st["bo_sniff"]; tele(B, a, 1.4, -.9, -70); cam(a, (4.3, -2.6, 2.6), None, 34, follow=B, fz=2.4)
    B.look(a + .2, -15, 0); B.face(a + .2, "happy")
    for i in range(6): B.squash(a + .3 + i * .25, 1.06 if i % 2 else .96)
    B.look(nx["bo_sniff"], 0, 0)
    a = st["sniff_gag"]; cam(a, (1.6, -11, 2.2), (2.6, -3, 1.6), 26)
    tele(B, a, 1.4, -.9, -70); B.lean(a, 18, 0); B.look(a, -20, 0); B.face(a, "happy")
    B.walk(a + .3, 2.2, -2.6, 2.6, rz=-110, bounce=.25, steps_per_s=3, z1=.35); B.at(a + 3.1, z=0); B.lean(nx["sniff_gag"], 0, 0); B.look(nx["sniff_gag"], 0, 0)
    tele(T, a, -1.0, -1.6, -60); T.face(a + 1.0, "laugh")
    a = st["tiko_laugh"]; cam(a, (.8, -3.6, .9), None, 36, follow=T, fz=.85); T.at(a, rz=-30)
    for i in range(4): T.lean(a + i * .25, 10 if i % 2 else 0, 0)
    a = st["tiko_peek"]; tele(T, a, .6, -3.2, -110); T.face(a, "determined"); B.face(a, "neutral")
    cam(a, (.4, -8.6, 1.5), (2.6, -4.2, .9), 30); door(a + .5, 0); door(a + 1.2, 95); sfx(a + 1.2, "whoosh")
    T.walk(a + 1.6, 2.4, -4.3, 1.6, rz=-90)
    a = st["tiko_climb"]; cam(a, (-.2, -8.0, 1.8), (2.8, -4.4, 1.0), 30)
    T.hop(a + .3, .7, .55, x1=3.7, y1=-4.4); T.at(a + .95, z=.6); T.at(a + 1.2, 4.3, -4.4, .6, -90); T.face(a + 1.2, "happy")
    T.at(a + 2.0, 4.6, -4.2, .6, -90)
    a = st["prank_line"]; tele(S, a, -3.5, -7.5, -60); S.face(a, "smirk"); cam(a, (-6.5, -12.5, 2.2), (0, -5.5, 1.0), 28)
    S.walk(a + .3, 1.2, -6.6, 2.6, steps_per_s=5, bounce=.04); S.swish(a, nx["prank_line"])
    a = st["snap_prank"]; tele(S, a, 1.2, -6.6, -20); cam(a, (-.4, -9.2, 1.5), None, 34, follow=S, fz=1.2); S.face(a + 1.0, "laugh")
    kr(S.arms[1], a + .3, (0, 0, 120)); kr(S.arms[1], nx["snap_prank"] - .2, (0, 0, 10))
    a = st["door_slam"]; cam(a, (-.8, -12.5, 2.6), (3.5, -4.5, 1.4), 28); S.at(a + .2, rz=-120)
    for A in S.arms: kr(A, a + .4, (-80, 0, A["side"] * 10))
    door(a + .5, 95); door(a + .8, 0); sfx(a + .8, "bonk"); S.face(a + .9, "laugh"); B.face(a + .9, "shock")
    for A in S.arms: kr(A, a + 1.2, (0, 0, A["side"] * 10))
    tele(B, a, 1.0, -2.2, -100)
    a = st["truck_go"]; tele(T, a, 0, 0, 0, z=-40)
    place(TRK, a + 1.4, 6, -4.5, 0); place(TRK, nx["truck_go"], 34, -4.5, 0); sfx(a + 1.0, "vroom"); sfx(a + 1.5, "rumble")
    cam(a, (-1.5, -15, 3.0), (5, -4.5, 1.5), 26, tgt2=(22, -4.5, 1.5), t2=nx["truck_go"])
    S.face(a + 1.6, "shock"); B.face(a + 1.4, "scared")
    a = st["bo_shock"]; tele(B, a, 1.0, -2.2, -100); cam(a, (3.6, -3.8, 2.4), None, 36, follow=B, fz=2.4)
    B.arms_up(a + .2); B.hop(a + .3, .4); B.arms_up(nx["bo_shock"] - .2, False)
    a = st["snap_oops"]; tele(S, a, 1.0, -6.6, -100); cam(a, (3.0, -7.9, 1.3), None, 38, follow=S, fz=1.3); S.face(a, "scared")
    kr(S.head, a + .3, (0, 0, -15)); kr(S.head, nx["snap_oops"], (0, 0, 0)); S.lean(a + .2, 0, 10); S.lean(nx["snap_oops"], 0, 0)
    a = st["chase"]; place(TRK, a, 40, -4.5, 0); place(TRK, nx["chase"], 75, -4.5, 0)
    tele(B, a, 1.0, -4.0, -90); tele(S, a, -.5, -5.0, -90)
    B.walk(a + .1, 20, -4.0, 3.3, steps_per_s=5, bounce=.18); S.walk(a + .1, 19, -5.0, 3.3, steps_per_s=6, bounce=.1)
    B.face(a, "determined"); S.face(a, "scared")
    cam(a, (2, -13, 2.2), (4, -4.5, 1.3), 26, loc2=(16, -13, 2.2), tgt2=(20, -4.5, 1.3), t2=nx["chase"])
    stomp_t = a + .2
    while stomp_t < nx["chase"]: sfx(stomp_t, "stomp"); stomp_t += .4

    # ---------------- city: Tiko arrives
    a = st["city_arrive"]; tele(B, a, *OFFP[:2], 0, z=OFFP[2]); tele(S, a, OFFP[0] + 3, OFFP[1], 0, z=OFFP[2])
    jump(TRK, a, 72, -2.4, 0, 0); place(TRK, a + 4.0, 95.5, -2.4, 0); place(TRK, nx["city_arrive"], 96, -2.4, 0); sfx(a + .2, "vroom")
    door(a, 0); door(nx["city_arrive"] - .6, 0); door(nx["city_arrive"] - .1, 95); sfx(nx["city_arrive"] - .1, "whoosh")
    cam(a, (98.5, -9.3, 2.0), (90, -1.5, 3.5), 22, tgt2=(94.5, -1.5, 2.2), t2=st["city_arrive"] + 4.5)
    tele(T, a, 0, 0, 0, z=-40)
    a = st["tiko_roll_out"]; cam(a, (89.8, 3.2, 1.3), (92.6, -1.0, .8), 26)
    tele(T, a, 93.6, -2.4, -90, z=.6); T.squash(a, .8); T.face(a, "shock")
    for i in range(7): kr(T.rig, a + i * .18, (0, i * 120, 0))
    T.at(a + .5, 92.6, -1.6, .9); T.at(a + .8, 92.2, -.6, .12); sfx(a + .8, "boing"); T.at(a + 1.0, 92.0, -.2, .4); T.at(a + 1.25, 91.9, .1, .12)
    kr(T.rig, a + 1.4, (0, 0, 0)); T.squash(a + 1.4, 1.0); T.hop(a + 1.6, .3, .35); T.at(a + 2.2, rz=180); T.face(a + 2.0, "neutral")
    a = st["tiko_wow"]; tele(T, a, 91.9, .1, 180, z=.12); cam(a, (91.9, 3.6, .7), (91.9, .1, 1.1), 26)
    T.face(a + .2, "shock"); T.look(a + .4, -20, -25); T.look(a + 1.8, -25, 25); T.look(a + 3.2, -30, 0); T.arms_up(a + .4)
    T.arms_up(nx["tiko_wow"] - .2, False)
    a = st["look_up"]; cam(a, (92.5, -.9, .35), (91.7, 9, 15), 17); T.look(a, -30, 0)
    T.lean(a + .8, -20, 0); T.lean(a + 1.6, -40, 0); T.lean(a + 2.2, -95, 0); T.at(a + 2.2, z=.12); T.at(a + 2.6, z=.12); sfx(a + 2.5, "bonk")
    T.face(a + 2.5, "shock"); T.lean(nx["look_up"] - .1, -95, 0)
    jump(TRK, a, 0, 0, -60)                                                        # the truck leaves for good
    a = st["car_gag"]; tele(T, a, 96, -.6, 0, z=.12); T.lean(a, 0, 0); T.look(a, 0, 0); T.face(a, "neutral")
    cam(a, (99.4, 1.6, 1.0), (96, -1.4, .8), 24)
    for (tp, i) in passes:
        if a < tp < nx["tiko_spin"]:
            sfx(tp - .2, "whoosh"); T.lean(tp - .1, 0, 0); T.lean(tp, -25, 0); T.lean(tp + .35, 0, 0)
            kr(T.scarf_tail, tp, (0, 0, -70)); kr(T.scarf_tail, tp + .5, (0, 0, 0))
    T.face(a + .6, "shock"); sfx(a + 2.0, "honk")
    a = st["tiko_spin"]; cam(a, (97.4, .8, .9), (96, -.6, .7), 30)
    for i in range(9): T.at(a + i * .25, rz=i * 120)
    T.at(a + 2.3, rz=0); T.face(a + .3, "shock"); T.lean(a + 2.4, 0, 18); T.lean(a + 2.7, 0, -18); T.lean(nx["tiko_spin"], 0, 0)
    a = st["tiko_beep"]; cam(a, (97.0, -1.9, .85), None, 30, follow=T, fz=.8); T.face(a, "angry"); sfx(a + .1, "honk")
    kr(T.arms[1], a + .3, (0, 0, 150)); kr(T.arms[1], a + .6, (0, 0, 120)); kr(T.arms[1], a + .9, (0, 0, 150)); kr(T.arms[1], nx["tiko_beep"], (0, 0, 10))
    T.face(a + 1.6, "sad")
    # ---------------- pigeons
    a = st["pigeon_line"]; tele(T, a, 101.5, .6, -90, z=.12); T.walk(a + .5, 103.2, 1.1, 2.5); T.face(a, "neutral")
    cam(a, (100.6, -1.0, 1.5), (104.6, 1.6, .5), 28)
    for k, p in enumerate(PG):
        for i in range(8): p.peck(a + .3 + i * .55 + k * .17)
    a = st["pigeon_gag"]; cam(a, (102.0, -.6, .55), (104.5, 1.5, .5), 26); T.at(a, rz=-110)
    for k, p in enumerate(PG):
        for i in range(7): p.peck(a + .2 + i * .6 + k * .13)
        kr(p.root, a + 1.0 + k * .3, (0, 0, face_to(p.root.location.x, p.root.location.y, 103.2, 1.1)))
    T.at(a + 1.2, rz=-60); T.at(a + 2.2, rz=-140); T.at(a + 3.2, rz=-90); T.face(a + 1.2, "happy"); T.face(a + 3.0, "neutral")
    PG[2].flap(a + 2.0, a + 2.8); sfx(a + 2.0, "flap")
    a = st["tiko_pigeon"]; cam(a, (102.4, -.9, .75), None, 34, follow=T, fz=.8); T.at(a, rz=-110); T.face(a, "happy"); T.face(nx["tiko_pigeon"] - 1.0, "sad")
    for i in range(6): PG[1].peck(a + .2 + i * .6)
    a = st["pigeon_head"]; cam(a, (103.4, -1.6, 1.2), (103.4, 1.1, .9), 30)
    PG[1].flap(a + .2, a + .9); sfx(a + .2, "flap"); x0, y0 = PG[1].root.location.x, PG[1].root.location.y
    kl(PG[1].root, a + .2, (x0, y0, .12)); kl(PG[1].root, a + .6, ((x0 + 103.2) / 2, (y0 + 1.1) / 2, 1.8)); kl(PG[1].root, a + .9, (103.2, 1.1, 1.25))
    ks(PG[1].root, a + .9, 1); ks(PG[1].root, a + .93, 0); ks(HEADP.root, a + .9, 0); ks(HEADP.root, a + .93, 1)
    T.squash(a + .95, .85); T.squash(a + 1.15, 1.0); T.face(a + 1.0, "shock"); T.look(a + 1.2, -15, 0)
    T.walk(a + 1.6, 104.8, .9, 1.8); T.face(a + 2.0, "smirk"); HEADP.flap(nx["pigeon_head"] - .6, nx["pigeon_head"])
    ks(HEADP.root, nx["pigeon_head"], 1); ks(HEADP.root, nx["pigeon_head"] + .05, 0)
    pjump(PG[1], nx["pigeon_head"], (105.1, 1.85, .12)); ks(PG[1].root, nx["pigeon_head"], 0); ks(PG[1].root, nx["pigeon_head"] + .05, 1)
    # ---------------- steam vent and fountain
    a = st["steam_gag"]; tele(T, a, 104.8, .9, -90, z=.12); T.look(a, 0, 0); cam(a, (105.5, -5.2, 2.6), (108, 1.8, 1.8), 24)
    T.walk(a + .2, MH[0], MH[1], 1.0); T.face(a + 1.2, "shock")
    for i in range(8):
        pf = sphere((MH[0], MH[1], .3), (.4, .4, .4), (.95, .95, 1), seg=10, rough=.6, emit=.2); s0 = tuple(pf.scale)
        t0 = a + 1.25 + i * .08; ks(pf, 0, 0); ks(pf, t0, 0); ks(pf, t0 + .1, s0); kl(pf, t0, (MH[0], MH[1], .3))
        kl(pf, t0 + 1.0, (MH[0] + .3 * math.sin(i), MH[1] + .2 * math.cos(i), 2.5 + .4 * i)); ks(pf, t0 + .8, tuple(v * 2.2 for v in s0)); ks(pf, t0 + 1.1, 0)
    sfx(a + 1.2, "steam"); T.squash(a + 1.25, .75); T.at(a + 1.3, MH[0], MH[1], .12); T.at(a + 2.2, 107.5, 1.8, 3.6); T.squash(a + 1.5, 1.15)
    for A in T.arms: kr(A, a + 1.6, (0, 0, A["side"] * 150))
    a = st["tiko_fly"]; cam(a, (106.5, -2.5, 2.8), None, 30, follow=T, fz=.6); T.face(a, "laugh")
    for i in range(8):
        for A in T.arms: kr(A, a + i * .2, (0, 0, A["side"] * (150 if i % 2 else 100)))
    T.at(a + 1.2, 108.4, 2.6, 3.9); T.face(a + 1.6, "shock"); T.at(nx["tiko_fly"] - .1, BN[0], BN[1], .6); sfx(nx["tiko_fly"] - .1, "boing")
    T.arms_up(nx["tiko_fly"], False); T.squash(nx["tiko_fly"] - .05, .75); T.squash(nx["tiko_fly"] + .2, 1.0)
    a = st["fountain_gag"]; tele(T, a, FT[0] - .3, FT[1] - 2.35, 180, z=.12); T.face(a, "happy"); cam(a, (110.0, 3.6, 1.3), (112.9, 5.0, 1.0), 30)
    T.lean(a + .5, 25, 0); wb = sphere((FT[0], FT[1], 2.2), (.12, .12, .12), (.6, .85, 1), seg=8, emit=.4); ks(wb, 0, 0); ks(wb, a + 1.2, 0); ks(wb, a + 1.25, 1)
    kl(wb, a + 1.2, (FT[0], FT[1], 2.2)); kl(wb, a + 1.6, (FT[0] - .3, FT[1] - 2.0, 1.1)); ks(wb, a + 1.6, 1); ks(wb, a + 1.65, 0)
    splash(a + 1.62, FT[0] - .3, FT[1] - 2.2, n=8, big=.5, z=1.0)
    T.face(a + 1.65, "shock"); T.lean(a + 1.7, -15, 0); T.shake(a + 2.0, 1.0, 10); T.face(a + 3.0, "laugh"); T.lean(nx["fountain_gag"], 0, 0)
    # ---------------- lost and lonely (dusk)
    a = st["tiko_sad"]; tele(T, a, BN[0], BN[1] - .05, 0, z=.6); T.face(a, "sad"); T.look(a, 18, 0); T.lean(a, 10, 0)
    cam(a, (BN[0], -.8, 1.4), (BN[0], BN[1], 1.1), 30, loc2=(BN[0], .4, 1.2), t2=nx["tiko_sad"])
    a = st["tiko_alone"]; cam(a, (BN[0] + .6, 1.6, 1.0), None, 38, follow=T, fz=.9); T.look(a, 5, 0); T.look(a + 1.5, -10, 15); T.look(nx["tiko_alone"], 5, 0)
    a = st["tummy"]; cam(a, (BN[0] - .7, 1.7, .9), None, 36, follow=T, fz=.8); sfx(a + .3, "rumble")
    for i in range(6): T.squash(a + .3 + i * .18, 1.08 if i % 2 else .94)
    T.squash(a + 1.5, 1.0); T.face(a + .5, "shock"); T.face(a + 1.6, "sad")
    for k, p in enumerate(PG): pjump(p, a, (BN[0] + 1.6 + .5 * k, BN[1] - 1.2 + .2 * (k % 2), .12))
    for k, p in enumerate(PG):
        for i in range(5): p.peck(a + .2 + i * .5 + k * .1)
    a = st["tiko_crumb"]; cam(a, (BN[0] + .2, 1.9, 1.15), None, 40, follow=T, fz=.9); T.look(a + .2, 10, -25); T.look(nx["tiko_crumb"], 10, 0)
    # ---------------- Bo and Snap take the bus
    a = st["meanwhile"]; tele(B, a, 86.0, .7, 0, z=.12); tele(S, a, 84.6, .9, 0, z=.12); tele(T, a, 0, 0, 0, z=-40)
    jump(BUS, a, 66, -2.4, 0, 0); place(BUS, a + 3.6, 87.8, -2.4, 0); place(BUS, nx["meanwhile"], 87.8, -2.4, 0); sfx(a + .3, "vroom")
    B.face(a, "determined"); S.face(a, "neutral"); cam(a, (80.5, 2.4, 2.4), (87, -1.2, 1.8), 24)
    for k, p in enumerate(PG): pjump(p, a, (101.5 + .9 * k, 1.3 + .55 * (k % 2), .12))
    a = st["bus_gag"]; tele(B, a, 91.0, .05, 0, z=.12); tele(S, a, 91.1, 1.3, 0, z=.12); cam(a, (94.8, 2.4, 1.9), (91, -.6, 1.7), 26)
    B.squash(a + .3, .85); B.face(a + .3, "shock")
    for i in range(5): S.lean(a + .5 + i * .35, 25 if i % 2 else 5, 0); B.squash(a + .5 + i * .35, .8 if i % 2 else .9)
    for A in S.arms: kr(A, a + .5, (-90, 0, A["side"] * 10))
    S.face(a + .5, "determined")
    a = st["bo_stuck"]; cam(a, (93.0, .2, 2.6), None, 36, follow=B, fz=2.4); B.at(a, rz=-35); B.face(a, "smirk"); B.squash(a, .88)
    B.squash(nx["bo_stuck"] - .3, .88); B.squash(nx["bo_stuck"] - .15, 1.1); B.at(nx["bo_stuck"] - .15, y=-1.2); sfx(nx["bo_stuck"] - .15, "boing")
    for A in S.arms: kr(A, nx["bo_stuck"], (0, 0, A["side"] * 10))
    a = st["bus_ride"]; bx0, bx1 = 84.0, 118.0
    place(BUS, a - 1 / FPS, 87.8, -2.4, 0); place(BUS, a, bx0, -2.4, 0); place(BUS, nx["snap_window"], bx1 + 8 * 1.0, -2.4, 0)
    def ride(ch, dx, dy, rz):
        tele(ch, a, bx0 + dx, -2.4 + dy, rz, z=.15); kl(ch.root, nx["snap_window"], (bx1 + 8 + dx, -2.4 + dy, .15))
    ride(B, -1.0, .45, 180); ride(S, 1.2, .55, 180); B.at(a, z=-.35); B.at(nx["snap_window"], z=-.35); S.at(a, z=.45); S.at(nx["snap_window"], z=.45); B.squash(a, 1.0); B.face(a, "determined"); S.face(a, "neutral"); B.look(a, -5, 0)
    cam(a, (bx0 - 1.0, 3.6, 2.4), None, 30, follow=B, fz=2.4, loc2=(bx1 + 7.0, 3.6, 2.4), t2=nx["snap_window"]); sfx(a, "vroom")
    a = st["snap_window"]; S.face(a, "laugh"); B.face(a, "happy")
    a = st["bo_shout"]; tele(B, a, 101.5, -.2, 0, z=.12); tele(S, a, 100.0, .1, 10, z=.12); jump(BUS, a, 0, 0, -60)
    cam(a, (101.0, -3.2, 2.0), None, 32, follow=B, fz=2.5); B.face(a, "determined")
    for A in B.arms: kr(A, a + .2, (-60, 0, A["side"] * 60))
    a = st["echo_gag"]; cam(a, (97.5, -.6, 2.6), (102.5, 1.5, 2.2), 24); sfx(a + .1, "flap")
    for A in B.arms: kr(A, a + .2, (0, 0, A["side"] * 10))
    for k, p in enumerate(PG):
        p.flap(a + .1 + k * .1, nx["pigeon_follow"]); x0, y0 = 101.5 + .9 * k, 1.3 + .55 * (k % 2)
        kl(p.root, a + .1 + k * .1, (x0, y0, .12)); kl(p.root, a + 1.4 + k * .1, (x0 + 2, y0 + 1, 3.5 + k * .3))
        kr(p.root, a + .1, (0, 0, -90))
    B.face(a + .3, "shock"); S.face(a + .3, "shock"); B.look(a + .5, -20, 0); S.look(a + .5, -20, 0); B.look(nx["echo_gag"], 0, 0); S.look(nx["echo_gag"], 0, 0)
    a = st["snap_idea"]; cam(a, (100.6, -2.6, 1.6), None, 36, follow=S, fz=1.4); S.face(a, "smirk"); S.at(a, rz=-20)
    kr(S.arms[1], a + .4, (0, 0, 140)); kr(S.arms[1], nx["snap_idea"] - .2, (0, 0, 10))
    a = st["pigeon_follow"]; cam(a, (99.5, -2.8, 2.4), (106, 1.2, 2.0), 24, tgt2=(108, 1.2, 2.2), t2=nx["pigeon_follow"])
    for k, p in enumerate(PG): kl(p.root, nx["pigeon_follow"] - .1, (110 + k, 3 + .5 * k, 4 + .3 * k)); pjump(p, nx["pigeon_follow"], (0, 60, -40))
    B.walk(a + .1, 105, .2, 3.2, steps_per_s=4, bounce=.12); S.walk(a + .1, 103.8, .7, 3.2, steps_per_s=5, bounce=.08)
    B.face(a, "determined"); S.face(a, "neutral")
    a = st["snap_sorry"]; tele(S, a, 103.8, .7, -90, z=.12); cam(a, (101.8, -.6, 1.3), None, 38, follow=S, fz=1.4); S.face(a, "sad"); S.look(a, 15, 0)
    S.lean(a, 10, 0); S.look(nx["snap_sorry"], 0, 0); S.lean(nx["snap_sorry"], 0, 0)
    # ---------------- Tiko's idea: the scarf flag
    a = st["tiko_think"]; tele(T, a, BN[0], BN[1] - .05, 0, z=.6); T.face(a, "sad"); T.look(a, 10, 0); T.lean(a, 0, 0)
    tele(B, a, *OFFP[:2], 0, z=OFFP[2]); tele(S, a, OFFP[0] + 3, OFFP[1], 0, z=OFFP[2])
    cam(a, (BN[0] - 2.5, -1.6, 2.0), (BN[0], BN[1], 1.0), 28, loc2=(BN[0] - 1.2, .4, 1.4), t2=nx["tiko_think"])
    T.look(a + 3.5, -10, 0); T.face(a + 4.0, "neutral")
    a = st["tiko_idea"]; cam(a, (BN[0] + .2, 1.5, 1.2), None, 36, follow=T, fz=.9); T.face(a, "shock"); T.face(a + .6, "happy")
    T.hop(a + .3, .4, .4); kr(T.arms[0], a + .9, (0, 0, -150)); kr(T.arms[0], nx["tiko_idea"] - .2, (0, 0, -10))
    a = st["climb"]; tele(T, a, LP[0], LP[1] - .45, 0, z=.12); T.face(a, "determined")
    cam(a, (LP[0] - 3.2, -3.6, 2.6), (LP[0], LP[1], 2.0), 24, tgt2=(LP[0], LP[1], 4.6), t2=nx["climb"])
    for i in range(9):
        t_ = a + .3 + i * .55; T.at(t_, z=.12 + i * .56); T.squash(t_, .9); T.squash(t_ + .15, 1.05)
        for A in T.arms: kr(A, t_, (0, 0, A["side"] * (160 if i % 2 else 130)))
    T.face(a + 4.0, "happy")
    flag = empty((LP[0], LP[1] - .05, 5.35)); cube((0, -.55, 0), (.04, .55, .18), Tiko.SCARF, flag, bevel=.02); ks(flag, 0, 0); ks(flag, nx["climb"] - .3, 0); ks(flag, nx["climb"] - .2, 1)
    ks(scarf, 0, 1); ks(scarf, nx["climb"] - .3, 1); ks(scarf, nx["climb"] - .25, 0)
    for i in range(int((nx["reunion"] - nx["climb"]) / .3)): kr(flag, nx["climb"] + i * .3, (0, 15 if i % 2 else -15, 30 if i % 2 else -10))
    ks(flag, nx["reunion"] - .2, 1); ks(flag, nx["reunion"] - .1, 0); ks(scarf, nx["reunion"] - .1, 0); ks(scarf, nx["reunion"], 1)
    a = st["flag_line"]; tele(T, a, LP[0], LP[1] - .45, 0, z=4.6); cam(a, (LP[0] - 2.0, -1.8, .8), (LP[0], LP[1], 4.8), 24)
    T.wave(a + .5, 1, 5); T.face(a, "happy")
    a = st["snap_spot"]; tele(B, a, 104.5, .3, -95, z=.12); tele(S, a, 104.0, -.6, -100, z=.12); cam(a, (106.2, -2.4, 1.5), None, 34, follow=S, fz=1.4)
    S.face(a, "shock"); S.face(a + 1.0, "happy"); kr(S.arms[0], a + .4, (0, 0, -150)); B.face(a + 1.5, "happy")
    a = st["run"]; cam(a, (108, -4.5, 2.2), (106, .3, 1.5), 26, tgt2=(113.5, .8, 1.5), t2=nx["run"]); kr(S.arms[0], a, (0, 0, -10))
    B.walk(a + .1, 114.6, .6, 2.8, steps_per_s=5, bounce=.2); S.walk(a + .1, 113.6, -.2, 2.8, steps_per_s=6, bounce=.1)
    a = st["reunion"]; cam(a, (112.6, -3.4, 2.4), (115.6, 1.6, 2.0), 26); B.at(a, rz=-60); S.at(a, rz=-60)
    T.at(a + .3, z=4.6); T.at(a + 1.3, z=.12); sfx(a + .4, "whoosh"); T.hop(a + 1.4, .4, .4, x1=115.9, y1=1.4)
    T.face(a + 1.5, "laugh"); B.face(a + 1.6, "laugh"); S.face(a + 1.6, "happy")
    HG = face_to(115.0, .8, 112.6, -3.4); B.at(a + 2.4, 115.0, .8, .12, HG)
    for A in B.arms: kr(A, a + 2.6, (-70, 0, A["side"] * -20))
    T.at(a + 2.6, 114.5, -.05, 1.5, HG)
    a = st["bo_hug"]; cam(a, (116.6, -1.8, 2.3), (115.0, .45, 2.0), 32); T.face(a, "laugh"); B.face(a, "happy")
    B.shake(a + .4, 1.0, 5)
    a = st["group_hug"]; S.walk(a, 113.7, .5, .6); S.at(a + .7, rz=HG); S.face(a + .8, "happy")
    for A in B.arms: kr(A, a + .9, (-80, 0, A["side"] * -35))
    S.squash(a + 1.1, .8); S.face(a + 1.2, "shock"); S.squash(nx["group_hug"] - .2, 1.0); S.face(nx["group_hug"] - .2, "laugh")
    a = st["snap_apology"]; tele(S, a, 114.0, -.6, -40, z=.12); cam(a, (115.0, -2.8, 1.5), None, 36, follow=S, fz=1.4)
    for A in B.arms: kr(A, a, (0, 0, A["side"] * 10))
    T.at(a, 115.6, .2, .12, -40); S.face(a, "sad"); S.face(a + 2.0, "smirk")
    # ---------------- the ride home (sunset) and the bus interior
    a = st["home"]; weather(a - 1 / FPS, DAY); weather(a, DUSK); jump(BUS, a, -36, -4.5, 0, 0); place(BUS, nx["home"], 10, -4.5, 0); sfx(a + .2, "vroom")
    for ch in (T, B, S): tele(ch, a, 0, 0, 0, z=-40)
    cam(a, (-4, -18, 3.2), (-20, -4.5, 1.6), 26, tgt2=(6, -4.5, 1.6), t2=nx["home"])
    a = st["snore_gag"]; tele(B, a, 150.6, .95, 0, z=.0); tele(S, a, 149.0, .95, 0, z=.0); tele(T, a, 152.2, .95, 0, z=.2)
    for ch in (B, S, T): ch.squash(a, 1.0)
    cam(a, (150.4, -3.6, 1.8), (150.4, .9, 1.9), 30)
    _lid(B, a, 0.0); B.face(a, "neutral"); _lid(B, a + .01, 0.0); T.face(a, "happy"); S.face(a, "neutral")
    for i in range(6):
        t_ = a + .3 + i * .6; B.squash(t_, 1.06 if i % 2 else .97)
        if i % 2: sfx(t_, "snore")
    B.lean(a + 2.0, 0, 0); B.lean(a + 3.0, 0, -28); S.squash(a + 3.1, .78); S.lean(a + 3.1, 0, -15); S.face(a + 3.1, "shock")
    a = st["snap_squish"]; cam(a, (149.4, -2.0, 1.4), (149.2, .9, 1.4), 34); S.face(a + .4, "angry"); S.face(a + 1.8, "sad")
    for i in range(4): sfx(a + .4 + i * .7, "snore")
    _lid(B, nx["snap_squish"] - 1 / FPS, 0.0); _lid(B, nx["snap_squish"], 1.0)
    # ---------------- home again: moral, pigeon gag, teaser
    a = st["moral"]; B.lean(a, 0, 0); S.lean(a, 0, 0); S.squash(a, 1.0); weather(a - 1 / FPS, DUSK); weather(a, DAY)
    tele(T, a, -.2, 1.0, 0); tele(B, a, 1.9, 1.6, -15); tele(S, a, -2.0, 1.4, 15)
    for ch in (T, B, S): ch.face(a, "happy")
    cam(a, (0, -2.6, 1.5), (.0, 1.6, 1.3), 28, loc2=(0, -7.5, 2.6), t2=nx["moral"])
    for ch in (T, B, S): ch.arms_up(a + 1.5); ch.hop(a + 1.5, .35)
    for ch in (T, B, S): ch.arms_up(nx["moral"] - .2, False)
    a = st["pigeon_end"]; cam(a, (2.6, -2.2, 2.6), None, 34, follow=B, fz=2.6); ks(BOP.root, a - .3, 0); ks(BOP.root, a - .25, 1); sfx(a - .3, "flap")
    BOP.flap(a - .3, a + .3); B.face(a + .2, "shock"); B.look(a + .5, -20, 0); B.face(a + 1.6, "laugh"); T.face(a + 1.6, "laugh")
    for i in range(4): BOP.peck(a + .8 + i * .5)
    a = st["tease"]; tele(T, a, -1.0, -1.0, 0); cam(a, (-1.0, -3.6, 1.0), (-1.0, -1.0, 1.0), 30, loc2=(-1.0, -3.0, 1.0), t2=nx["tease"])
    T.face(a + .6, "shock"); T.look(a + .6, -25, 0); sfx(a + 3.6, "stomp"); sfx(a + 4.6, "stomp"); T.face(a + 4.0, "scared")
    rs = random.Random(9)
    for i in range(45):
        x0, y0 = -1 + rs.uniform(-3.5, 3.5), -1 + rs.uniform(-2, 3); z0 = rs.uniform(3, 6)
        fl = sphere((x0, y0, z0), (.05, .05, .05), (1, 1, 1), seg=6, emit=.6); s0 = tuple(fl.scale)
        ks(fl, 0, 0); ks(fl, a - .05, 0); ks(fl, a, s0); kl(fl, a, (x0, y0, z0)); kl(fl, nx["tease"], (x0 + .5, y0, z0 - 4.5))
        ks(fl, nx["tease"] - .05, s0); ks(fl, nx["tease"], 0)
    a = st["end"]; e1 = text("SUBSCRIBE", (200, 0, 3.0), 1.5, (1, .18, .08), emit=.4); e2 = text("Next: The Snow Monster!", (200, 0, 1.3), .8, (1, 1, 1), emit=.8)
    show(e1, a + .1, pop=.4); show(e2, a + .7, pop=.4); sfx(a + .1, "boing"); cam(a, (200, -12, 2.4), (200, 0, 2.3), 35)
    mood(0, "hope"); mood(st["title"], "theme"); mood(st["morning"], "happy"); mood(st["prank_line"], "sneaky"); mood(st["truck_go"], "action")
    mood(st["city_arrive"], "happy"); mood(st["car_gag"], "funny"); mood(st["pigeon_line"], "funny"); mood(st["tiko_sad"], "sad")
    mood(st["meanwhile"], "action"); mood(st["bus_gag"], "funny"); mood(st["bo_shout"], "tense"); mood(st["tiko_think"], "hope")
    mood(st["climb"], "triumph"); mood(st["run"], "action"); mood(st["reunion"], "triumph"); mood(st["home"], "happy")
    mood(st["snore_gag"], "funny"); mood(st["moral"], "hope"); mood(st["pigeon_end"], "funny"); mood(st["tease"], "tense")
    CUES["rain"] = []
    finish(END, "sbb03-city")
