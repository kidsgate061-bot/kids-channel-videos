# Small But Brave, Ep 1: "Tiny Hedgehog vs the Giant Storm". exec'd by tiko3d.py (shares its namespace).
# Shot timing follows the narration: WORK/timing.json (made by tools/narrate.py from episodes/sbb01-storm/script.json).
HH, HR, HC = 4.0, 9.0, (0, 18)
def hz(x, y): return HH * math.sqrt(max(0, 1 - ((x - HC[0]) ** 2 + (y - HC[1]) ** 2) / HR ** 2))
OFF = (0, 0, -200)

def cam(t, loc, tgt, lens=35, loc2=None, tgt2=None, t2=None, follow=None, fz=1.0):
    c = bpy.data.cameras.new("c"); c.lens = lens; c.clip_end = 300; c.clip_start = .05
    o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); o.location = loc
    g = empty((0, 0, fz), follow.root) if follow else empty(tgt)
    if follow: g.scale = (1, 1, 1)
    tc = o.constraints.new("TRACK_TO"); tc.target = g; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    if loc2 or tgt2:
        if loc2: kl(o, t, loc); kl(o, t2, loc2)
        if tgt2 and not follow: kl(g, t, tgt); kl(g, t2, tgt2)
    m = sc.timeline_markers.new("s", frame=F(t)); m.camera = o
    return o

def hold_key(o, path, t, val, constant=True):
    setattr(o, path, val) if not isinstance(o, bpy.types.NodeSocket) else None
    o.keyframe_insert(path, frame=F(t))

def ep_storm():
    WORK = OUT
    tm = json.load(open(os.path.join(WORK, "timing.json"))); L = tm["lines"]; END = tm["duration"] + 1.5
    ids = [l.get("id") for l in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1]))),
                                                     "episodes", "sbb01-storm", "script.json")))["lines"]]
    st = {k: L[i]["start"] for i, k in enumerate(ids)}; en = {k: L[i]["end"] for i, k in enumerate(ids)}
    nx = {k: (L[i + 1]["start"] if i + 1 < len(L) else END) for i, k in enumerate(ids)}
    st["hook"] = 0
    who = {}
    sj = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1]))), "episodes", "sbb01-storm", "script.json")))
    for l in sj["lines"]: who[l["id"]] = l.get("who")

    # ---------------- world & weather
    bg = world((.35, .65, 1), 1.0); sun, fill = lights(3.2, 300)
    SUNNY, STORM = ((.35, .65, 1), 1.0, 3.2), ((.16, .18, .26), .75, 1.0)
    def weather(t, w):
        bg.inputs["Color"].default_value = (*w[0], 1); bg.inputs["Color"].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t))
    def flash(t, base=STORM):
        weather(t - .05, base); bg.inputs["Strength"].default_value = 3.5; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Color"].default_value = (.8, .85, 1, 1); bg.inputs["Color"].keyframe_insert("default_value", frame=F(t))
        sun.energy = 6; sun.keyframe_insert("energy", frame=F(t)); weather(t + .2, base); sfx(t, "thunder")
    weather(0, STORM); weather(st["title"] - .05, STORM); weather(st["title"], SUNNY)
    weather(st["clouds"] - .5, SUNNY); weather(st["storm_hits"] + .5, STORM)
    weather(st["saved"] + 1.5, STORM); weather(st["sun"], SUNNY)
    for t in (1.6, 4.6, st["storm_hits"] + 1.2, st["storm_hits"] + 3.6, st["thunder"] + .3, st["thunder"] + 1.4,
              st["tiko_house"] + .5, st["snap_fail2"] + 2.5, st["dark"] + 3.0, st["climb"] + 2.0, st["roll_line"] + .4):
        flash(t)

    # ---------------- set
    forest(avoid=lambda x, y: (x - HC[0]) ** 2 + (y - HC[1]) ** 2 < (HR + 1.5) ** 2 or (abs(x) < 9 and y < 11))

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(*HC, 0)); hill = bpy.context.object
    hill.scale = (HR, HR, HH); assign(hill, mat((.24, .58, .16), .85))
    for p in hill.data.polygons: p.use_smooth = True
    th = tiko_house(-4.5, 6.8)
    den = empty((5.2, 4.6, 0)); sphere((0, 0, 0), (1.5, 1.4, 1.1), (.55, .3, .12), den, seg=20, rough=.9)
    sphere((0, -1.15, .35), (.45, .2, .5), (.05, .03, .02), den, seg=14)
    text("SNAP", (0, -1.45, 1.05), .3, (1, .9, .3), rot=(90, 0, 0)).parent = den
    for x in range(-2, 3):
        sphere((x * .3 + 5.2, 3.3, .05), (.08, .08, .05), (1, .9, .3), seg=8)
    # rock + dry old riverbed on the hill
    RK = (-3.0, 10.0); rk_z = hz(*RK) + .9
    rock = empty((RK[0], RK[1], rk_z)); sphere((0, 0, 0), (1.1, 1.0, .95), (.5, .5, .52), rock, seg=20, rough=.9)
    for d in [(.4, -.7, .3), (-.5, -.6, -.2), (.2, -.8, -.4)]:
        sphere(d, (.25, .1, .2), (.4, .4, .42), rock, seg=10, rough=.9)
    BEDX = [-4.2 - i * .5 for i in range(30)]; riv = []
    for i, x in enumerate(BEDX):
        z0, z1 = hz(x + .25, 10), hz(x - .25, 10); ang = math.degrees(math.atan2(z0 - z1, .5))
        cube((x, 10, (z0 + z1) / 2 + .02), (.27, .8, .02), (.45, .3, .15), bevel=0, rot=(0, math.radians(-ang), 0))
        w = cube((x, 10, (z0 + z1) / 2 + .06), (.27, .7, .02), (.15, .45, .85), bevel=0, rot=(0, math.radians(-ang), 0)); riv.append(w)
    # flood water
    WATER = mat((.12, .42, .78), .04)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2.5, .02)); flood = bpy.context.object; assign(flood, WATER)
    def fl(t, yc, sy, z): kl(flood, t, (0, yc, z)); ks(flood, t, (70, sy, 1))
    fl(0, -2.5, .9, .02); fl(st["stream"], -2.5, .9, .02); fl(nx["stream"], -.5, 5, .22)
    fl(st["snap_fail2"] + .5, -.5, 5, .22); fl(st["snap_stuck"], .75, 7.6, .3)
    fl(st["saved"] + .5, .75, 7.6, .3); fl(st["sun"], -2.5, .9, .02)
    for i, w in enumerate(riv):
        sv = tuple(w.scale); ks(w, 0, 0); ks(w, st["rock_moves"] + 4 + i * .2, 0); ks(w, st["rock_moves"] + 4.3 + i * .2, sv)
    # clouds (storm) + rainbow
    clouds = empty((0, 0, 0)); random.seed(5)
    for i in range(26):
        x, y, z = random.uniform(-30, 30), random.uniform(14, 40), random.uniform(10, 15)
        sphere((x, y, z), (random.uniform(3, 6), 3, random.uniform(1.5, 2.5)), (.16, .17, .21), clouds, seg=14, rough=1)
    def cl(t, s): ks(clouds, t, s)
    cl(0, 1); cl(st["title"] - .05, 1); cl(st["title"], .001); cl(st["clouds"] - .3, .001); cl(nx["clouds"] + 4, 1)
    cl(st["saved"] + 2, 1); cl(st["sun"] + 1.5, .001)
    bow = empty((0, 34, -2))
    for k, c in enumerate([(1, .1, .1), (1, .5, .05), (1, .95, .1), (.15, .8, .2), (.15, .4, 1), (.55, .2, .9)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=16 - k * .55, minor_radius=.28, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
        t_ = bpy.context.object; t_.parent = bow; assign(t_, mat(c, .5, emit=1.2))
    show(bow, st["sun"] + .3, s=1, pop=1.2)
    # rain: hook + storm
    def rain(f0, f1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=.009, depth=.5, location=OFF); stk = bpy.context.object
        assign(stk, mat((.72, .78, .9), .2, emit=.8))
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, 10)); em = bpy.context.object; em.scale = (34, 30, 1)
        ps = em.modifiers.new("rain", "PARTICLE_SYSTEM").particle_system; ps.seed = int(f0) + 1; pst = ps.settings
        pst.count = int((f1 - f0) / FPS * 3200); pst.frame_start = f0; pst.frame_end = f1; pst.lifetime = 22
        pst.normal_factor = 0; pst.object_align_factor = (0, 0, -11); pst.render_type = "OBJECT"; pst.instance_object = stk
        pst.particle_size = 1; pst.use_rotations = False; pst.phase_factor = 0
        pst.use_emit_random = True; pst.effector_weights.gravity = 0; em.show_instancer_for_render = False
    rain(-40, F(st["title"]) - 34); rain(F(st["storm_hits"]), F(st["saved"] + 2))

    # ---------------- cast
    T = Tiko((-1, .5, 0), .9); B = Bo((1.6, 1.0, 0), 1.0); S = Snap((-9, .3, 0), .95)
    C = {"tiko": T, "bo": B, "snap": S}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    def tele(ch, t, x, y, rz=0, z=None):
        z = hz(x, y) if z is None and ((x - HC[0]) ** 2 + (y - HC[1]) ** 2) < HR ** 2 else (z or 0)
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    # hook: Tiko on the hilltop in the storm
    tele(T, 0, -1, 15.5, 0); tele(B, 0, 12, 40, 0, z=0); S.at(0, -9, .3, 0, 0)
    cam(0, (-1, 9.5, 2.2), (-1, 15.5, 4.6), 40, loc2=(-1, 11.5, 3.0), t2=nx["hook"])
    T.look(0, -8); T.look(3, -8, 0, 6); T.arms_up(3.5); T.arms_up(5.5, False)
    kr(T.scarf_tail, 0, (0, 0, 0))
    for i in range(16): kr(T.scarf_tail, i * .45, (0, 0, 35 if i % 2 else 55))
    # title card (far off-set)
    t1 = text("SMALL BUT BRAVE", (100, 0, 3.6), 1.7, (1, .18, .08), emit=.35)
    t2 = text("Episode 1:  The Giant Storm", (100, 0, 1.6), .75, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .2, pop=.4); show(t2, st["title"] + .9, pop=.4); sfx(st["title"] + .2, "boing")
    cam(st["title"], (100, -12, 2.8), (100, 0, 2.7), 35, loc2=(100, -10.5, 2.8), t2=nx["title"])
    mood(0, "storm"); mood(st["title"], "theme"); mood(st["morning"], "happy")
    # morning
    a = st["morning"]; tele(T, a, -4.5, 5.2, 0, z=0); tele(B, a, 9, 1.2, -90, z=0)
    cam(a, (0, -10, 2.6), (-1, 2, 1.2), 32, loc2=(-.5, -7.5, 1.9), tgt2=(-1, 1.5, .9), t2=nx["morning"])
    T.walk(a + .8, -1, .5, 4.0); T.at(a + 5.2, rz=0); T.hop(a + 5.4)
    a = st["tiko_hi"]; cam(a, (-1, -2.2, .85), None, 40, follow=T, fz=.85); T.wave(a + .2); T.hop(a + .3, .35)
    a = st["bo_in"]; cam(a, (1.5, -8, 2.0), (2.5, 1, 1.6), 32); B.walk(a + .3, 1.6, 1.0, 4.2); B.at(a + 4.7, rz=0)
    T.look(a + 1, 0, -40); T.look(nx["bo_in"], 0, 0)
    a = st["bo_hi"]; cam(a, (-2.4, -2.8, 1.3), (1.4, 1, 2.3), 32); B.wave(a + .2, 1); kr(B.head, a + .1, (0, 8, 0)); kr(B.head, a + 2, (0, -6, 0))
    pot = empty((0, -.2, -.95), B.arms[0]); cyl((0, 0, 0), .2, .32, (1, .7, .05), parent=pot); cyl((0, 0, .18), .22, .05, (.9, .9, .9), parent=pot)
    show(pot, a + .3, nx["bo_hi"] - .1); kr(B.arms[0], a + .3, (-55, 0, 0)); kr(B.arms[0], nx["bo_hi"], (0, 0, -10))
    a = st["snap_in"]; cam(a, (-3, -6.5, 1.5), (-3.2, .2, 1.1), 32, loc2=(-2.8, -5.5, 1.5), t2=nx["snap_in"])
    S.walk(a + .4, -2.8, .3, 4.2, steps_per_s=3); S.at(a + 4.8, rz=15); S.swish(a, nx["snap_in"])
    a = st["snap_hi"]; cam(a, (-2.2, -2.7, 1.55), None, 40, follow=S, fz=1.35)
    S.lean(a, -8, 0); kr(S.head, a + .3, (8, -10, 0)); S.swish(a, nx["snap_hi"]); S.lean(nx["snap_hi"], 0, 0)
    for A in S.arms: kr(A, a + .2, (-40, 0, A["side"] * 30))
    a = st["tiko_look"]; cam(a, (-.7, -2.3, .55), (-1, .5, 1.25), 32); T.look(a, 0, 0); T.look(a + 1.2, 28, 0)
    for p_ in T.pupils: kl(p_, a + 1.2, (p_["x0"], p_.location.y, p_["z0"] + .03))
    a = st["clouds"]; cam(a, (0, -14, .6), (0, 25, 12), 20, loc2=(0, -15, .5), t2=nx["clouds"])
    a = st["tiko_warn"]; cam(a, (.2, -4.8, 1.3), (.3, .9, 1.4), 30); T.look(a, 15, 20); kr(T.arms[1], a + .2, (0, 0, 120)); kr(T.arms[1], nx["tiko_warn"], (0, 0, 10))
    B.look(a + .5, 25, 0); B.look(nx["tiko_warn"], 0, 0); B.at(a, rz=-20)
    a = st["snap_laugh"]; cam(a, (-3.2, -3.4, 1.4), None, 34, follow=S, fz=1.2)
    for i in range(10): S.lean(a + .2 + i * .22, -14 if i % 2 else -4, 0)
    S.lean(nx["snap_laugh"], 0, 0); kr(S.head, a, (-15, 0, 0)); kr(S.head, nx["snap_laugh"], (0, 0, 0))
    a = st["storm_hits"]; cam(a, (0, -11, 3.2), (0, 2, 1.5), 26, loc2=(0, -9, 2.6), t2=nx["storm_hits"])
    for ch, d in ((T, 1), (B, 1), (S, 1)): ch.lean(a + 1, 0, -12); ch.lean(nx["storm_hits"], 0, 0)
    S.walk(a + 2.5, 2.8, 2.9, 2.4); T.walk(a + 2.8, -1, 2.8, 2.0); B.walk(a + 2.6, 1.2, 3.1, 2.2)
    T.at(nx["storm_hits"] - .1, rz=0); B.at(nx["storm_hits"] - .1, rz=0); S.at(nx["storm_hits"] - .1, rz=0)
    a = st["thunder"]; cam(a, (1.2, -2.6, 2.0), (1.2, 3.1, 2.2), 28); B.hop(a + .3, 1.0, .6); B.arms_up(a + .35); B.arms_up(nx["thunder"] + 2, False)
    a = st["bo_scared"]; cam(a, (1.6, -1.8, 2.3), None, 34, follow=B, fz=2.3); B.shake(a, 2.8, 5)
    for p_ in B.pupils: ks(p_, a, .6); ks(p_, nx["bo_scared"], 1)
    a = st["stream"]; cam(a, (5, -7.5, 1.0), (0, -1, 0), 26, loc2=(4.5, -6.5, 1.6), tgt2=(0, 1, .2), t2=nx["stream"]); sfx(a + .5, "water")
    a = st["tiko_house"]; cam(a, (-1.2, .9, .75), None, 34, follow=T, fz=.9); T.look(a, 0, 0); T.arms_up(a + .8); T.arms_up(nx["tiko_house"], False)
    T.hop(a + 1.6, .3, .4)
    a = st["bo_try"]; cam(a, (5, -1.2, 2.2), (.8, 2.3, 1.2), 30); B.walk(a + .5, .8, 2.2, 2.0); B.at(a + 2.6, rz=0)
    B.arms_up(a + 2.7); B.arms_up(nx["bo_try"], False)
    a = st["bo_fail"]; cam(a, (5.5, -1.5, 2.0), (.8, 2.4, .8), 28)
    B.squash(a + .3, .75); B.at(a + .3, .8, 2.2, -.4); B.at(a + 1.3, .8, 2.2, -.4)
    B.at(a + 1.8, .9, 3.6, .2); kr(B.root, a + 1.3, (0, 0, 0)); kr(B.root, a + 1.8, (-25, 0, 0)); kr(B.root, a + 2.6, (0, 0, 0))
    B.at(a + 2.6, .9, 3.6, 0); B.squash(nx["bo_fail"], 1); sfx(a + .3, "splash"); sfx(a + 1.6, "splash")
    random.seed(21)
    for i in range(14):
        dx, dy = random.uniform(-1.2, 1.2), random.uniform(-.8, .4)
        d = sphere((.8 + dx, 2.1 + dy, .4), (.15, .15, .15), (.85, .93, 1), seg=10, rough=.05)
        ks(d, 0, 0); ks(d, a + .25, 0); ks(d, a + .4, 1); kl(d, a + .25, (.8, 2.1, .3)); kl(d, a + .9, (.8 + dx * 2, 2.1 + dy * 2, 1.6 + random.random()))
        ks(d, a + 1.1, 0)
    a = st["bo_fail2"]; cam(a, (2.8, -.6, 1.9), None, 34, follow=B, fz=1.7); B.shake(a + .4, 1.2, 9)
    for p_ in B.pupils: ks(p_, a, .7)
    a = st["snap_try"]; cam(a, (4.6, .2, 1.4), (2.8, 2.6, .8), 32)
    leaves = []
    for i in range(9):
        lf = sphere((1.4 + i * .3, 1.9, .3), (.22, .14, .3), (.25, .6 + (i % 3) * .07, .12), seg=10, rough=.8); leaves.append(lf)
        ks(lf, 0, 0); ks(lf, a + .4 + i * .15, 0); ks(lf, a + .55 + i * .15, 1)
    S.arms_up(a + .3); S.arms_up(a + 2.5, False); S.swish(a, nx["snap_try"])
    a = st["snap_fail"]; cam(a, (4.6, .2, 1.4), (2.6, 2.4, .8), 30)
    for i, lf in enumerate(leaves):
        kl(lf, a + .4, tuple(lf.location)); kl(lf, a + 1.4, (1.4 + i * .3 + random.uniform(-3, 3), 6 + random.uniform(0, 4), 3 + random.uniform(0, 2)))
        ks(lf, a + 1.4, 1); ks(lf, a + 1.8, 0)
    sfx(a + .4, "whoosh"); S.lean(a + .5, -15, 0); S.lean(nx["snap_fail"], 0, 0)
    for p_ in S.pupils: ks(p_, a + .5, 1.5); ks(p_, nx["snap_fail"], 1)
    a = st["snap_fail2"]; cam(a, (2, -1, 2.2), (5.2, 4.4, .7), 32, loc2=(2.5, .5, 2.4), t2=nx["snap_fail2"])
    S.walk(a + .5, 4.4, 3.6, 1.8, steps_per_s=5); S.hop(a + 3.0, .5, .4); S.arms_up(a + 3.2)
    # stuck on the log
    a = st["snap_stuck"]; log_ = empty((3.4, .8, .3)); cyl((0, 0, 0), .32, 2.2, (.42, .25, .1), rot=(0, math.radians(90), 0), parent=log_)
    ks(log_, 0, 0); ks(log_, a - 1 / FPS, 0); ks(log_, a, 1)
    tele(S, a, 3.4, .8, -10, z=.55); cam(a, (1.8, -1.8, 1.5), (3.4, .8, 1.2), 32)
    S.arms_up(a); k = a; i = 0
    while k < st["rescue_act"]:
        kl(log_, k, (3.4 + .1 * math.sin(i), .8, .3 + (.06 if i % 2 else 0))); kl(S.root, k, (3.4 + .1 * math.sin(i), .8, .55 + (.06 if i % 2 else 0)))
        k += .55; i += 1
    S.wave(a + .3, 0, 3); S.wave(a + .4, 1, 3)
    tele(T, st["dark"], -.6, 4.8, 44, z=0); tele(B, st["dark"], 1.2, 5.3, 27, z=0)
    a = st["dark"]; cam(a, (-6, -3, 6), (1.5, 3, .5), 28, loc2=(-5, -2, 5), t2=nx["dark"])
    T.look(a + 2, -15, 0); B.look(a + 2, -15, 0); T.look(nx["dark"], 0, 0); B.look(nx["dark"], 0, 0)
    a = st["tiko_think"]; T.at(a, rz=170); cam(a, (-.2, 2.4, 1.45), (-3, 10, 2.2), 30, loc2=(-.3, 2.9, 1.5), t2=nx["tiko_think"])
    a = st["tiko_idea"]; T.at(a, rz=-15); cam(a, (-.9, 3.0, .75), None, 34, follow=T, fz=.9); T.arms_up(a + .3); T.hop(a + .3, .45)
    T.arms_up(nx["tiko_idea"], False)
    a = st["bo_doubt"]; B.at(a, rz=-30); cam(a, (0, 3.2, 2.3), None, 34, follow=B, fz=2.3); kr(B.head, a + .3, (8, 14, 0))
    kr(B.head, nx["bo_doubt"], (0, 0, 0))
    a = st["tiko_brave"]; cam(a, (-1.3, 2.9, .5), None, 30, follow=T, fz=1.0); T.look(a, -10, 15); kr(T.arms[0], a + 1.5, (0, 0, -150))
    kr(T.arms[0], nx["tiko_brave"], (0, 0, -10))
    # rescue: scarf rope from Bo's paw to the log
    a = st["rescue"]; cam(a, (4.8, -1.2, 2.6), (1.8, 3.6, 1.2), 28)
    B.at(a, 1.2, 5.3, 0, 27); T.at(a, -.6, 4.8, 0, 44)
    rope = empty((1.6, 4.7, 1.2)); cyl((0, 0, .5), .05, 1.0, (.9, .1, .12), parent=rope, verts=8)
    rv = Vector((3.4, .9, .7)) - Vector((1.6, 4.7, 1.2)); ln = rv.length
    rope.rotation_euler = rv.to_track_quat("Z", "Y").to_euler()
    ks(rope, 0, 0); ks(rope, a + 2.4, (1, 1, .01)); ks(rope, a + 3.4, (1, 1, ln)); sfx(a + 2.6, "whoosh")
    B.lean(a + 4, 14, 0); B.lean(a + 4.6, 20, 0)
    a = st["rescue_act"]; cam(a, (5.5, 2.0, 1.6), (2.4, 3, .8), 28)
    ks(rope, a, (1, 1, ln)); ks(rope, a + 1.6, (1, 1, 1.0)); ks(rope, a + 1.9, 0)
    kl(S.root, a, (3.4, .8, .55)); kl(S.root, a + .8, (2.8, 2.4, 1.0)); kl(S.root, a + 1.6, (2.3, 4.5, 0)); kr(S.root, a + 1.6, (0, 0, -60))
    S.arms_up(a + 1.6, False); B.lean(a + 1.6, 30, 0); B.at(a + 1.6, 1.2, 5.3, 0); B.at(a + 2.0, 1.2, 5.7, -.35); B.squash(a + 2.0, .85)
    B.lean(a + 2.4, 0, 0); sfx(a + 2.0, "boing")
    a = st["snap_safe"]; S.at(a, 2.3, 4.5, 0, -60); B.squash(a, 1); B.at(a, 1.2, 5.6, 0)
    cam(a, (2.0, 3.0, 1.35), None, 38, follow=S, fz=1.3); kr(S.head, a + .5, (12, 0, 0)); S.lean(a, 6, 0)
    for p_ in S.pupils: ks(p_, a, 1.25)
    kr(S.tail, a, (-30, 0, 0))
    # climb up the hill
    a = st["climb"]; tele(T, a, .3, 5.0, 180, z=0); cam(a, (9, 3, 4.5), (-2, 10, 2.5), 26, loc2=(8, 5, 5.5), tgt2=(-2.5, 12, 3), t2=nx["climb"])
    path = [(-.8, 8.5), (-1.4, 10.8), (-2.2, 12.2), (-3, 12.9)]; t_ = a + .2
    for (x, y) in path:
        t_ = T.walk(t_, x, y, 1.15, z1=hz(x, y), steps_per_s=7, bounce=.12)
    T.at(t_ + .05, rz=0)
    a = st["roll_line"]; zt = hz(-3, 12.9); cam(a, (-3.2, 11.0, zt + .9), None, 34, follow=T, fz=.8); T.arms_up(a + .1); T.arms_up(a + 1.2, False)
    T.squash(a + 1.4, .7)
    # roll: hide Tiko, roll the spiky ball into the rock
    a = st["roll"]; ball = empty((-3, 12.9, zt + .45))
    sphere((0, 0, 0), (.42, .42, .42), Tiko.BODY, ball, seg=16)
    for i in range(40):
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()
        c = cone(d * .48, .07, 0, .25, Tiko.SPIKE, parent=ball, verts=6); c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    ks(ball, 0, 0); ks(ball, a + .4, 0); ks(ball, a + .5, 1); ks(T.root, a + .4, .9); ks(T.root, a + .5, 0)
    kl(ball, a + .5, (-3, 12.9, zt + .45)); kr(ball, a + .5, (0, 0, 0))
    hit = a + 3.1; yy = RK[1] + 1.1 + .4
    kl(ball, hit, (-3, yy, hz(-3, yy) + .45)); kr(ball, hit, (-720, 0, 0)); sfx(a + .6, "whoosh")
    cam(a, (.8, 13.6, zt + 1.3), (-3, 12.4, zt - .1), 32, tgt2=(-3, 11.0, zt - .9), t2=hit)
    a = st["rock_moves"]; sfx(a - .3, "bonk")
    kl(ball, a + .1, (-3, yy, hz(-3, yy) + .45)); kl(ball, a + .7, (-2.6, yy + 1.0, hz(-2.6, yy + 1) + 1.2)); kl(ball, a + 1.2, (-2.4, yy + 1.5, hz(-2.4, yy + 1.5) + .45))
    ks(ball, a + 1.3, 1); ks(ball, a + 1.4, 0)
    tele(T, a + 1.4, -2.4, yy + 1.5, 0); ks(T.root, a + 1.35, 0); ks(T.root, a + 1.45, .9)
    for i, ang in enumerate([0, 8, -8, 10, -10, 6, 0]): kr(rock, a + .2 + i * .4, (0, ang, 0))
    r0 = a + 3.0; kl(rock, r0, (RK[0], RK[1], rk_z)); kr(rock, r0, (0, 0, 0)); sfx(r0, "rumble")
    for i, x in enumerate(BEDX[::3]): kl(rock, r0 + (i + 1) * .5, (x, 10, hz(x, 10) + .95))
    kr(rock, r0 + 5.0, (0, -1100, 0))
    for fc in rock.animation_data.action.fcurves:
        pass
    T.arms_up(a + 4); T.hop(a + 4.2, .4)
    cam(a, (0, 3, 10.5), (-3.5, 10, 1.4), 28, tgt2=(-9, 10, .8), t2=nx["rock_moves"])
    a = st["river"]; cam(a, (-6, 3.5, 8.5), (-11, 10, .8), 26); sfx(a, "water")
    a = st["saved"]; cam(a, (0, -9.5, 3.2), (0, 3, 1), 26, loc2=(0, -8, 3.4), t2=nx["saved"])
    tele(T, a, -.5, 4.6, 0, z=0); tele(S, a, 2.6, 4.4, -15, z=0); B.at(a, 1.2, 5.0, 0, 0); S.arms_up(a, False)
    kr(S.tail, a, (0, 0, 0)); B.lean(a, 0, 0)
    for p_ in S.pupils: ks(p_, a, 1)
    T.hop(a + 2, .5); T.hop(a + 3, .5)
    a = st["sun"]; cam(a, (0, -8, 1.2), (0, 20, 6), 22)
    a = st["bo_hug"]; cam(a, (.2, 1.4, 2.0), (.6, 5, 1.7), 30)
    T.at(a, -.5, 4.6, 0, 0); T.at(a + .6, .6, 4.6, 1.3, 0)
    for A in B.arms: kr(A, a + .4, (-70, 0, A["side"] * 10))
    kl(B.root, a + .5, (1.2, 5.0, 0)); kl(B.root, a + .6, (.6, 5.1, 0))
    for A in B.arms: kr(A, nx["bo_hug"] + .5, (0, 0, A["side"] * 10))
    T.at(nx["bo_hug"], .6, 4.6, 1.3); T.at(nx["bo_hug"] + .5, -.3, 4.4, 0)
    a = st["snap_sorry"]; cam(a, (3.8, 2.4, 1.45), None, 38, follow=S, fz=1.3)
    kr(S.arms[0], a + .3, (0, 0, -140)); kr(S.arms[0], nx["snap_sorry"], (0, 0, -10)); kr(S.head, a + .3, (0, 12, -10)); kr(S.head, nx["snap_sorry"], (0, 0, 0))
    S.swish(a, nx["snap_sorry"], 12)
    a = st["moral"]; cam(a, (.5, -1.8, 1.6), (.8, 4.6, 1.2), 28, loc2=(.5, -5, 2.6), t2=nx["moral"])
    T.at(a, -.3, 4.4, 0, 0); B.at(a, .9, 5.0, 0, -10); S.at(a, 2.3, 4.5, 0, -20)
    for ch in (T, B, S): ch.arms_up(a + 2.5); ch.hop(a + 2.5, .35)
    for ch in (T, B, S): ch.arms_up(nx["moral"] - .2, False)
    # the bee gag
    a = st["bee"]; bee = empty((-3, 3, 3))
    sphere((0, 0, 0), (.13, .17, .12), (1, .8, .05), bee, seg=12, emit=.2)
    for j in (-.06, .06): sphere((0, j, 0), (.135, .025, .125), BLK, bee, seg=10)
    for sx in (-1, 1): sphere((sx * .11, .03, .12), (.1, .05, .02), (.9, .95, 1), bee, seg=8)
    ks(bee, 0, 0); ks(bee, a - .5, 0); ks(bee, a - .4, 1)
    for i in range(8):
        kl(bee, a - .4 + i * .2, (-1 + i * .25 + .2 * math.sin(i * 2), 3.5 + i * .17, 2.4 + .2 * math.cos(i * 3)))
    kl(bee, a + 1.6, (.85, 4.3, 2.7)); sfx(a - .3, "buzz")
    cam(a, (1.0, 1.6, 2.5), (.85, 5, 2.4), 30)
    B.arms_up(a + .9); B.walk(a + 1.2, 8, 5.5, 1.6, steps_per_s=7); kl(bee, a + 2.8, (8, 5.5, 2.6))
    for ch in (T, S): ch.look(a + 1.6, 0, -40)
    a = st["tease"]; cam(a, (2.5, 2.0, 1.4), None, 34, loc2=(2.4, 3.0, 1.35), t2=nx["tease"], follow=S, fz=1.3)
    S.at(a, 2.3, 4.5, 0, -25); S.swish(a, END, 25)
    for A in S.arms: kr(A, a + .5, (-60, 0, A["side"] * 40))
    for p_ in S.pupils: ks(p_, a + 1, (1, 1, .6))
    kr(S.head, a + .8, (10, -8, 0))
    mood(st["clouds"], "tense"); mood(st["storm_hits"], "storm"); mood(st["dark"], "sad"); mood(st["tiko_think"], "hope")
    mood(st["rescue"], "action"); mood(st["saved"], "triumph"); mood(st["bee"], "funny"); mood(st["tease"], "sneaky")
    finish(END, "sbb01-storm")
