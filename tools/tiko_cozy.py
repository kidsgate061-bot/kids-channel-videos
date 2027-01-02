# Cozy stories (2-3 min, family audience): "The Tiny Treehouse That Saved Our Orchard" and
# "He Dug Through the Snow All Night So She Could Stay Warm". exec'd by tiko3d.py after tiko_ep01-03
# (shares cam, Pigeon, text, show, ...). Shot timing follows WORK/timing.json from tools/narrate.py.

def _timing(folder):
    here = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])))
    sj = json.load(open(os.path.join(here, "episodes", folder, "script.json")))
    tm = json.load(open(os.path.join(OUT, "timing.json"))); L = tm["lines"]; END = tm["duration"] + 1.0
    ids = [l["id"] for l in sj["lines"]]; who = {l["id"]: l.get("who") for l in sj["lines"]}
    st = {k: L[i]["start"] for i, k in enumerate(ids)}; en = {k: L[i]["end"] for i, k in enumerate(ids)}
    nx = {k: (L[i + 1]["start"] if i + 1 < len(L) else END) for i, k in enumerate(ids)}; st[ids[0]] = 0
    return st, en, nx, who, END

def sk(o, t, f):
    if "s0" not in o: o["s0"] = list(o.scale)
    ks(o, t, tuple(v * f for v in o["s0"]))

def ccam(t, loc, tgt, lens=35, fstop=2.8, **k):
    """cam() with cinematic depth of field focused on the target."""
    o = cam(t, loc, tgt, lens, **k)
    o.data.dof.use_dof = True; o.data.dof.focus_object = o.constraints[0].target; o.data.dof.aperture_fstop = fstop
    o.data.dof.aperture_blades = 6
    return o

def golden_lights(sun_e=3.0, col=(1, .82, .6), fill=220, fill_col=(.6, .75, 1)):
    s = bpy.data.lights.new("sun", "SUN"); s.energy = sun_e; s.angle = math.radians(6); s.color = col
    so = bpy.data.objects.new("sun", s); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(68), math.radians(8), math.radians(-55))
    f = bpy.data.lights.new("fill", "AREA"); f.energy = fill; f.size = 14; f.color = fill_col
    fo = bpy.data.objects.new("fill", f); sc.collection.objects.link(fo); fo.visible_camera = False
    fo.location = (6, -14, 8); fo.rotation_euler = (math.radians(55), 0, math.radians(20))
    return s, f

def sky(col, strength=1.0):
    """Painted gradient sky: warm glow at the horizon, deeper colour overhead, tinted by the weather colour."""
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(sep.outputs["Z"], ramp.inputs[0]); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (1.35, 1.1, .85, 1); e[1].position = .45; e[1].color = (.55, .75, 1.15, 1)
    tint = nt.nodes.new("ShaderNodeMixRGB"); tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1
    nt.links.new(ramp.outputs[0], tint.inputs[1]); tint.inputs[2].default_value = (*col, 1)
    nt.links.new(tint.outputs[0], bg.inputs["Color"])
    return bg, tint

def grass_patch(center, size, count=40000, col=(.3, .55, .14), length=.18):
    """Hair-particle grass on a patch around the action, so close shots have real blades."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], .005)); p = bpy.context.object
    p.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    m = mat(col, .8); p.data.materials.append(m); p.data.materials.append(mat((col[0] * 1.15, col[1] * 1.1, col[2]), .7))
    ps = p.modifiers.new("g", "PARTICLE_SYSTEM").particle_system; s = ps.settings
    s.type = "HAIR"; s.count = count; s.hair_length = length; s.emit_from = "FACE"; s.use_even_distribution = True
    s.child_type = "INTERPOLATED"; s.rendered_child_count = 4; s.child_percent = 1
    s.roughness_2 = .25; s.roughness_endpoint = .1; s.length_random = .6
    s.root_radius = 1; s.tip_radius = 0; s.radius_scale = .012; s.material = 2; s.render_step = 2
    return p

def ground(size, col, loc=(0, 0, 0)):
    """Ground with soft colour variation (patchy grass / drifted snow) instead of a flat colour."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc); g = bpy.context.object
    m = bpy.data.materials.new("ground"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .9
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = .18; nz.inputs["Detail"].default_value = 6
    r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].position = .35; e[0].color = (col[0] * .75, col[1] * .8, col[2] * .7, 1); e[1].position = .7; e[1].color = (min(1, col[0] * 1.2), min(1, col[1] * 1.12), col[2], 1)
    nt.links.new(nz.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    g.data.materials.append(m)
    return g

def furify(ch, cols, length):
    _mark_fur(ch, cols)
    for o in bpy.data.objects:
        if o.get("fur_ok") and _is_desc(o, ch.root) and not o.modifiers.get("fur"):
            fur(o, length * o["fur_ok"] * (.45 if _is_desc(o, ch.head) else 1), count=900 if max(o.dimensions) < .5 else 1600)

def snowfall(t0, t1, center, size=30, rate=900, flake=.035, name="snow"):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=flake, location=(0, 0, -300)); fl = bpy.context.object
    assign(fl, mat((1, 1, 1), .4, emit=.25)); fl.name = name + "_flake"
    bpy.ops.mesh.primitive_plane_add(size=size, location=(center[0], center[1], center[2] + 9)); em = bpy.context.object
    em.name = name; em.visible_camera = False; em.visible_shadow = False
    m = em.modifiers.new("p", "PARTICLE_SYSTEM"); s = m.particle_system.settings
    s.count = int(rate * (t1 - t0 + 6)); s.frame_start = F(t0 - 6); s.frame_end = F(t1); s.lifetime = F(7)
    s.emit_from = "FACE"; s.normal_factor = 0; s.object_align_factor[2] = -1.4
    s.effector_weights.gravity = 0; s.brownian_factor = .15; s.render_type = "OBJECT"; s.instance_object = fl
    s.particle_size = 1; s.size_random = .5; s.use_rotations = False
    em.show_instancer_for_render = False
    return em

def berry_bush(loc, s=1.0, berries=10, seed=0, parent=None):
    e = empty(loc, parent); r = random.Random(seed)
    for dx, dy, dz, rr in [(0, 0, .55, .62), (-.45, .1, .4, .45), (.45, -.05, .42, .48), (0, .2, .85, .4)]:
        sphere((dx * s, dy * s, dz * s), (rr * s, rr * s, rr * s * .85), (.12 + r.random() * .05, .42, .12), e, seg=14, rough=.85)
    for i in range(berries):
        a = r.uniform(0, 6.28); z = r.uniform(.3, .95)
        sphere((math.cos(a) * .6 * s, -abs(math.sin(a)) * .55 * s - .05, z * s), (.07 * s,) * 3, (.85, .08, .18), e, seg=8, rough=.25)
    return e

def basket(loc, parent=None, full=True):
    e = empty(loc, parent)
    cyl((0, 0, .14), .22, .28, (.62, .42, .2), parent=e, verts=16)
    bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.02, location=(0, 0, .38), rotation=(math.radians(90), 0, 0))
    h = bpy.context.object; assign(h, mat((.5, .32, .14), .6)); h.parent = e
    if full:
        for i in range(9):
            a = i * .7; rr = .1 if i < 6 else 0
            sphere((math.cos(a) * rr, math.sin(a) * rr, .3 + (.04 if i >= 6 else 0)), (.07,) * 3, (.85, .08, .18), e, seg=8, rough=.25)
    return e

class Crow(Pigeon):
    def __init__(self, loc, parent=None, rz=0):
        super().__init__(loc, parent, rz)
        for o in bpy.data.objects:
            if _is_desc(o, self.root) and o.type == "MESH" and o.data.materials:
                c = o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
                if c[0] > .25 and c[2] > .25 and c[0] < .8: assign(o, mat((.06, .06, .08), .35))

# ============================================================== 1. THE TINY TREEHOUSE
def ep_treehouse():
    st, en, nx, who, END = _timing("cozy01-treehouse")
    bg, TINT = sky((.55, .72, .95), 1.0); sun, fill = golden_lights(3.2)
    GOLD, GREY, NIGHT, MORN, SNOWEVE = ((.95, .7, .45), 1.0, 3.0, (1, .78, .55)), ((.35, .4, .48), .6, .9, (.8, .85, 1)), \
        ((.08, .1, .18), .35, .25, (.6, .7, 1)), ((.75, .85, 1), 1.1, 3.4, (1, .92, .8)), ((.45, .42, .6), .7, 1.0, (1, .7, .5))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["storm_come"], GOLD); weather(st["storm_come"] + 3, GREY); span(st["cover"], st["storm"], GREY)
    span(st["storm"], st["morning"], NIGHT); span(st["morning"], st["ending"], MORN); span(st["ending"], END + 1, SNOWEVE)
    span(0, st["title"], GREY); span(st["title"], st["orchard"], GOLD)  # hook opens on last year's storm
    weather(st["orchard"], GOLD)

    # --- set: meadow, orchard rows, the old oak, forest behind
    OAK = (8.5, 5.0)
    ground(160, (.32, .52, .16)); grass_patch((0, -2), (26, 16)); grass_patch((OAK[0], OAK[1] - 2), (10, 8), 12000)
    random.seed(5)
    for i in range(46):
        x, y = random.uniform(-40, 40), random.uniform(14, 45)
        tree(x, y, random.uniform(1.0, 1.9), (.25 + random.random() * .25, .38 + random.random() * .12, .08))   # autumn colours
    BUSH = [(-6 + c * 2.6, -3 + r * 2.4) for r in range(3) for c in range(6)]
    bushes = [berry_bush((x, y, 0), .9, seed=i) for i, (x, y) in enumerate(BUSH)]
    for i in range(60):
        x, y = random.uniform(-14, 14), random.uniform(-8, 12)
        sphere((x, y, .03), (.12, .07, .02), random.choice([(.9, .45, .1), (.8, .25, .08), (.95, .7, .15)]), seg=6)   # fallen leaves
    oak = empty((*OAK, 0)); cyl((0, 0, 4.5), .95, 9.0, (.33, .22, .13), parent=oak, verts=18)
    for rx, ry, h, ln in ((40, 0, 7.2, 3.2), (-35, 20, 7.8, 2.8), (10, -45, 8.2, 2.4)):
        b = cyl((0, 0, h), .32, ln, (.33, .22, .13), rot=(math.radians(rx), math.radians(ry), 0), parent=oak, verts=10); b.location.x += math.sin(math.radians(ry)) * ln * .4
    for dx, dy, dz, r in [(0, 0, 8.4, 3.6), (-2.8, .5, 7.2, 2.6), (2.9, -.4, 7.4, 2.7), (0, 2, 9.6, 2.4), (-1.5, -1.6, 9.0, 2.2), (1.8, 1.8, 6.8, 2.2)]:
        sphere((dx, dy + .8, dz + 3.4), (r, r, r * .8), (.85, .45, .12) if dz > 8 else (.75, .55, .15), oak, seg=24, rough=.85)
    # treehouse, built piece by piece (each piece pops in during the build montage)
    TH = (OAK[0] - .4, OAK[1] - 1.2, 4.3)
    th = empty(TH); pieces = []
    pieces.append(cube((0, 0, 0), (1.8, 1.5, .08), (.62, .42, .22), th, bevel=.02))                       # floor
    for sx in (-1, 1): pieces.append(cyl((sx * 1.6, -1.3, -2.15), .09, 4.3, (.55, .36, .18), parent=th, verts=8))   # stilts
    for k in range(6): pieces.append(cube((-1.5 + k * .6, -1.48, .55), (.27, .05, .5), (.7, .48, .26) if k % 2 else (.64, .43, .23), th, bevel=.015))
    for sx in (-1, 1): pieces.append(cube((sx * 1.75, 0, .55), (.05, 1.45, .5), (.66, .45, .24), th, bevel=.015))
    pieces.append(cube((0, 1.45, .55), (1.75, .05, .5), (.66, .45, .24), th, bevel=.015))
    pieces.append(cube((0, -.05, 1.55), (1.75, 1.45, .5), (.68, .47, .25), th, bevel=.02))                # upper walls
    roof = cone((0, -.05, 2.55), 2.6, 0, 1.4, (.75, .22, .12), parent=th, verts=4); roof.rotation_euler.z = math.radians(45); pieces.append(roof)
    win = cube((-.9, -1.53, 1.6), (.35, .03, .3), (1, .8, .45), th, bevel=0); win.data.materials[0] = mat((1, .8, .45), .5, emit=0)
    winlit = cube((-.9, -1.54, 1.6), (.34, .03, .29), (1, .75, .35), th, bevel=0); assign(winlit, mat((1, .72, .32), .5, emit=2.2)); sk(winlit, 0, 1)
    pieces.append(win); sk(winlit, 0, 0)
    door = cyl((.6, -1.53, 1.45), .42, .06, (.85, .1, .1), rot=(math.radians(90), 0, 0), parent=th, verts=24); ks(door, 0, 0)
    knob = sphere((.85, -1.58, 1.45), (.05,) * 3, (1, .8, .2), th, seg=8); sk(knob, 0, 0)
    bell = empty((1.55, -1.55, 2.1), th); cone((0, 0, -.12), .12, .05, .22, (1, .78, .2), parent=bell, verts=12); ks(bell, 0, 0)
    lamp = bpy.data.lights.new("lamp", "POINT"); lamp.energy = 0; lamp.color = (1, .7, .35); lamp.shadow_soft_size = .4
    lo = bpy.data.objects.new("lamp", lamp); sc.collection.objects.link(lo); lo.parent = th; lo.location = (0, 0, 1.4)
    def lampk(t, e): lamp.energy = e; lamp.keyframe_insert("energy", frame=F(t))
    pieces.append(cube((0, -2.05, 0), (1.8, .58, .08), (.58, .4, .2), th, bevel=.02))                     # porch
    for k in range(5): pieces.append(cyl((-1.7 + k * .85, -2.6, .35), .05, .7, (.55, .36, .18), parent=th, verts=8))   # railing posts
    PS = [tuple(p.scale) for p in pieces]
    for p in pieces: ks(p, 0, 0)
    # tea cups and a small table inside the window, for the ending
    cups = [cyl((x, -2.45, .15), .08, .14, (.95, .95, .9), parent=th, verts=12) for x in (-.35, .05)]
    for c in cups: ks(c, 0, 0)
    blankets = []
    for i, (x, y) in enumerate(BUSH):
        b = sphere((x, y, .55), (1.05, 1.0, .85), random.choice([(.85, .3, .3), (.3, .5, .85), (.95, .75, .3), (.5, .75, .4)]), seg=16, rough=.9)
        ks(b, 0, 0); blankets.append(b)
    baskets = [basket((-3 + i * .7, -6.2, 0)) for i in range(6)]
    for b in baskets: ks(b, 0, 0)
    crows = [Crow((-8 + k * 3.2, -1 + (k % 2) * 2.5, 30), rz=random.uniform(-40, 40)) for k in range(6)]
    snowfall(st["ending"], END + 1, (OAK[0] - 4, 0, 0), size=40, rate=600)

    T = Tiko((-2, -6, 0), .9); B = Bo((0, -6, 0), 1.0)
    C = {"tiko": T, "bo": B}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in (T, B): ch.face(0, "neutral")
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def build(t, idx, dur=.35):
        for k, i in enumerate(idx):
            ks(pieces[i], t + k * dur - .01, 0); ks(pieces[i], t + k * dur + dur * .6, tuple(v * 1.08 for v in PS[i])); ks(pieces[i], t + k * dur + dur, PS[i])
            sfx(t + k * dur, "bonk")
    def wind_tree(t0, t1, amp=3):
        k, i = t0, 0
        while k < t1: kr(oak, k, (amp if i % 2 else -amp * .6, amp * .5 if i % 3 else 0, 0)); k += .7; i += 1
        kr(oak, t1, (0, 0, 0))

    # ---- hook: last year's storm flattens the orchard; Tiko and Bo watch from the doorway of the hollow
    a = 0; tele(T, a, -1.0, -7.2, 160); tele(B, a, .6, -7.0, 190); T.face(a, "sad"); B.face(a, "sad")
    wind_tree(0, nx["hook"], 4)
    for i, bsh in enumerate(bushes): kr(bsh, .5 + i * .05, (0, 0, 0)); kr(bsh, 1.2 + i * .05, (18, 0, 0)); kr(bsh, st["orchard"] - .05, (18, 0, 0)); kr(bsh, st["orchard"], (0, 0, 0))
    ccam(a, (-.3, -12.5, 1.4), (-.2, -2, 1.6), 30, loc2=(-.3, -11.2, 1.5), t2=nx["hook"]); sfx(.2, "rumble"); sfx(2.0, "whoosh")
    # title
    t1 = text("The Tiny Treehouse", (-200, 0, 3.4), 1.25, (1, .82, .45), emit=.6)
    t2 = text("that saved our orchard", (-200, 0, 1.7), 1.0, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-200, -12, 2.8), (-200, 0, 2.6), 35, fstop=8, loc2=(-200, -10.8, 2.8), t2=nx["title"])

    # ---- the orchard in golden light
    a = st["orchard"]; tele(T, a, -3.3, -.6, 20); tele(B, a, -.6, .1, -20); T.face(a, "happy"); B.face(a, "happy")
    ccam(a, (-12, -16, 5.5), (-1, 0, 1.0), 30, fstop=5.6, loc2=(-8, -14, 4.2), tgt2=(0, 0, 1.0), t2=nx["orchard"])
    a = st["orchard_beat"]; ccam(a, (-1.6, -4.6, 1.2), None, 45, follow=T, fz=.75, fstop=2.0)
    T.walk(a, -2.6, -1.4, 1.2, bounce=.05); T.look(a + 1.3, 15, -20); T.face(a + 1.4, "happy")
    kr(T.arms[1], a + 1.5, (-70, 0, 20)); kr(T.arms[1], nx["orchard_beat"], (0, 0, 10))
    # ---- crows, last year
    a = st["crows"]; ccam(a, (-1, -14, 2.5), (-1, 0, 4), 26, fstop=5.6, tgt2=(-1, 0, 1.2), t2=nx["crows"])
    for k, cr in enumerate(crows):
        x, y = BUSH[k * 3][0], BUSH[k * 3][1]
        kl(cr.root, a - 1 / FPS, (x - 6, y + 10, 12)); kl(cr.root, a + .3 + k * .2, (x - 6, y + 10, 12)); kl(cr.root, a + 1.8 + k * .2, (x, y - .2, 1.25))
        cr.flap(a + .3 + k * .2, a + 1.9 + k * .2); cr.peck(a + 2.3 + k * .1); cr.peck(a + 3.0 + k * .1)
        kl(cr.root, st["bo_sad"] - .02, (x, y - .2, 1.25)); kl(cr.root, st["bo_sad"], (0, 0, 40))
    sfx(a + .6, "caw"); sfx(a + 1.4, "caw")
    a = st["bo_sad"]; tele(B, a, -.6, -4.4, -10); tele(T, a, -1.9, -4.6, 25); B.face(a, "sad"); T.face(a, "sad")
    ccam(a, (-.1, -7.6, 2.0), None, 45, follow=B, fz=2.0, fstop=2.0); B.look(a + .2, 15, 0)
    kr(B.rig, a + .3, (8, 0, 0))
    a = st["sad_beat"]; ccam(a, (-3.6, -7.2, 1.1), None, 50, follow=T, fz=.7, fstop=1.8)
    T.look(a, 18, 10); kr(B.rig, a, (8, 0, 0))
    a = st["tiko_idea"]; T.face(a, "determined"); T.look(a, -20, -45); T.at(a, rz=-40)
    ccam(a, (-3.0, -7.5, .8), None, 42, follow=T, fz=.8, fstop=2.2); kr(B.rig, a + .5, (0, 0, 0)); B.face(a + 1.5, "neutral")
    T.wave(a + 2.0, 1, 2)
    a = st["plan_beat"]; ccam(a, (2, -9, 2.0), (OAK[0], OAK[1], 4.5), 28, fstop=4, tgt2=(OAK[0], OAK[1], 6.0), t2=nx["plan_beat"])
    B.face(a, "happy"); B.look(a, -25, -30); sfx(a + .3, "chime")
    # ---- build montage
    a = st["build1"]; tele(T, a, OAK[0] - 2.6, OAK[1] - 3.2, 10); tele(B, a, OAK[0] + 1.4, OAK[1] - 3.4, -20)
    ccam(a, (OAK[0] - 4, OAK[1] - 11, 4.0), (TH[0], TH[1], 3.0), 30, fstop=5.6, loc2=(OAK[0] - 2.5, OAK[1] - 10, 4.5), t2=nx["build1"])
    beam = cube((0, 0, 2.2), (.12, 1.4, .12), (.6, .4, .2), B.rig, bevel=.01); sk(beam, 0, 0); sk(beam, a - .05, 0); sk(beam, a, 1); sk(beam, a + 2.6, 1); sk(beam, a + 2.7, 0)
    B.arms_up(a); B.walk(a + .1, OAK[0] + .3, OAK[1] - 2.2, 2.4, bounce=.12); B.arms_up(a + 2.7, False); B.face(a, "determined")
    build(a + .3, [0, 1, 2, 14], .5)
    for i in range(6): T.lean(a + 2.6 + i * .2, 14 if i % 2 else -4, 0)
    T.face(a + 2.6, "determined"); sfx(a + 2.8, "hammer"); sfx(a + 3.4, "hammer")
    a = st["build_beat"]; ccam(a, (TH[0] - 1.5, TH[1] - 6.5, 4.6), (TH[0], TH[1], 4.8), 32, fstop=4)
    tele(T, a, TH[0] - .5, TH[1] - .2, 0, z=TH[2] + .05); tele(B, a, TH[0] + .6, TH[1] - 2.4, -10)
    build(a + .1, [3, 4, 5, 6, 7, 8], .45)
    for i in range(8): T.lean(a + i * .3, 16 if i % 2 else -6, 0); sfx(a + i * .3, "hammer") if i % 2 else None
    a = st["build2"]; ccam(a, (TH[0] + 3.5, TH[1] - 8.5, 3.6), (TH[0], TH[1], 5), 30, fstop=4, loc2=(TH[0] + 1.5, TH[1] - 9, 4.2), t2=nx["build2"])
    build(a + .2, [9, 10, 11, 12, 13, 15, 16, 17, 18, 19], .3)
    weather(a + 2.5, GOLD); weather(nx["build2"], SNOWEVE)  # the days pass to the last evening of autumn
    a = st["tiko_door"]; tele(T, a, TH[0] + .6, TH[1] - 1.95, 180, z=TH[2] + .05); T.face(a, "happy")
    ks(door, a + .3, 0); ks(door, a + .7, 1.15); ks(door, a + .9, 1); sk(knob, a + .6, 0); sk(knob, a + .9, 1); sfx(a + .7, "pop")
    ccam(a, (TH[0] + 3.0, TH[1] - 5.2, TH[2] + 1.0), None, 40, follow=T, fz=.8, fstop=2.8); weather(a, SNOWEVE); T.at(a + 1.3, rz=180); T.at(a + 1.7, rz=20)
    a = st["door_beat"]; lampk(a - .02, 0); lampk(a + .6, 30); sk(winlit, a, 0); sk(winlit, a + .5, 1); ks(bell, a + .2, 0); ks(bell, a + .5, 1)
    ccam(a, (TH[0] - 6, TH[1] - 10, 3.5), (TH[0], TH[1], 5.3), 32, fstop=4, loc2=(TH[0] - 5, TH[1] - 9, 3.8), t2=nx["door_beat"])
    tele(B, a, TH[0] - .4, TH[1] - 3.3, 0); B.face(a, "happy"); B.arms_up(a + .4); B.arms_up(nx["door_beat"] - .3, False); T.wave(a + .4, 1, 2)
    # ---- the storm comes, crows return
    a = st["storm_come"]; tele(T, a, TH[0] - .9, TH[1] - 2.1, 0, z=TH[2] + .05); tele(B, a, OAK[0] - 4, -6.5, 30)
    ccam(a, (TH[0] - 1.6, TH[1] - 5.4, TH[2] + 1.4), (TH[0] - .9, TH[1] - 2.1, TH[2] + .9), 40, fstop=2.2)
    T.face(a + 2.5, "shock"); T.look(a + 2.6, 0, -25); wind_tree(a, nx["cover"], 2); sfx(a + .5, "wind")
    for k, cr in enumerate(crows):
        kl(cr.root, a + 3 - 1 / FPS, (-14 + k, 12, 14)); kl(cr.root, a + 3, (-14 + k, 12, 14)); cr.flap(a + 3, nx["storm_come"])
        kl(cr.root, nx["storm_come"], (-9 + k * 1.5, 5 - k * .3, 5))
    a = st["tiko_bell"]; ccam(a, (TH[0] + .6, TH[1] - 4.6, TH[2] + 2.0), None, 42, follow=T, fz=.8, fstop=2.0)
    T.face(a, "determined"); T.arms_up(a + .2)
    for i in range(8): kr(bell, a + .3 + i * .12, (0, 25 if i % 2 else -25, 0))
    kr(bell, a + 1.4, (0, 0, 0)); sfx(a + .3, "bell"); sfx(a + .8, "bell")
    a = st["bell_beat"]; ccam(a, (-3, -16, 6), (-2, 0, 3), 26, fstop=8)
    for k, cr in enumerate(crows):
        kl(cr.root, a, (-9 + k * 1.5, 5 - k * .3, 5)); cr.flap(a, nx["bell_beat"] + .5); kl(cr.root, nx["bell_beat"], (-30 + k * 2, 30, 18))
    sfx(a + .2, "caw"); sfx(a + .6, "caw")
    # blankets over every bush
    a = st["cover"]; tele(B, a, BUSH[0][0], BUSH[0][1] - 1.4, 0); B.face(a, "determined")
    ccam(a, (-1, -14, 4.5), (-1, 0, .8), 28, fstop=5.6, loc2=(1.5, -13, 4.0), t2=nx["cover"])
    dur = (nx["cover"] - a - .5) / len(blankets)
    for i, bl in enumerate(blankets):
        t = a + .3 + i * dur; S0 = (1.05, 1.0, .85)
        ks(bl, t - .01, 0); ks(bl, t + dur * .7, (1.15, 1.1, .9)); ks(bl, t + dur, S0)
        if i % 3 == 0: B.at(t, BUSH[i][0], BUSH[i][1] - 1.4)
    sfx(a + .5, "whoosh")
    for i in range(5): kr(bell, a + 1 + i * .15, (0, 25 if i % 2 else -25, 0))
    a = st["cover_beat"]; ccam(a, (TH[0] - 1.6, TH[1] - 5.4, TH[2] + 1.4), (TH[0] - .9, TH[1] - 2.1, TH[2] + .9), 40, fstop=2.2)
    T.face(a, "happy"); T.arms_up(a, False); tele(B, a, OAK[0] - 1.5, OAK[1] - 2.6, 0)
    # ---- the storm hits; the treehouse holds
    a = st["storm"]; tele(T, a, TH[0] - .2, TH[1] - .6, 180, z=TH[2] + .05); tele(B, a, TH[0] + .6, TH[1] - .3, 170, z=TH[2] + .05)
    for ch in (T, B): ch.face(a, "scared")
    wind_tree(a, nx["storm_beat"], 6); sfx(a, "thunder"); sfx(a + 2.5, "creak"); sfx(a + 5, "thunder")
    for k in (a + .2, a + 4.8, st["storm_beat"] + 1.2):
        weather(k - .1, NIGHT); weather(k, ((.7, .75, 1), 2.5, 6, (.8, .85, 1))); weather(k + .2, NIGHT)
    ccam(a, (TH[0] - 9, TH[1] - 13, 2.0), (TH[0], TH[1], 5.5), 24, fstop=8, loc2=(TH[0] - 8, TH[1] - 12, 2.5), t2=nx["storm"])
    lampk(a, 130)
    a = st["storm_beat"]; ccam(a, (TH[0] - 1.3, TH[1] - 1.1, TH[2] + 1.4), (TH[0] + .1, TH[1] - .4, TH[2] + .9), 30, fstop=2.0)
    tele(T, a, TH[0] - .3, TH[1] - .5, 200, z=TH[2] + .05); tele(B, a, TH[0] + .5, TH[1] - .3, 150, z=TH[2] + .05)
    T.face(a + 1.5, "neutral"); B.face(a + 1.6, "happy"); kr(B.arms[0], a + 1.8, (0, 0, -80))
    # ---- morning: all safe
    a = st["morning"]; lampk(a - .05, 130); lampk(a, 0); tele(T, a, BUSH[7][0] - 1.3, BUSH[7][1] - 1.6, 30); tele(B, a, BUSH[7][0] + .2, BUSH[7][1] - 1.3, 0)
    ccam(a, (BUSH[7][0] - .5, BUSH[7][1] - 6, 1.6), (BUSH[7][0], BUSH[7][1], .8), 38, fstop=2.8)
    B.face(a, "neutral"); bl = blankets[7]
    kl(bl, a + 2.5, tuple(bl.location)); kl(bl, a + 3.2, (bl.location.x + .5, bl.location.y - 1.8, 1.8)); ks(bl, a + 3.2, (1.05, 1.0, .85)); ks(bl, a + 3.5, 0)
    B.arms_up(a + 2.6); B.arms_up(a + 3.3, False); B.face(a + 3.5, "shock"); sfx(a + 3.0, "whoosh")
    for i, b2 in enumerate(blankets):
        if i != 7: ks(b2, a + 3.6, (1.05, 1.0, .85)); ks(b2, a + 3.9 + i * .03, 0)
    a = st["bo_happy"]; ccam(a, (BUSH[7][0] + .4, BUSH[7][1] - 4.4, 2.2), None, 45, follow=B, fz=2.0, fstop=2.0)
    B.face(a, "laugh"); B.hop(a + .3, .5); B.arms_up(a + .2)
    a = st["joy_beat"]; ccam(a, (BUSH[7][0] - 3, BUSH[7][1] - 7, 2.6), (BUSH[7][0] - .6, BUSH[7][1] - 1.4, .8), 32, fstop=3.5)
    T.face(a, "laugh"); T.hop(a + .2, .7); T.hop(a + 1.2, .7); B.arms_up(a + .6, False)
    # ---- sharing
    a = st["share"]; tele(T, a, -2.6, -7.0, 0); tele(B, a, .6, -6.9, 0)
    for i, b2 in enumerate(baskets): ks(b2, a + .2 + i * .35, 0); ks(b2, a + .45 + i * .35, 1.15); ks(b2, a + .6 + i * .35, 1); sfx(a + .2 + i * .35, "pop")
    ccam(a, (-1, -13.5, 2.6), (-1, -6.5, .7), 32, fstop=4, loc2=(-1, -12.0, 2.2), t2=nx["share"]); T.face(a, "happy"); B.face(a, "happy")
    # forest friends: Snap and two hedgehog cousins come by for a basket
    S = Snap((-9, -9, 0), .9); S.face(0, "happy"); tele(S, 0, 0, 0, 0, z=-60)
    a = st["share_beat"]; tele(S, a, -7, -8.5, -60); S.walk(a + .1, -3.6, -7.4, 1.6, bounce=.06)
    kl(baskets[0], a + 1.9, tuple(baskets[0].location)); baskets[0].parent = None
    ccam(a, (-6, -12.5, 1.6), (-3.8, -7.2, .9), 36, fstop=2.8); T.wave(a + 1.0, 1, 2); S.face(a + 1.9, "laugh")
    # ---- ending: first snow, tea in the treehouse
    a = st["ending"]; tele(T, a, TH[0] - .8, TH[1] - 2.1, 10, z=TH[2] + .05); tele(B, a, TH[0] + .5, TH[1] - 2.0, -10, z=TH[2] + .05); tele(S, a, 0, 0, 0, z=-60)
    for c in cups: ks(c, a - .02, 0); ks(c, a, 1)
    lampk(a, 35); T.face(a, "happy"); B.face(a, "happy")
    ccam(a, (TH[0] - 9.5, TH[1] - 15, 3.5), (TH[0] - .5, TH[1], 5.0), 30, fstop=4, loc2=(TH[0] - 4.5, TH[1] - 9.5, 4.8), t2=nx["ending"])
    a = st["bo_end"]; ccam(a, (TH[0] - .6, TH[1] - 8.0, TH[2] + 1.9), (TH[0] - .1, TH[1] - 2.0, TH[2] + 1.1), 32, fstop=2.0)
    B.look(a + .2, 0, -30); T.look(a + 1.0, -10, 30); T.face(a + 1.2, "laugh")
    a = st["end"]; ccam(a, (TH[0] - 12, TH[1] - 18, 2.0), (TH[0], TH[1], 5.2), 30, fstop=5.6, loc2=(TH[0] - 14, TH[1] - 21, 2.4), t2=END)
    show(text("Tiko & Bo", (TH[0] - 4, TH[1] - 3, 8.6), .9, (1, .85, .5), emit=1.0), a + 1.0, pop=.5)
    for t in range(int(st["morning"]), int(END), 6): sfx(t, "birds")
    for k, m in (("hook", "sad"), ("title", "cozy"), ("crows", "tense"), ("bo_sad", "sad"), ("tiko_idea", "hope"), ("build1", "happy"),
                 ("storm_come", "tense"), ("storm", "storm"), ("morning", "hope"), ("bo_happy", "triumph"), ("share", "cozy"), ("ending", "tender")):
        mood(0 if k == "hook" else st[k], m)
    CUES["rain"] = [[0, st["title"]], [st["storm"], st["morning"]]]
    finish(END, "treehouse")

# ============================================================== 2. THE FOX DEN
class Fox(Snap):
    """Snap's build with new colours; a family fox, not the trickster."""
    ORA = (.78, .28, .07); CRM = (1, .93, .85); DARK = (.12, .06, .04); EYE = (.45, .25, .08)
    IRIS = (.45, .25, .08); LIDC = (.78, .28, .07); BROWC = (.35, .12, .03); LIDREST = .1
class FoxFern(Fox):
    ORA = (.95, .55, .22); CRM = (1, .96, .9); EYE = (.2, .45, .75)
    IRIS = (.2, .45, .75); LIDC = (.95, .55, .22); BROWC = (.5, .25, .1); LIDREST = .05

def make_fox(cls, loc, s, extra=None):
    ch = cls(loc, s); furify(ch, [(cls.ORA, 1.0), (cls.CRM, .7)], .03)
    return ch

def ep_foxden():
    st, en, nx, who, END = _timing("cozy02-foxden")
    bg, TINT = sky((.75, .8, .9), 1.0); sun, fill = golden_lights(2.6, (1, .85, .7))
    AUT, WIN, NIGHTB, DAWN, SPR = ((.95, .7, .5), 1.0, 2.8, (1, .78, .55)), ((.7, .78, .9), .9, 2.2, (.95, .95, 1)), \
        ((.06, .08, .16), .3, .2, (.6, .7, 1)), ((1, .7, .6), .9, 2.4, (1, .7, .5)), ((.6, .8, 1), 1.1, 3.4, (1, .95, .85))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["autumn"], NIGHTB); span(st["autumn"], st["winter"], AUT)
    span(st["winter"], st["blizzard"], WIN); span(st["blizzard"], st["dawn"], NIGHTB); span(st["dawn"], st["spring"], DAWN); span(st["spring"], END + 1, SPR)

    # ---- outdoor set at x=0: pine with a root den; snow ground. Spring copy at x=200 (green).
    def pine(x, y, s, col=(.08, .3, .16), snow=False, parent=None):
        e = empty((x, y, 0), parent); cyl((0, 0, 1.0 * s), .25 * s, 2.0 * s, (.3, .18, .1), parent=e, verts=10)
        for k in range(4):
            cone((0, 0, (1.6 + k * 1.1) * s), (1.9 - k * .38) * s, .05, 1.6 * s, col, parent=e, verts=14)
            if snow: cone((0, 0, (1.75 + k * 1.1) * s), (1.6 - k * .33) * s, .05, 1.0 * s, (.95, .96, 1), parent=e, verts=14)
        return e
    def den_set(X, season):
        snow = season != "spring"; gcol = (.92, .94, 1) if snow else (.3, .55, .18); gr = .6 if snow else .9
        ground(120, gcol, (X, 0, 0))
        if not snow: grass_patch((X, -2), (20, 12), 30000, (.3, .58, .16))
        r = random.Random(3 if snow else 4)
        for i in range(40):
            x, y = r.uniform(-30, 30), r.uniform(8, 40)
            pine(X + x, y, r.uniform(1.2, 2.2), snow=snow)
        big = pine(X + 0, 6, 3.2, snow=snow)
        sphere((X, 3.6, 0), (3.2, 2.4, 1.6), (.38, .26, .16) if not snow else (.9, .92, .98), seg=28, rough=.8)       # root mound
        for k in range(5):
            a = -1.1 + k * .55; cyl((X + math.sin(a) * 2.4, 3.6 - math.cos(a) * 1.9, .6), .18, 2.2, (.33, .2, .12), rot=(math.radians(70), 0, a), verts=8)
        doorway = sphere((X, 1.35, .55), (.85, .3, .75), (.05, .03, .02), seg=20)
        glow = sphere((X, 1.42, .5), (.6, .2, .5), (1, .6, .25), seg=16, emit=3 if True else 0)
        if not snow:
            for i in range(120):
                x, y = r.uniform(-10, 10), r.uniform(-6, 4)
                sphere((X + x, y, .06), (.07, .07, .05), r.choice([(1, .5, .7), (1, .9, .3), (.8, .6, 1), (1, 1, 1)]), seg=6)
        return doorway, glow
    den_set(0, "winter"); den_set(200, "spring")
    drift = sphere((0, 1.0, 0), (1.4, .8, .2), (.96, .97, 1), seg=20, rough=.7)            # snow drift that piles at the door
    def driftk(t, h, y=1.0): kl(drift, t, (0, y, 0)); ks(drift, t, (1.4, .8, h))
    driftk(0, .2)
    # interior set at x=-200: warm burrow with fire and moss bed
    IX = -200
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=(IX, 0, 0)); dome = bpy.context.object
    dome.scale = (11, 10, 5.0); assign(dome, mat((.36, .22, .13), .9))
    for p in dome.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_plane_add(size=24, location=(IX, 0, .01)); assign(bpy.context.object, mat((.32, .22, .14), .95))
    bed = sphere((IX - 1.4, 1.2, .18), (1.7, 1.2, .28), (.3, .5, .2), seg=24, rough=.95)
    for i in range(40):
        a = i * .157; sphere((IX - 1.4 + math.cos(a) * 1.5, 1.2 + math.sin(a) * 1.0, .32), (.18, .18, .1), (.25 + (i % 3) * .04, .45, .18), seg=8, rough=.95)
    fire = empty((IX + 2.2, .4, 0))
    for k in range(6): cyl((math.cos(k) * .25, math.sin(k) * .25, .1), .07, .7, (.3, .18, .1), rot=(math.radians(80), 0, k), parent=fire, verts=8)
    flame = sphere((0, 0, .45), (.28, .28, .5), (1, .55, .15), fire, seg=12, emit=12)
    fl = bpy.data.lights.new("fire", "POINT"); fl.energy = 600; fl.color = (1, .55, .25); fl.shadow_soft_size = .3
    flo = bpy.data.objects.new("fire", fl); sc.collection.objects.link(flo); flo.location = (IX + 2.2, .4, 1.0)
    k = 0.0; i = 0
    while k < END + 1:
        fl.energy = 560 + 140 * ((i * 37) % 5) / 4; fl.keyframe_insert("energy", frame=F(k)); ks(flame, k, (.28, .28, .45 + .1 * ((i * 13) % 3) / 2)); k += .25; i += 1
    rl = bpy.data.lights.new("room", "AREA"); rl.energy = 450; rl.size = 6; rl.color = (1, .75, .5)
    rlo = bpy.data.objects.new("room", rl); sc.collection.objects.link(rlo); rlo.location = (IX - 1, -5, 3.5); rlo.rotation_euler = (math.radians(60), 0, 0); rlo.visible_camera = False
    blanket = sphere((IX - 1.9, 1.1, .5), (.8, .7, .22), (.75, .25, .3), seg=20, rough=.9); ks(blanket, 0, 0)
    bowl = empty((IX - .2, .2, 0)); cyl((0, 0, .1), .25, .2, (.6, .4, .22), parent=bowl, verts=16)
    cyl((0, 0, .19), .22, .02, (.75, .12, .25), parent=bowl, verts=16); ks(bowl, 0, 0)
    pot = cyl((IX + 2.2, .4, .75), .32, .45, (.2, .2, .22), verts=16); ks(pot, 0, 0)
    mossball = sphere((0, 0, 0), (.3, .3, .2), (.3, .55, .22), seg=10, rough=.95); sk(mossball, 0, 0)
    logs = empty((0, 0, 0)); [cyl((0, -.15 + j * .15, .1 * j), .08, .9, (.4, .25, .12), rot=(0, math.radians(90), 0), parent=logs, verts=8) for j in range(3)]; ks(logs, 0, 0)
    snowfall(st["winter"], st["dawn"], (0, 0, 0), size=36, rate=700, name="snowA")
    snowfall(st["blizzard"], st["dawn"], (0, -2, 0), size=24, rate=2600, flake=.03, name="snowB")
    snowfall(st["moss"], st["soup"], (IX, 0, 30), size=2, rate=1, name="dummy")   # keeps particle sets independent

    R = make_fox(Fox, (0, 0, 0), 1.0); FN = make_fox(FoxFern, (0, 0, 0), .92)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8); belly = bpy.context.object  # Fern's round belly
    belly.parent = FN.rig; belly.location = (0, -.12, .68); belly.scale = (.44, .38, .5); assign(belly, mat(FoxFern.CRM, .6))
    bow = empty((-.2, .05, .45), FN.head)
    for sx in (-1, 1): sphere((sx * .08, 0, 0), (.08, .04, .06), (.95, .35, .55), bow, seg=10)
    sphere((0, 0, 0), (.04, .04, .04), (1, .85, .3), bow, seg=8)
    sc_ = empty((0, -.05, 1.22), R.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, 0)); scarf = bpy.context.object
    scarf.parent = sc_; scarf.scale = (1, .9, .7); assign(scarf, mat((.2, .45, .35), .7))
    CUBS = [make_fox(FoxFern if k else Fox, (0, 0, -60), .38) for k in range(2)]
    C = {"rusty": R, "fern": FN}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in (R, FN): ch.face(0, "neutral")
    for cb in CUBS: cb.face(0, "neutral")
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def carry(o, ch, t0, t1, loc=(0, -.45, 1.0)):
        o.parent = ch.rig; o.location = loc; sk(o, t0 - .05, 0); sk(o, t0, 1); sk(o, t1, 1); sk(o, t1 + .05, 0)
    def lie(ch, t, on=True): kr(ch.rig, t, (0, 75 if on else 0, 0)); kl(ch.rig, t, (0, 0, .35 if on else 0))
    OFFZ = -60

    # ---- hook: night, snow, Rusty digging at the door (we don't know why yet)
    tele(R, 0, .2, .2, 180); tele(FN, 0, 0, 0, 0, z=OFFZ); R.face(0, "determined")
    for i in range(16): kr(R.arms[i % 2], .2 + i * .3, (-100 if i % 4 < 2 else -40, 0, R.arms[i % 2]["side"] * 10))
    driftk(0, .9); driftk(nx["hook"], .6)
    snowfall(0, nx["hook"], (0, 0, 0), size=20, rate=1800, name="snowH")
    ccam(0, (-4.5, -6.5, 1.8), (0, 1.2, .9), 30, fstop=2.8, loc2=(-3.5, -5.5, 1.6), t2=nx["hook"]); sfx(0, "wind")
    t1 = text("He Dug Through the Snow", (-400, 0, 3.4), 1.0, (1, .85, .6), emit=.6)
    t2 = text("all night, so she could stay warm", (-400, 0, 1.8), .9, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-400, -12, 2.7), (-400, 0, 2.6), 35, fstop=8, loc2=(-400, -10.8, 2.7), t2=nx["title"])
    # ---- autumn intro, inside the den
    a = st["autumn"]; driftk(a, .05); tele(R, a, IX - .3, -.6, 20); tele(FN, a, IX - 1.4, 1.0, 10); lie(FN, a - .02, False)
    ccam(a, (IX - 5.5, -5.5, 2.2), (IX - .8, .5, .9), 28, fstop=3.5, loc2=(IX - 4.0, -4.6, 1.8), t2=nx["autumn"]); R.face(a, "happy"); FN.face(a, "happy")
    kr(FN.arms[0], a + 2, (-40, 0, -20))
    a = st["fern_smile"]; ccam(a, (IX - 1.6, -2.2, 1.4), None, 50, follow=FN, fz=1.5, fstop=1.8); FN.look(a, -5, -30)
    a = st["rusty_smile"]; ccam(a, (IX - 1.2, -3.6, 1.5), None, 50, follow=R, fz=1.5, fstop=1.8); R.look(a, 0, 25); R.face(a + .4, "happy")
    a = st["love_beat"]; ccam(a, (IX - .8, -5.0, 1.3), (IX - .85, .2, 1.1), 40, fstop=2.2); R.walk(a + .2, IX - .9, .3, 1.0, bounce=.04)
    R.at(a + 1.4, rz=0); kr(R.head, a + 1.6, (0, 0, 30)); kr(FN.head, a + 1.6, (0, 0, -30)); FN.face(a + 1.7, "laugh")
    # ---- winter: Fern rests, Rusty takes care of everything
    a = st["winter"]; tele(R, a, 1.5, -3.5, 150); tele(FN, a, 0, 0, 0, z=OFFZ)
    ccam(a, (6, -12, 4.5), (0, 3, 2.5), 28, fstop=5.6, loc2=(5, -10.5, 3.6), t2=nx["winter"]); R.face(a, "neutral")
    R.walk(a + 1, -.3, 1.0, 2.5, bounce=.04)
    a = st["care_beat"]; tele(FN, a, IX - 1.4, 1.1, 0); lie(FN, a); FN.face(a, "neutral"); tele(R, a, IX + 1.0, -.2, -120)
    ccam(a, (IX + .6, -3.2, 1.3), (IX - 1.2, 1.0, .7), 40, fstop=2.0); R.look(a + .2, 15, 0); R.face(a + .4, "sad")
    a = st["moss"]; tele(R, a, -6, -4, 60); tele(FN, a, 0, 0, 0, z=OFFZ); carry(mossball, R, a + .1, nx["moss_beat"])
    ccam(a, (-9.5, -7.5, 1.4), None, 34, follow=R, fz=1.0, fstop=2.0); R.walk(a + .3, -2, -1.8, 3.0, bounce=.05); R.face(a, "happy")
    a = st["moss_beat"]; tele(R, a, IX - 3, 1.0, 90); tele(FN, a, IX - 1.4, 1.1, 0); lie(FN, a)
    carry(mossball, R, a, a + 1.6); ccam(a, (IX - 2.6, -3.0, 1.6), (IX - 1.8, 1.0, .6), 40, fstop=2.2)
    R.walk(a + .2, IX - 2.2, .6, 1.0); kr(R.arms[0], a + 1.3, (-70, 0, 0)); kr(R.arms[1], a + 1.3, (-70, 0, 0)); FN.face(a + 1.6, "happy")
    a = st["wood"]; tele(R, a, 5, -5, -60); tele(FN, a, 0, 0, 0, z=OFFZ); carry(logs, R, a, nx["wood_beat"], (0, -.5, .9))
    ccam(a, (8, -8, 1.2), None, 30, follow=R, fz=1.0, fstop=2.0); R.face(a, "determined")
    R.walk(a + .1, 1.2, -1.0, 3.6, bounce=.07, steps_per_s=3); R.shake(a + 3.0, .6, 3)
    a = st["wood_beat"]; ccam(a, (-.2, -4.2, .35), (.2, -1.0, .2), 50, fstop=1.6); tele(R, a, .3, -2.6, 175)
    R.walk(a + .1, .3, -.9, 2.0, bounce=.04, steps_per_s=3); sfx(a, "crunch")
    a = st["soup"]; tele(R, a, IX + 1.6, -.2, 60); tele(FN, a, IX - 1.4, 1.1, 0); lie(FN, a); ks(pot, a - .05, 0); ks(pot, a, 1)
    ccam(a, (IX + 3.6, -3.6, 1.8), (IX + 1.9, .2, .9), 36, fstop=2.2); R.face(a, "happy")
    ks(bowl, a + 3.0, 0); ks(bowl, a + 3.2, 1); bowl.parent = None; kl(bowl, a + 3.2, (IX - .2, .2, 0))
    R.walk(a + 3.5, IX - .4, .5, 1.2, bounce=.03); ks(blanket, a + 4.8, 0); ks(blanket, a + 5.3, (.8, .7, .22)); sfx(a + 5, "whoosh")
    a = st["fern_thanks"]; ccam(a, (IX + .5, -1.6, 1.4), (IX - .3, 1.1, .5), 45, fstop=2.0); FN.face(a, "sad"); FN.look(a, -10, -30)
    a = st["rusty_fine"]; ccam(a, (IX + .2, -2.9, 1.6), None, 50, follow=R, fz=1.5, fstop=1.8); R.face(a, "happy"); R.look(a, 10, 30)
    a = st["soup_beat"]; ccam(a, (IX - 4.5, -4.5, 1.2), (IX - .8, .6, .8), 34, fstop=2.8, loc2=(IX - 4.0, -4.0, 1.4), t2=nx["soup_beat"])
    FN.face(a, "happy"); R.face(a + .5, "neutral"); R.look(a + 1.2, 0, 60)
    # ---- the blizzard; Rusty digs all night
    a = st["blizzard"]; tele(R, a, 0, 0, 0, z=OFFZ); tele(FN, a, 0, 0, 0, z=OFFZ)
    driftk(a, .2); driftk(a + 5, .7); driftk(nx["blizzard"], 1.0); sfx(a, "wind"); sfx(a + 4, "wind")
    ccam(a, (-5.5, -9, 1.5), (0, 1.5, 1.0), 30, fstop=4, loc2=(-3, -6.5, 1.0), t2=nx["blizzard"])
    a = st["snow_beat"]; tele(R, a, IX - .2, -.2, 180); tele(FN, a, IX - 1.4, 1.1, 0); lie(FN, a); FN.face(a, "neutral")
    _lid(FN, a + .1, 0)
    ccam(a, (IX - .2, -4.5, 1.0), (IX - .2, -.2, 1.2), 45, fstop=2.0); R.look(a + .3, 10, 0); R.face(a + .5, "determined"); R.look(a + 1.5, 0, 160)
    a = st["dig"]; tele(R, a, .2, .2, 180); tele(FN, a, 0, 0, 0, z=OFFZ); R.face(a, "determined")
    n = int((nx["dig_beat"] - a) / .3)
    for i in range(n): kr(R.arms[i % 2], a + .1 + i * .3, (-110 if i % 4 < 2 else -30, 0, R.arms[i % 2]["side"] * 10))
    driftk(a, 1.0); driftk(nx["dig_beat"], .25)
    ccam(a, (2.8, -4.2, 1.2), (.2, .6, .9), 34, fstop=2.0, loc2=(2.0, -3.6, 1.0), t2=nx["dig"])
    for t in range(int(a), int(nx["dig_beat"]), 1): sfx(t, "crunch")
    a = st["dig_beat"]; ccam(a, (0, -14, 4), (0, 2, 2.5), 24, fstop=8, loc2=(0, -16, 5), t2=nx["dig_beat"])
    # ---- dawn
    a = st["dawn"]; driftk(a, .1); tele(R, a, .4, -.6, 150); R.face(a, "neutral"); R.shake(a + .5, 2.0, 4)
    frost = sphere((0, 0, 0), (.42, .38, .12), (.97, .98, 1), R.head, seg=12); frost.location = (0, .05, .3); sk(frost, 0, 0); sk(frost, a - .05, 0); sk(frost, a, 1); sk(frost, nx["dawn_beat"], 1); sk(frost, nx["dawn_beat"] + .05, 0)
    ccam(a, (-1.8, -4.6, 1.4), None, 45, follow=R, fz=1.2, fstop=1.8); sfx(a + .5, "birds")
    a = st["dawn_beat"]; ccam(a, (-6, -10, 2.0), (0, 1, 1.5), 30, fstop=4, loc2=(-5, -9, 2.6), t2=nx["dawn_beat"]); R.face(a + .8, "happy"); R.look(a + .5, -15, 0)
    # ---- spring: the cubs
    a = st["spring"]; tele(R, a, 200 + 1.6, -1.6, -20); tele(FN, a, 200 - 1.4, -1.4, 20); kr(FN.rig, a - .02, (0, 75, 0)); lie(FN, a, False); belly.scale = (.44, .38, .5)
    ks(belly, a - .02, (.44, .38, .5)); ks(belly, a, (.3, .25, .3))
    for i, cb in enumerate(CUBS): tele(cb, a, 200 - .5 + i * .9, -1.9, 10 - i * 20); _lid(cb, a, 0); _lid(cb, a + 6.5 + i * .4, 1); cb.face(a + 6.6 + i * .4, "happy")
    ccam(a, (200, -14, 5.5), (200, 2, 2.5), 26, fstop=5.6, tgt2=(200, -1.6, .6), loc2=(200, -5.8, 1.2), t2=nx["spring"]); sfx(a + 1, "birds")
    R.face(a, "happy"); FN.face(a, "happy")
    a = st["cubs_beat"]; ccam(a, (200 + .3, -4.0, .5), (200 + .1, -1.9, .35), 55, fstop=1.6)
    for i, cb in enumerate(CUBS): cb.hop(a + .6 + i * .5, .25, .35); cb.face(a + .5, "laugh")
    a = st["fern_know"]; ccam(a, (200 - 1.8, -4.6, 1.4), None, 50, follow=FN, fz=1.4, fstop=1.8); FN.look(a, 0, -40); FN.face(a, "happy")
    a = st["rusty_shy"]; ccam(a, (200 + 1.0, -4.8, 1.5), None, 50, follow=R, fz=1.4, fstop=1.8); R.look(a, 15, 40); R.face(a, "smirk")
    a = st["fern_love"]; ccam(a, (200, -5.0, 1.2), (200, -1.5, 1.2), 42, fstop=2.0)
    R.walk(a, 200 + .4, -1.5, .8, bounce=.03); FN.walk(a, 200 - .4, -1.4, .8, bounce=.03); R.at(a + 1.0, rz=60); FN.at(a + 1.0, rz=-60)
    kr(R.head, a + 1.2, (10, 0, 15)); kr(FN.head, a + 1.2, (10, 0, -15)); _lid(R, a + 1.3, .2); _lid(FN, a + 1.3, .2)
    a = st["family_beat"]; ccam(a, (200 - 3, -8, 1.6), (200, -1.6, .8), 32, fstop=2.8, loc2=(200 - 2, -7, 1.4), t2=nx["family_beat"])
    for i, cb in enumerate(CUBS): cb.walk(a + .2, 200 - .2 + i * .4, -1.8, 1.0, bounce=.1)
    a = st["ending"]; ccam(a, (200 + 6, -16, 3.0), (200, 1, 1.6), 30, fstop=4, loc2=(200 + 2, -18, 4.0), t2=END)
    show(text("Rusty & Fern", (200, 4, 7.5), .9, (1, .85, .6), emit=1.0), st["end"] + .8, pop=.5)
    for k, m in (("hook", "sad"), ("title", "cozy"), ("winter", "tender"), ("blizzard", "storm"), ("dig", "tense"), ("dawn", "hope"),
                 ("spring", "cozy"), ("fern_know", "tender")):
        mood(0 if k == "hook" else st[k], m)
    CUES["rain"] = []
    finish(END, "foxden")


# ================================================================== 9.5 upgrade: set dressing, materials, light, life
def _shade_snow():
    """Every near-white, non-glowing material becomes real snow: subsurface glow, soft bumps, tiny sparkles."""
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.get("snowed"): continue
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b: continue
        c = b.inputs["Base Color"].default_value
        if min(c[0], c[1], c[2]) < .88 or b.inputs["Emission Strength"].default_value > 0 or b.inputs["Base Color"].is_linked: continue
        nt = m.node_tree; m["snowed"] = 1
        b.inputs["Subsurface Weight"].default_value = .35; b.inputs["Subsurface Radius"].default_value = (.9, .95, 1.2)
        b.inputs["Roughness"].default_value = .55
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 140
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = 0; e[0].color = (1, 1, 1, 1); e[1].position = .05; e[1].color = (0, 0, 0, 1)
        nt.links.new(vo.outputs["Distance"], rp.inputs[0])
        b.inputs["Emission Color"].default_value = (.85, .92, 1, 1)
        mth = nt.nodes.new("ShaderNodeMath"); mth.operation = "MULTIPLY"; mth.inputs[1].default_value = 1.6
        nt.links.new(rp.outputs[0], mth.inputs[0]); nt.links.new(mth.outputs[0], b.inputs["Emission Strength"])

def _wood(col, scale=6):
    """Wood with grain instead of a flat colour."""
    m = bpy.data.materials.new("wood"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .75
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 6; w.inputs["Detail"].default_value = 3
    r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].color = (col[0] * .6, col[1] * .6, col[2] * .6, 1); e[1].color = (min(1, col[0] * 1.25), min(1, col[1] * 1.2), col[2] * 1.1, 1)
    nt.links.new(w.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .2
    nt.links.new(w.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def lantern(loc, parent=None, glow=1.0, light=120, hang=0):
    """Little glowing lantern: frame, warm glass and a real light so it lights faces nearby."""
    e = empty(loc, parent)
    cyl((0, 0, .02), .09, .04, (.15, .1, .07), parent=e, verts=12); cyl((0, 0, .26), .07, .04, (.15, .1, .07), parent=e, verts=12)
    sphere((0, 0, .14), (.07, .07, .1), (1, .7, .3), e, seg=12, emit=6 * glow)
    for a in range(4): cyl((math.cos(a * 1.57) * .075, math.sin(a * 1.57) * .075, .14), .008, .24, (.15, .1, .07), parent=e, verts=6)
    if hang: cyl((0, 0, .28 + hang / 2), .006, hang, (.2, .18, .15), parent=e, verts=4)
    if light:
        l = bpy.data.lights.new("lant", "POINT"); l.energy = light; l.color = (1, .62, .3); l.shadow_soft_size = .15
        lo = bpy.data.objects.new("lant", l); sc.collection.objects.link(lo); lo.parent = e; lo.location = (0, 0, .14)
    return e

def fairy_lights(p0, p1, sag=.35, n=14, cols=((1, .75, .35), (1, .55, .5), (.9, .85, .5))):
    """A sagging string of tiny warm bulbs between two points."""
    for i in range(n + 1):
        u = i / n; x = p0[0] + (p1[0] - p0[0]) * u; y = p0[1] + (p1[1] - p0[1]) * u
        z = p0[2] + (p1[2] - p0[2]) * u - sag * 4 * u * (1 - u)
        sphere((x, y, z), (.035, .035, .045), cols[i % len(cols)], seg=8, emit=9)
        if i < n:
            v = (i + .5) / n; zz = p0[2] + (p1[2] - p0[2]) * v - sag * 4 * v * (1 - v)
            cyl((p0[0] + (p1[0] - p0[0]) * v, p0[1] + (p1[1] - p0[1]) * v, zz), .004, math.dist(p0, p1) / n * 1.05, (.1, .12, .08),
                rot=(0, math.radians(90), math.atan2(p1[1] - p0[1], p1[0] - p0[0])), verts=4)

def rock(loc, s, snow=True, seed=0):
    r = random.Random(seed)
    o = sphere(loc, (s * r.uniform(.9, 1.4), s * r.uniform(.8, 1.1), s * r.uniform(.45, .7)), (.36, .36, .4), seg=10, rough=.9)
    o.rotation_euler = (0, 0, r.uniform(0, 6.28))
    if snow: sphere((loc[0], loc[1], loc[2] + s * .45), (s * 1.05, s * .9, s * .25), (.96, .97, 1), seg=12, rough=.7)
    return o

def log_pile(loc, rz=0):
    e = empty(loc); e.rotation_euler = (0, 0, math.radians(rz)); m = _wood((.4, .26, .15), 3)
    for i, (x, z) in enumerate(((-.22, .12), (0, .12), (.22, .12), (-.11, .32), (.11, .32), (0, .52))):
        c = cyl((x, 0, z), .11, 1.1, (.4, .26, .15), rot=(math.radians(90), 0, 0), parent=e, verts=10); assign(c, m)
        cyl((x, -.555, z), .095, .01, (.75, .6, .4), rot=(math.radians(90), 0, 0), parent=e, verts=10)
    if globals().get('_LOGSNOW', True): sphere((0, 0, .68), (.4, .6, .1), (.96, .97, 1), e, seg=12, rough=.7)
    return e

def breathe(chs, t0, t1, period=1.7, amt=.018):
    """Soft idle breathing so nobody stands frozen."""
    for j, ch in enumerate(chs):
        k = t0 + j * .37; i = 0
        while k < t1:
            ks(ch.rig, k, (1, 1, 1 + (amt if i % 2 else 0))); k += period / 2; i += 1

def alive(chs, t0, t1, busy=()):
    """Small life between lines: slow tail swish and a soft head tilt every few seconds."""
    r = random.Random(5)
    for ch in chs:
        if hasattr(ch, "tail"):
            k = t0 + r.uniform(0, .8); i = 0
            while k < t1: kr(ch.tail, k, (0, 0, 9 if i % 2 else -9)); k += 1.1 + r.uniform(0, .5); i += 1

def winter_dress(IX, END, snow=True):
    """Detail for the fox den in winter: outside path, logs, rocks, lanterns, berries; inside a lived-in home."""
    r = random.Random(11)
    # outside: lantern post by the door, fairy lights over the entrance, logs, rocks, berry bushes, far hills
    post = cyl((1.7, .9, .55), .05, 1.1, (.3, .2, .12), verts=8); assign(post, _wood((.35, .22, .12)))
    cyl((1.55, .9, 1.08), .03, .32, (.3, .2, .12), rot=(0, math.radians(90), 0), verts=6)
    lantern((1.42, .9, .8), hang=.18, light=35, glow=.7)
    fairy_lights((-1.9, 2.0, 1.45), (1.9, 2.0, 1.45), sag=.25, n=16)
    log_pile((-2.6, 1.4, 0), 70)
    for i in range(9): rock((r.uniform(-6, 6), r.uniform(-1, 5), 0), r.uniform(.2, .45), snow=snow, seed=i)
    for i, (x, y) in enumerate(((2.8, 1.8), (-3.4, 2.6), (4.2, .5))):
        berry_bush((x, y, 0), .8, berries=12, seed=i)
        if snow: sphere((x, y, .55), (.55, .5, .15), (.96, .97, 1), seg=12, rough=.7)
    for i in range(6):                                 # distant snowy hills: depth behind the pines
        h = sphere((-60 + i * 24 + r.uniform(-6, 6), 70 + r.uniform(0, 15), 0), (r.uniform(18, 26), 12, r.uniform(8, 14)), (.8, .85, .95) if snow else (.45, .6, .4), seg=20, rough=.9)
    for o in bpy.data.objects:                         # aerial haze: far pines go paler and bluer
        if o.type == "MESH" and o.location.y > 18 and o.parent and o.parent.type == "EMPTY" and o.data.materials:
            b = o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
            if b[1] > b[0] and b[1] < .5: assign(o, mat((.45, .58, .62), .8))
    # inside: plank floor, roots in the ceiling, shelves with glowing jars, hanging herbs and lanterns, books, rug rings
    fl = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.location.x - IX) < .01 and abs(o.location.z - .01) < .001]
    for o in fl: assign(o, _wood((.42, .28, .16), 2.5))
    for i in range(9):
        a = i * .7; cyl((IX + math.cos(a) * 5, math.sin(a) * 4.5, 3.6 + r.uniform(-.3, .4)), .09, r.uniform(2, 4), (.3, .19, .11),
                       rot=(math.radians(r.uniform(60, 120)), 0, a + 1.57), verts=8)
    shelf = empty((IX - 3.4, 4.4, 1.1)); shelf.rotation_euler = (0, 0, math.radians(-12))
    for z in (0, .75):
        b = cyl((0, 0, z), .02, 2.2, (.4, .26, .15), rot=(0, math.radians(90), 0), parent=shelf, verts=4); b.scale = (14, 1, 1); assign(b, _wood((.45, .3, .17)))
        for j in range(5):
            c = [(1, .75, .3), (.95, .45, .3), (.6, .85, .4), (1, .9, .5), (.9, .6, .8)][(j + int(z * 4)) % 5]
            sphere((-.85 + j * .42, 0, z + .17), (.09, .09, .14), c, shelf, seg=10, emit=1.2 if j % 2 == 0 else 0)
    for j in range(4):                                  # a short stack of books
        bk = cyl((IX + 2.6, 4.2, .06 + j * .09), .02, .5, [(.6, .2, .2), (.2, .35, .55), (.75, .6, .25), (.3, .5, .3)][j], rot=(0, math.radians(90), j * .2), verts=4)
        bk.scale = (4, 14, 1)
    for k, (x, y) in enumerate(((IX - 2.6, -.6), (IX + .8, 2.4), (IX + 3.0, -.2))):
        lantern((x, y, 2.9), hang=.8, light=70, glow=.8)
    for k in range(6):                                  # bundles of dried herbs and flowers on the ceiling
        hx, hy = IX - 3 + k * 1.1, 2.8 - (k % 2) * .5
        cyl((hx, hy, 3.3), .005, .5, (.3, .25, .15), verts=4)
        for q in range(5): sphere((hx + r.uniform(-.08, .08), hy + r.uniform(-.05, .05), 2.95 + r.uniform(-.05, .05)), (.05, .05, .12),
                                  [(.55, .7, .35), (.85, .55, .7), (.95, .8, .4)][k % 3], seg=6, rough=.9)
    for k, (rr, c) in enumerate(((1.6, (.75, .35, .25)), (1.25, (.95, .8, .5)), (.9, (.55, .3, .35)), (.55, (.95, .75, .45)))):
        d = cyl((IX + .8, -.6, .015 + k * .002), rr, .01, c, verts=40); d.scale = (1, .75, 1)
    for i in range(7):                                  # glowing mushrooms along the wall: magic and warmth
        a = .5 + i * .32; x, y = IX + math.cos(a) * 5.5, 3.6 + math.sin(a) * 1.2
        cyl((x, y, .12), .03, .24, (.95, .9, .8), verts=6); sphere((x, y, .26), (.12, .12, .07), (1, .6, .35), seg=10, emit=2.5)
    for i in range(3):                                  # pillows by the bed
        sphere((IX - 2.6 + i * .5, 2.0, .4), (.28, .2, .14), [(.85, .55, .4), (.6, .75, .55), (.9, .8, .55)][i], seg=14, rough=.95)
    dome = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.location.x - IX) < .01 and o.scale.x > 10]
    for o in dome:                                      # earthy wall: packed soil, roots, stones
        m = bpy.data.materials.new("earth"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = .65
        rp = nt.nodes.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements
        e[0].position = .35; e[0].color = (.2, .12, .07, 1); e[1].position = .7; e[1].color = (.5, .33, .2, 1)
        nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .6
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); assign(o, m)
    win = empty((IX + 1.2, 8.6, 2.0)); win.rotation_euler = (math.radians(90), 0, 0)     # round window to the snowy night
    bpy.ops.mesh.primitive_torus_add(major_radius=.75, minor_radius=.09, location=(0, 0, 0)); fr = bpy.context.object; fr.parent = win; assign(fr, _wood((.4, .26, .15)))
    g = cyl((0, 0, -.02), .72, .02, (.55, .7, 1), parent=win, verts=32); assign(g, mat((.35, .5, .9), .3, emit=.5))
    for a in (0, 1.57): b2 = cyl((0, 0, 0), .025, 1.45, (.4, .26, .15), rot=(0, math.radians(90), a), parent=win, verts=6)
    if snow: _shade_snow()

def rim_lights(day=True):
    """Cool back light that outlines the fur, like the reference films."""
    l = bpy.data.lights.new("rim", "AREA"); l.energy = 900 if day else 500; l.size = 8; l.color = (.75, .85, 1) if day else (.55, .65, 1)
    o = bpy.data.objects.new("rim", l); sc.collection.objects.link(o); o.visible_camera = False
    o.location = (-3, 9, 5); o.rotation_euler = (math.radians(-60), 0, math.radians(200))
    l2 = bpy.data.lights.new("rimIn", "AREA"); l2.energy = 260; l2.size = 4; l2.color = (1, .7, .45)
    o2 = bpy.data.objects.new("rimIn", l2); sc.collection.objects.link(o2); o2.visible_camera = False
    o2.location = (-200 - 1, 5, 3.2); o2.rotation_euler = (math.radians(-55), 0, math.radians(180))
    return l, l2

def ep_cubsnow():
    """Part 2: the cubs' first snow; Dad catches a cold; the cubs dig the door for him."""
    st, en, nx, who, END = _timing("cozy03-cubsnow")
    UP = os.environ.get("UPGRADE", "1") == "1"
    bg, TINT = sky((.75, .8, .9), 1.0); sun, fill = golden_lights(2.6, (1, .85, .7))
    WIN, NIGHTB, DAWN = ((.72, .8, .95), 1.0, 2.6, (1, .95, .9)), ((.06, .08, .16), .3, .2, (.6, .7, 1)), ((1, .7, .6), .9, 2.4, (1, .7, .5))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["first_snow"], NIGHTB); span(st["first_snow"], st["cold"], WIN); span(st["cold"], st["dawn"], NIGHTB); span(st["dawn"], END + 1, DAWN)

    def pine(x, y, s, col=(.08, .3, .16)):
        e = empty((x, y, 0)); cyl((0, 0, 1.0 * s), .25 * s, 2.0 * s, (.3, .18, .1), parent=e, verts=10)
        for k in range(4):
            cone((0, 0, (1.6 + k * 1.1) * s), (1.9 - k * .38) * s, .05, 1.6 * s, col, parent=e, verts=14)
            cone((0, 0, (1.75 + k * 1.1) * s), (1.6 - k * .33) * s, .05, 1.0 * s, (.95, .96, 1), parent=e, verts=14)
        return e
    ground(120, (.92, .94, 1), (0, 0, 0)); r = random.Random(3)
    for i in range(40): pine(r.uniform(-30, 30), r.uniform(8, 40), r.uniform(1.2, 2.2))
    pine(0, 6, 3.2)
    sphere((0, 3.6, 0), (3.2, 2.4, 1.6), (.9, .92, .98), seg=28, rough=.8)
    for k in range(5):
        a = -1.1 + k * .55; cyl((math.sin(a) * 2.4, 3.6 - math.cos(a) * 1.9, .6), .18, 2.2, (.33, .2, .12), rot=(math.radians(70), 0, a), verts=8)
    sphere((0, 1.35, .55), (.85, .3, .75), (.05, .03, .02), seg=20); sphere((0, 1.42, .5), (.6, .2, .5), (1, .6, .25), seg=16, emit=3)
    for i in range(14):                                   # little snow mounds the cubs play in
        sphere((r.uniform(-7, 7), r.uniform(-6, 0), 0), (r.uniform(.4, .9),) * 2 + (r.uniform(.15, .35),), (.95, .96, 1), seg=12, rough=.8)
    drift = sphere((0, 1.0, 0), (1.4, .8, .2), (.96, .97, 1), seg=20, rough=.7)
    def driftk(t, h): kl(drift, t, (0, 1.0, 0)); ks(drift, t, (1.4, .8, h))
    driftk(0, .2)
    IX = -200
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=(IX, 0, 0)); dome = bpy.context.object
    dome.scale = (11, 10, 5.0); assign(dome, mat((.36, .22, .13), .9))
    for p in dome.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_plane_add(size=24, location=(IX, 0, .01)); assign(bpy.context.object, mat((.32, .22, .14), .95))
    sphere((IX - 1.4, 1.2, .18), (1.7, 1.2, .28), (.3, .5, .2), seg=24, rough=.95)
    for i in range(40):
        a = i * .157; sphere((IX - 1.4 + math.cos(a) * 1.5, 1.2 + math.sin(a) * 1.0, .32), (.18, .18, .1), (.25 + (i % 3) * .04, .45, .18), seg=8, rough=.95)
    fire = empty((IX + 2.2, .4, 0))
    for k in range(6): cyl((math.cos(k) * .25, math.sin(k) * .25, .1), .07, .7, (.3, .18, .1), rot=(math.radians(80), 0, k), parent=fire, verts=8)
    flame = sphere((0, 0, .45), (.28, .28, .5), (1, .55, .15), fire, seg=12, emit=4)
    fl = bpy.data.lights.new("fire", "POINT"); fl.energy = 420; fl.color = (1, .55, .25); fl.shadow_soft_size = .3
    flo = bpy.data.objects.new("fire", fl); sc.collection.objects.link(flo); flo.location = (IX + 2.2, .4, 1.0)
    k = 0.0; i = 0
    while k < END + 1:
        fl.energy = 380 + 100 * ((i * 37) % 5) / 4; fl.keyframe_insert("energy", frame=F(k)); ks(flame, k, (.28, .28, .45 + .1 * ((i * 13) % 3) / 2)); k += .25; i += 1
    rl = bpy.data.lights.new("room", "AREA"); rl.energy = 450; rl.size = 6; rl.color = (1, .75, .5)
    rlo = bpy.data.objects.new("room", rl); sc.collection.objects.link(rlo); rlo.location = (IX - 1, -5, 3.5); rlo.rotation_euler = (math.radians(60), 0, 0); rlo.visible_camera = False
    blanket = sphere((IX - 1.6, 1.0, .55), (.9, .7, .25), (.2, .45, .35), seg=20, rough=.9); ks(blanket, 0, 0)
    snowball = sphere((0, 0, 0), (.2, .2, .2), (.97, .98, 1), seg=14, rough=.8); sk(snowball, 0, 0)
    snowfall(st["first_snow"], st["cold"], (0, -2, 0), size=30, rate=500, flake=.04, name="snowA")
    snowfall(0, st["first_snow"], (0, 0, 0), size=20, rate=1800, name="snowH")
    snowfall(st["storm"], st["dawn"], (0, -2, 0), size=24, rate=2600, flake=.03, name="snowB")
    snowfall(st["cold"], st["story"], (IX, 0, 30), size=2, rate=1, name="dummy")

    if UP: winter_dress(IX, END); rim_lights()
    R = make_fox(Fox, (0, 0, 0), 1.0); FN = make_fox(FoxFern, (0, 0, 0), .92)
    bow = empty((-.2, .05, .45), FN.head)
    for sx in (-1, 1): sphere((sx * .08, 0, 0), (.08, .04, .06), (.95, .35, .55), bow, seg=10)
    sc_ = empty((0, -.05, 1.22), R.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, 0)); scarf = bpy.context.object
    scarf.parent = sc_; scarf.scale = (1, .9, .7); assign(scarf, mat((.2, .45, .35), .7))
    BR, JU = make_fox(Fox, (0, 0, -60), .5), make_fox(FoxFern, (0, 0, -60), .48)
    jb = empty((-.2, .05, .45), JU.head); sphere((0, 0, 0), (.07, .04, .05), (1, .8, .3), jb, seg=8)   # Juniper's little bow
    C = {"rusty": R, "fern": FN, "juni": JU, "bramble": BR}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in C.values(): ch.face(0, "neutral")
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def lie(ch, t, on=True):
        for tt, o in ((t - 1 / FPS, not on), (t, on)):
            kr(ch.rig, tt, (0, 75 if o else 0, 0)); kl(ch.rig, tt, (0, 0, .35 if o else 0))
    def shiver(ch, t, dur):
        k, j = t, 0
        while k < t + dur: kr(ch.head, k, (0, 0, 5 if j % 2 else -5)); k += .07; j += 1
        kr(ch.head, k, (0, 0, 0))
    def dig(ch, t0, t1, ph=0):
        for i in range(int((t1 - t0) / .28)): kr(ch.arms[i % 2], t0 + ph + i * .28, (-110 if i % 4 < 2 else -30, 0, ch.arms[i % 2]["side"] * 10))
    for ch in C.values(): kr(ch.rig, 0, (0, 0, 0)); kl(ch.rig, 0, (0, 0, 0))
    OFFZ = -60
    def away(t, *chs):
        for ch in chs: tele(ch, t, 0, 0, 0, z=OFFZ)

    # ---- hook: night blizzard, two tiny cubs digging at the door
    tele(BR, 0, -.35, .25, 180); tele(JU, 0, .35, .3, 180); away(0, R, FN)
    for ch in (BR, JU): ch.face(0, "determined")
    dig(BR, .2, nx["hook"]); dig(JU, .2, nx["hook"], .14); driftk(0, .95); driftk(nx["hook"], .65)
    ccam(0, (-2.6, -3.8, .7), (0, .8, .5), 30, fstop=2.4, loc2=(-2.0, -3.2, .6), t2=nx["hook"]); sfx(0, "wind")
    t1 = text("This Time, It Was Their Turn", (-400, 0, 3.4), .9, (1, .85, .6), emit=.6)
    t2 = text("Part 2", (-400, 0, 1.9), .9, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-400, -12, 2.7), (-400, 0, 2.6), 35, fstop=8, loc2=(-400, -10.8, 2.7), t2=nx["title"])
    # ---- the first snow, daytime play
    a = st["first_snow"]; driftk(a, .1)
    tele(R, a, 1.8, -1.0, -30); tele(FN, a, 2.8, -.6, -40); tele(BR, a, -1.0, -2.2, 20); tele(JU, a, -.2, -2.6, -10)
    for ch in C.values(): ch.face(a, "happy")
    ccam(a, (-2, -11, 3.0), (0, -1, 1.0), 30, fstop=4, loc2=(-1, -9, 2.2), t2=nx["first_snow"]); sfx(a + .5, "birds")
    BR.hop(a + 2.0, .3, .4); JU.hop(a + 3.0, .3, .4); BR.hop(a + 5.0, .3, .4)
    a = st["juni_wow"]; ccam(a, (-.4, -4.6, .6), None, 50, follow=JU, fz=1.45, fstop=1.8); JU.look(a, -35, 0); JU.face(a, "laugh")
    a = st["play_beat"]; ccam(a, (-4.5, -6.5, 1.0), (-.6, -2.4, .4), 34, fstop=2.4)
    JU.hop(a + .3, .35, .4); BR.walk(a + .2, -2.6, -3.2, 1.6, bounce=.1, steps_per_s=4)
    a = st["play"]; tele(R, a, 0, -3.5, 90); tele(BR, a, -2.5, -3.0, -90); tele(JU, a, -3.2, -1.8, -60)
    ccam(a, (3, -10, 1.6), None, 30, follow=R, fz=.8, fstop=2.4); R.face(a, "laugh")
    R.walk(a + .3, -2.0, -3.2, 2.5, bounce=.06, steps_per_s=3); BR.walk(a + .2, -5.0, -3.5, 2.5, bounce=.1, steps_per_s=4); JU.walk(a + .2, -5.5, -2.0, 2.6, bounce=.1, steps_per_s=4)
    kl(snowball, a + 3.5, (-1.0, -3.0, .2)); sk(snowball, a + 3.45, 0); sk(snowball, a + 3.5, 1); kl(snowball, a + 4.3, (-4.6, -3.2, .6)); sk(snowball, a + 4.35, 0)
    JU.hop(a + 4.4, .3, .4); BR.face(a + 4.4, "laugh"); sfx(a + 4.3, "pop")
    a = st["snowball_beat"]; ccam(a, (-1.6, -5.2, .9), None, 45, follow=R, fz=1.3, fstop=1.8); shiver(R, a + .8, 1.4); R.face(a + .6, "sad")
    # ---- Dad has a cold
    a = st["cold"]; tele(R, a, IX - 1.4, 1.1, 0); lie(R, a); tele(FN, a, IX - .1, .1, 60); tele(BR, a, IX + 1.0, -1.2, 120); tele(JU, a, IX + 1.5, -.8, 140)
    ks(blanket, a - .05, 0); ks(blanket, a + .2, (.9, .7, .25)); shiver(R, a + 1.0, 4.0); R.face(a, "sad")
    ccam(a, (IX - 4.5, -4.5, 2.0), (IX - 1.0, .6, .7), 30, fstop=3.2, loc2=(IX - 3.8, -3.8, 1.6), t2=nx["cold"])
    a = st["fern_rest"]; ccam(a, (IX + 1.4, -2.8, 1.6), None, 50, follow=FN, fz=1.65, fstop=1.8); FN.look(a, -10, -40)
    a = st["rest_beat"]; ccam(a, (IX - 1.2, -1.6, .9), (IX - 1.4, 1.0, .6), 45, fstop=2.0); _lid(R, a + .6, 0); R.face(a + .5, "neutral")
    a = st["story"]; tele(FN, a, IX + 1.2, -.3, -40); tele(BR, a, IX + .1, -1.1, 30); tele(JU, a, IX + 1.6, -1.5, 0)
    for ch in (BR, JU): ch.face(a, "neutral"); ch.look(a + .2, 10, 30)
    ccam(a, (IX + 5.2, -5.6, 1.7), (IX + .9, -.7, .7), 34, fstop=2.8, loc2=(IX + 4.4, -4.8, 1.5), t2=nx["story"]); FN.face(a, "happy")
    a = st["bramble_ask"]; ccam(a, (IX + .9, -3.6, .75), None, 50, follow=BR, fz=1.45, fstop=1.6); BR.look(a, 15, 30)
    a = st["fern_smile"]; ccam(a, (IX - 1.0, -3.0, 1.6), None, 50, follow=FN, fz=1.65, fstop=1.8); FN.look(a, 15, -40); FN.face(a, "happy")
    a = st["story_beat"]; ccam(a, (IX + 2.6, -3.8, .8), (IX - 1.4, 1.0, .6), 32, fstop=2.2)
    for ch in (BR, JU): ch.look(a + .3, 0, 120); ch.face(a + .4, "sad")
    # ---- the storm
    a = st["storm"]; away(a, R, FN, BR, JU); driftk(a, .2); driftk(a + 4, .7); driftk(nx["storm"], 1.0); sfx(a, "wind"); sfx(a + 4, "wind")
    ccam(a, (-5.5, -9, 1.5), (0, 1.5, 1.0), 30, fstop=4, loc2=(-3, -6.5, 1.0), t2=nx["storm"])
    a = st["storm_beat"]; tele(R, a, IX - 1.4, 1.1, 0); lie(R, a); _lid(R, a, 0); tele(BR, a, IX + .3, -1.0, 170); tele(JU, a, IX + .9, -1.2, 170)
    ccam(a, (IX + 3.0, -4.2, 1.1), (IX - .2, .1, .6), 34, fstop=2.4); BR.face(a, "sad"); JU.face(a, "sad")
    a = st["juni_idea"]; ccam(a, (IX + .4, -3.6, .75), None, 50, follow=JU, fz=1.45, fstop=1.6); JU.look(a, 10, -30); JU.face(a, "determined"); tele(JU, a, IX + .9, -1.2, -10)
    # ---- the cubs dig all night
    a = st["dig"]; tele(BR, a, -.35, .25, 180); tele(JU, a, .35, .3, 180); away(a, R)
    for ch in (BR, JU): ch.face(a, "determined")
    dig(BR, a, nx["dig_beat"]); dig(JU, a, nx["dig_beat"], .14); driftk(a, 1.0); driftk(nx["dig_beat"], .25)
    ccam(a, (1.8, -2.8, .8), (0, .6, .5), 34, fstop=2.0, loc2=(1.2, -2.3, .6), t2=a + 5)
    ccam(a + 5, (0, -2.0, .35), (0, .4, .5), 28, fstop=2.0)
    for t in range(int(a), int(nx["dig_beat"])): sfx(t, "crunch")
    a = st["dig_beat"]; ccam(a, (0, -14, 4), (0, 2, 2.5), 24, fstop=8, loc2=(0, -16, 5), t2=nx["dig_beat"])
    # ---- dawn: Dad wakes, finds them asleep in the snow
    a = st["dawn"]; driftk(a, .05)
    tele(BR, a, -.5, -.7, 90); tele(JU, a, .3, -.9, -80); lie(BR, a); lie(JU, a); _lid(BR, a, 0); _lid(JU, a, 0)
    tele(R, a, -4.2, -1.2, -90); lie(R, a, False); R.face(a, "neutral"); R.walk(a + 2.0, -1.6, -1.1, 2.4, bounce=.03)
    for ch in (BR, JU):
        fr = sphere((0, 0, 0), (.42, .38, .12), (.97, .98, 1), ch.head, seg=12); fr.location = (0, .05, .3); sk(fr, 0, 0); sk(fr, a - .05, 0); sk(fr, a, 1); sk(fr, nx["hug_beat"], 1); sk(fr, nx["hug_beat"] + .05, 0)
    ccam(a, (2.6, -5.2, 1.4), (-.6, -.8, .5), 32, fstop=2.8, loc2=(2.0, -4.4, 1.2), t2=nx["dawn"]); sfx(a + .5, "birds")
    a = st["dawn_beat"]; ccam(a, (.4, -3.0, .5), (-.1, -.8, .25), 45, fstop=1.6); R.at(a, rz=-110)
    a = st["rusty_who"]; ccam(a, (-2.4, -4.8, 1.6), None, 45, follow=R, fz=1.4, fstop=1.8); R.look(a, 25, 40); R.face(a, "sad")
    a = st["bramble_yes"]; lie(BR, a, False); _lid(BR, a, 1); BR.face(a, "happy")
    ccam(a, (.7, -2.9, .75), None, 50, follow=BR, fz=1.45, fstop=1.6); BR.look(a, -20, -40)
    a = st["hug_beat"]; lie(JU, a, False); _lid(JU, a, 1); JU.face(a, "happy"); tele(FN, a, 1.6, -2.6, 40); FN.face(a, "happy")
    kr(R.head, a + .3, (15, 0, 0)); kr(R.arms[0], a + .4, (-60, 0, 0)); kr(R.arms[1], a + .4, (-60, 0, 0)); R.face(a + .3, "happy")
    FN.walk(a + .2, .9, -1.6, 1.6, bounce=.03)
    ccam(a, (-3.5, -6.5, 1.3), (-.4, -1.2, .6), 32, fstop=2.8, loc2=(-3.0, -5.8, 1.2), t2=nx["hug_beat"])
    a = st["ending"]; ccam(a, (5, -14, 3.0), (0, 1, 1.4), 30, fstop=4, loc2=(2, -17, 4.0), t2=END)
    show(text("Rusty, Fern, Juniper & Bramble", (0, 5, 7.5), .8, (1, .85, .6), emit=1.0), st["end"] + .8, pop=.5)
    for k, m in (("hook", "tense"), ("title", "cozy"), ("cold", "tender"), ("storm", "storm"), ("dig", "tense"), ("dawn", "hope"), ("rusty_who", "tender")):
        mood(0 if k == "hook" else st[k], m)
    if UP:
        breathe(list(C.values()), 0, END); alive(list(C.values()), 0, END); CUES["rich"] = True
        CUES["amb"] = [[0, st["title"], "storm"], [st["first_snow"], st["cold"], "wind"], [st["cold"], st["storm"], "fire"],
                       [st["storm"], st["storm_beat"], "storm"], [st["storm_beat"], st["dig"], "fire"], [st["dig"], st["dawn"], "storm"], [st["dawn"], END, "wind"]]
        sfx(st["cold"] + .05, "blanket"); sfx(st["snowball_beat"] + 1.0, "sniff"); sfx(st["cold"] + 1.5, "sniff")
        for k in range(6): sfx(st["dawn"] + 2.0 + k * .4, "step")
        for k in range(5): sfx(st["play"] + .3 + k * .5, "step")
    CUES["rain"] = []
    finish(END, "cubsnow")


# ================================================================== Part 3: the scared cub finds his sister
def fireflies(center, size, n, t0, t1, seed=1, z=(.3, 2.2)):
    """Glowing fireflies drifting slowly; hidden before t0."""
    r = random.Random(seed)
    for i in range(n):
        o = sphere((center[0], center[1], -50), (.035, .035, .035), (1, .9, .35), seg=6, emit=18); sk(o, 0, 0)
        if t0 > 0: sk(o, t0 - .05, 0)
        sk(o, t0, 1); k = t0; x, y = center[0] + r.uniform(-size, size), center[1] + r.uniform(-size * .6, size * .6)
        while k < t1:
            kl(o, k, (x + r.uniform(-.4, .4), y + r.uniform(-.4, .4), r.uniform(*z))); k += r.uniform(1.2, 2.0)
            sk(o, k - .3, r.uniform(.5, 1.2))

def butterfly(col=(1, .82, .2)):
    e = empty((0, 0, -50)); wings = []
    for sx in (-1, 1):
        p = empty((0, 0, 0), e); sphere((sx * .09, 0, 0), (.09, .06, .012), col, p, seg=10, emit=1.5); wings.append((p, sx))
    sphere((0, 0, 0), (.015, .06, .015), (.15, .1, .05), e, seg=6)
    return e, wings

def flap(wings, t0, t1, rate=.12):
    k = t0; i = 0
    while k < t1:
        for p, sx in wings: kr(p, k, (0, sx * (55 if i % 2 else -10), 0))
        k += rate; i += 1

def ep_brave():
    """Part 3: spring; scared little Bramble crosses the stream at night to find his lost sister Juniper."""
    st, en, nx, who, END = _timing("cozy04-brave")
    bg, TINT = sky((.75, .8, .9), 1.0); sun, fill = golden_lights(2.6, (1, .85, .7))
    SPR, DUSK, NIGHT, HOME = ((.65, .85, 1), 1.1, 3.4, (1, .95, .85)), ((1, .62, .5), .8, 1.6, (1, .55, .35)), \
        ((.07, .1, .22), .28, .25, (.55, .65, 1)), ((.12, .14, .3), .35, .3, (.7, .7, 1))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["spring"], NIGHT); span(st["spring"], st["dusk"], SPR); span(st["dusk"], st["ears"], DUSK); span(st["ears"], st["home"], NIGHT); span(st["home"], END + 1, HOME)
    r = random.Random(7)
    def pine(x, y, s, col=(.08, .3, .16)):
        e = empty((x, y, 0)); cyl((0, 0, 1.0 * s), .25 * s, 2.0 * s, (.3, .18, .1), parent=e, verts=10)
        for k in range(4): cone((0, 0, (1.6 + k * 1.1) * s), (1.9 - k * .38) * s, .05, 1.6 * s, col, parent=e, verts=14)
        return e
    def leafy(x, y, s):
        e = empty((x, y, 0)); cyl((0, 0, 1.2 * s), .22 * s, 2.4 * s, (.35, .22, .12), parent=e, verts=10)
        for k in range(5): sphere((r.uniform(-.8, .8) * s, r.uniform(-.6, .6) * s, (2.6 + r.uniform(0, 1.2)) * s), (1.3 * s,) * 3, (.25 + r.uniform(0, .1), .55, .2), e, seg=14, rough=.8)
        return e
    # ---- spring meadow with the den (y>0) and the stream (y=-7) at x=0
    ground(140, (.3, .55, .18), (0, 0, 0)); grass_patch((0, 1), (22, 10), 30000, (.3, .58, .16))
    for i in range(36): pine(r.uniform(-34, 34), r.uniform(10, 40), r.uniform(1.2, 2.2))
    for i in range(10): leafy(r.uniform(-20, 20), r.uniform(6, 14), r.uniform(.8, 1.1))
    pine(0, 6, 3.2); sphere((0, 3.6, 0), (3.2, 2.4, 1.6), (.38, .26, .16), seg=28, rough=.8)
    for k in range(5):
        a = -1.1 + k * .55; cyl((math.sin(a) * 2.4, 3.6 - math.cos(a) * 1.9, .6), .18, 2.2, (.33, .2, .12), rot=(math.radians(70), 0, a), verts=8)
    sphere((0, 1.35, .55), (.85, .3, .75), (.05, .03, .02), seg=20); sphere((0, 1.42, .5), (.6, .2, .5), (1, .6, .25), seg=16, emit=3)
    lantern((1.6, 1.0, 0), light=40, glow=.8); fairy_lights((-2.6, 1.9, 1.9), (2.6, 1.9, 1.9), n=16)
    for i in range(160):
        x, y = r.uniform(-12, 12), r.uniform(-5.5, 5)
        if abs(x) < 3 and y > 0: continue
        sphere((x, y, .07), (.07, .07, .05), r.choice([(1, .5, .7), (1, .9, .3), (.8, .6, 1), (1, 1, 1), (1, .55, .35)]), seg=6, emit=.15)
    for i in range(6): berry_bush((r.choice([-1, 1]) * r.uniform(4, 9), r.uniform(-4, 3), 0), r.uniform(.8, 1.1), seed=i)
    # stream along x at y=-7, with stepping stones
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -7, .03)); wat = bpy.context.object; wat.scale = (90, 2.6, 1)
    wm = mat((.18, .38, .55), .05); wm.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .3; assign(wat, wm)
    for i in range(80): sphere((r.uniform(-40, 40), -7 + r.choice([-1, 1]) * r.uniform(1.25, 1.5), .05), (r.uniform(.15, .35),) * 2 + (.1,), (.45, .45, .48), seg=8, rough=.9)
    STONES = [(-.3, -6.1), (.2, -6.75), (-.2, -7.4), (.3, -8.0)]
    for x, y in STONES: sphere((x, y, .06), (.32, .28, .14), (.5, .5, .55), seg=12, rough=.85)
    for i in range(30): pine(r.uniform(-30, 30), r.uniform(-30, -11), r.uniform(1.3, 2.4), (.06, .2, .12))
    # ---- deep woods set at x=100: dark pines, mossy log
    WX = 100; ground(80, (.18, .3, .14), (WX, 0, 0)); grass_patch((WX, 0), (10, 8), 14000, (.2, .38, .14))
    ml = bpy.data.lights.new("moonWX", "AREA"); ml.energy = 1400; ml.size = 9; ml.color = (.6, .7, 1)
    mlo = bpy.data.objects.new("moonWX", ml); sc.collection.objects.link(mlo); mlo.visible_camera = False; mlo.location = (WX + 2, -5, 6); mlo.rotation_euler = (math.radians(40), 0, math.radians(15))
    wl = bpy.data.lights.new("warmWX", "POINT"); wl.energy = 250; wl.color = (1, .7, .4); wl.shadow_soft_size = 1
    wlo = bpy.data.objects.new("warmWX", wl); sc.collection.objects.link(wlo); wlo.location = (WX - .4, -1.6, 1.4)
    for i in range(60):
        x, y = r.uniform(-25, 25), r.uniform(-20, 25)
        if abs(x) < 3 and abs(y) < 3: continue
        pine(WX + x, y, r.uniform(1.4, 2.6), (.05, .18, .1))
    logo = cyl((WX + .2, 1.2, .45), .45, 3.4, (.36, .24, .14), rot=(0, math.radians(90), math.radians(10)), verts=16); assign(logo, _wood((.36, .24, .14), 3))
    for i in range(14): sphere((WX + r.uniform(-1.4, 1.8), 1.2 + r.uniform(-.2, .2), .85), (r.uniform(.2, .4), .25, .1), (.25, .5, .2), seg=8, rough=.95)
    for i in range(8): sphere((WX + r.uniform(-3, 3), r.uniform(-1, 3), .08), (.06, .06, .08), (.6, .9, 1), seg=6, emit=4)   # glowing mushrooms
    fireflies((0, -5), 8, 40, st["ears"], st["home"] + 2, seed=2); fireflies((WX, 0), 6, 30, 0, END, seed=3)
    fireflies((0, -3), 9, 45, st["home"], END, seed=4); fireflies((0, -6), 5, 25, 0, st["title"], seed=5)
    rim_lights(day=True)
    bf, wings = butterfly(); flap(wings, 0, END)
    # ---- family
    R = make_fox(Fox, (0, 0, 0), 1.0); FN = make_fox(FoxFern, (0, 0, 0), .92)
    bow = empty((-.2, .05, .45), FN.head)
    for sx in (-1, 1): sphere((sx * .08, 0, 0), (.08, .04, .06), (.95, .35, .55), bow, seg=10)
    sc_ = empty((0, -.05, 1.22), R.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, 0)); scarf = bpy.context.object
    scarf.parent = sc_; scarf.scale = (1, .9, .7); assign(scarf, mat((.2, .45, .35), .7))
    BR, JU = make_fox(Fox, (0, 0, -60), .5), make_fox(FoxFern, (0, 0, -60), .48)
    jb = empty((-.2, .05, .45), JU.head); sphere((0, 0, 0), (.07, .04, .05), (1, .8, .3), jb, seg=8)
    C = {"rusty": R, "fern": FN, "juni": JU, "bramble": BR}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in C.values(): ch.face(0, "neutral"); kr(ch.rig, 0, (0, 0, 0)); kl(ch.rig, 0, (0, 0, 0))
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def away(t, *chs):
        for ch in chs: tele(ch, t, 0, 0, 0, z=-60)
    def curl(ch, t, on=True):
        for tt, o in ((t - 1 / FPS, not on), (t, on)): kr(ch.rig, tt, (0, 55 if o else 0, 0)); kl(ch.rig, tt, (0, 0, .2 if o else 0))
    def shake(ch, t, dur):
        k, j = t, 0
        while k < t + dur: kr(ch.head, k, (0, 0, 4 if j % 2 else -4)); k += .08; j += 1
        kr(ch.head, k, (0, 0, 0))
    def bfly(t, pts):
        for i, p in enumerate(pts): kl(bf, t + i * .9, p)

    # ---- hook: night, tiny Bramble alone at the stream, fireflies
    away(0, R, FN, JU); tele(BR, 0, .1, -5.4, 0); BR.face(0, "scared"); shake(BR, .5, 2.0); BR.face(nx["hook"] - 2.5, "determined")
    ccam(0, (1.6, -9.6, .7), (.1, -5.4, .45), 40, fstop=1.8, loc2=(.8, -8.4, .55), t2=nx["hook"]); sfx(0, "water")
    t1 = text("The Scared One Found Her", (-400, 0, 3.4), .85, (1, .85, .6), emit=.6)
    t2 = text("Part 3", (-400, 0, 1.9), .9, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-400, -12, 2.7), (-400, 0, 2.6), 35, fstop=8, loc2=(-400, -10.8, 2.7), t2=nx["title"])
    # ---- spring meadow
    a = st["spring"]; tele(R, a, 1.6, -.6, -20); tele(FN, a, 2.6, -.2, -30); tele(BR, a, 1.0, -1.2, 10); tele(JU, a, -.6, -1.8, -20)
    for ch in C.values(): ch.face(a, "happy")
    ccam(a, (-6, -14, 3.4), (0, 0, 1.0), 28, fstop=5, loc2=(-3, -10.5, 2.2), t2=nx["spring"]); sfx(a + .3, "birds")
    bfly(a, [(-2, -1, 1.2), (-1, -2, 1.5), (0, -1.5, 1.1), (1, -2.5, 1.4)])
    a = st["juni_race"]; ccam(a, (-1.4, -4.6, .65), None, 50, follow=JU, fz=1.45, fstop=1.8); JU.look(a, -25, 15); JU.face(a, "laugh")
    a = st["play_beat"]; ccam(a, (-4.5, -9.0, 1.1), (-.3, -5.0, .4), 32, fstop=2.6)
    JU.walk(a + .1, -.3, -5.2, 1.8, bounce=.12, steps_per_s=5); sfx(a + .3, "step"); sfx(a + .8, "step")
    a = st["play"]; tele(JU, a, -.3, -5.5, 0); tele(R, a, 1.4, -4.4, -20); tele(BR, a, 1.0, -4.1, -20)
    ccam(a, (2.8, -10.4, 1.2), (0, -6.4, .4), 34, fstop=2.4, loc2=(2.0, -9.6, 1.0), t2=a + 4)
    JU.hop(a + .4, .4, .45, STONES[0][0], STONES[0][1]); JU.hop(a + 1.1, .4, .45, STONES[1][0], STONES[1][1]); JU.hop(a + 1.8, .4, .45, STONES[2][0], STONES[2][1])
    JU.hop(a + 2.5, .4, .45, STONES[3][0], STONES[3][1]); JU.hop(a + 3.2, .3, .45, .2, -8.9)
    for k in range(5): sfx(a + .45 + k * .7, "splash" if k == 4 else "step")
    JU.face(a + .4, "laugh"); JU.hop(a + 4.2, .3, .4); JU.walk(a + 4.8, .2, -6.5, .1)
    ccam(a + 4.5, (3.0, -3.0, 1.0), None, 45, follow=BR, fz=.75, fstop=1.8); BR.face(a + 4.5, "scared"); BR.walk(a + 5.0, 1.3, -3.9, .8, bounce=.03)
    shake(BR, a + 5.5, 1.5); R.look(a + 6, 20, -25)
    a = st["rusty_brave"]; tele(R, a, 1.7, -3.9, -120); R.look(a, 25, 0); R.face(a, "happy"); BR.look(a, -15, 30)
    ccam(a, (-.6, -5.6, 1.2), None, 45, follow=R, fz=1.4, fstop=1.8)
    a = st["advice_beat"]; ccam(a, (2.2, -6.0, .5), None, 50, follow=BR, fz=.8, fstop=1.6); BR.face(a + .3, "determined"); BR.look(a + .2, -10, 40)
    # ---- the butterfly leads Juniper into the woods
    a = st["butterfly"]; tele(JU, a, .2, -9.0, 0); away(a, R, BR, FN); JU.face(a, "happy")
    bfly(a, [(.1, -9.5, 1.0), (-.6, -10.6, 1.4), (.4, -11.8, 1.2), (-.3, -13.2, 1.5), (.2, -14.6, 1.3), (0, -16, 1.6)])
    JU.walk(a + .5, .1, -14.5, nx["butterfly"] - a - .6, bounce=.12, steps_per_s=5); JU.look(a + .3, -30, 0)
    ccam(a, (1.4, -6.2, .8), (0, -10, .6), 32, fstop=2.4, loc2=(1.0, -7.0, .7), t2=nx["butterfly"])
    a = st["butterfly_beat"]; ccam(a, (0, -9.0, .9), (0, -20, 1.2), 28, fstop=4); sfx(a + .5, "wind")
    # ---- dusk: she's gone
    a = st["dusk"]; away(a, JU); tele(R, a, 2.0, -2.0, 20); tele(FN, a, -1.6, -2.6, -20); tele(BR, a, .6, -1.0, 0)
    for ch in (R, FN): ch.face(a, "sad"); ch.look(a + .3, -10, 20)
    R.walk(a + 1.0, 3.0, -4.5, 3.0, bounce=.04, steps_per_s=3); FN.walk(a + 1.0, -2.8, -4.6, 3.0, bounce=.04, steps_per_s=3); BR.face(a, "sad")
    ccam(a, (-.8, -6.2, 1.7), (.3, -2.0, .8), 30, fstop=3, loc2=(-.5, -5.6, 1.5), t2=nx["dusk"])
    a = st["fern_call"]; ccam(a, (-2.6, -7.6, 1.4), None, 50, follow=FN, fz=1.65, fstop=1.8); FN.look(a, -20, 10); FN.face(a, "scared")
    a = st["search_beat"]; ccam(a, (.6, -3.6, .55), None, 50, follow=BR, fz=.8, fstop=1.6); BR.face(a + .3, "sad"); BR.look(a + .3, 10, 0)
    # ---- Bramble listens
    a = st["ears"]; tele(BR, a, .1, -5.2, 0); away(a, R, FN); BR.face(a, "neutral")
    ccam(a, (-1.4, -2.0, .7), (.1, -5.2, .55), 45, fstop=2.0, loc2=(-.8, -2.8, .6), t2=nx["ears"])
    for k in range(3): kr(BR.head, a + 1.5 + k * 1.4, (-10, (-12 if k % 2 else 12), 0))
    a = st["bramble_hear"]; ccam(a, (.6, -7.8, .6), None, 55, follow=BR, fz=.8, fstop=1.6); BR.face(a, "determined"); kr(BR.head, a, (5, 0, 0))
    # ---- the jump
    a = st["stream"]; tele(BR, a, .1, -5.4, 0); BR.face(a, "scared"); shake(BR, a + .3, 2.2)
    ccam(a, (2.2, -9.4, .5), (0, -6.6, .3), 36, fstop=2.0, loc2=(1.6, -8.8, .45), t2=a + 4.5); sfx(a, "water")
    T = nx["stream"] - 3.4; BR.face(T - .5, "determined")
    for k, (x, y) in enumerate(STONES): BR.hop(T + k * .75, .35, .45, x, y); sfx(T + k * .75 + .5, "step")
    BR.hop(T + 3.0, .3, .45, .1, -8.9)
    ccam(T - .3, (.3, -12.0, .7), None, 40, follow=BR, fz=.6, fstop=2.0)
    a = st["jump_beat"]; ccam(a, (0, -15, 1.4), (0, -8.9, .4), 30, fstop=3); BR.walk(a + .3, .0, -12.5, 2.0, bounce=.08, steps_per_s=4); BR.face(a, "determined")
    # ---- found her under the mossy log
    a = st["found"]; tele(JU, a, WX + .2, .4, 0); curl(JU, a); JU.face(a, "sad"); shake(JU, a + 1, 2.5)
    tele(BR, a, WX - 3.0, -2.4, -50); BR.walk(a + .8, WX - .5, -.4, 3.0, bounce=.06, steps_per_s=4)
    ccam(a, (WX + 2.8, -3.8, 1.2), (WX - .6, .0, .4), 30, fstop=2.4, loc2=(WX + 2.2, -3.0, 1.0), t2=nx["found"])
    a = st["juni_sad"]; curl(JU, a, False); JU.at(a, rz=20); ccam(a, (WX + 1.0, -1.8, .6), None, 50, follow=JU, fz=.75, fstop=1.6); JU.look(a, 10, -20)
    a = st["bramble_brave"]; BR.at(a, rz=50); ccam(a, (WX + .4, -2.1, .55), None, 55, follow=BR, fz=.8, fstop=1.6); BR.face(a, "happy"); BR.look(a, 10, 20)
    a = st["hug_beat"]; JU.face(a, "happy"); JU.walk(a + .2, WX - .2, -.3, .5, bounce=.04)
    for ch in (BR, JU): kr(ch.arms[0], a + .6, (-70, 0, 0)); kr(ch.arms[1], a + .6, (-70, 0, 0))
    ccam(a, (WX - 1.8, -2.6, .9), (WX - .35, -.35, .35), 40, fstop=1.8, loc2=(WX - 1.4, -2.0, .75), t2=nx["hug_beat"])
    # ---- home by the fireflies
    a = st["home"]
    for ch in (BR, JU): kr(ch.arms[0], a, (0, 0, -10)); kr(ch.arms[1], a, (0, 0, 10))
    tele(BR, a, -.4, -10.2, 0); tele(JU, a, .2, -10.4, 0); BR.walk(a + .3, -.3, -8.9, 2.0, bounce=.06); JU.walk(a + .3, .3, -9.0, 2.0, bounce=.06)
    tele(R, a, 1.0, -2.2, 0); tele(FN, a, -1.2, -2.0, 0); R.face(a, "sad"); FN.face(a, "sad")
    ccam(a, (-2.6, -1.0, 1.5), (0, -8.0, .6), 34, fstop=2.6)
    T = a + 4.0; R.face(T, "shock"); R.walk(T + .3, .6, -5.4, 1.2, bounce=.1, steps_per_s=6); FN.walk(T + .5, -.4, -5.2, 1.4, bounce=.08, steps_per_s=5)
    for ch in (BR, JU): ch.face(T, "happy")
    for ch, (x, y) in ((BR, (-.3, -6.1)), (JU, (.4, -6.3))): ch.walk(T, x, y, 1.6, bounce=.08)
    ccam(T, (3.6, -7.6, 1.2), (0, -5.6, .6), 32, fstop=2.4, loc2=(3.0, -7.0, 1.1), t2=nx["home"])
    for k in range(8): sfx(T + .3 + k * .2, "step")
    a = st["rusty_proud"]; R.at(a, rz=-10); R.look(a, 30, 0); R.face(a, "happy"); ccam(a, (-1.0, -8.6, 1.2), None, 45, follow=R, fz=1.3, fstop=1.8)
    a = st["family_beat"]; kr(R.arms[0], a + .3, (-60, 0, 0)); kr(R.arms[1], a + .3, (-60, 0, 0)); FN.face(a, "happy"); kr(R.head, a + .3, (20, 0, 0))
    BR.hop(a + 1.0, .25, .4); ccam(a, (2.6, -9.4, 1.1), (.1, -5.8, .6), 36, fstop=2.2, loc2=(2.0, -8.6, 1.0), t2=nx["family_beat"])
    a = st["ending"]; ccam(a, (4, -15, 2.4), (0, -4, 1.2), 30, fstop=4, loc2=(1, -18, 3.6), t2=END)
    show(text("Rusty, Fern, Juniper & Bramble", (0, 5, 7.5), .8, (1, .85, .6), emit=1.0), st["end"] + .8, pop=.5)
    for k, m in (("hook", "tense"), ("title", "cozy"), ("spring", "happy"), ("rusty_brave", "tender"), ("butterfly", "cozy"), ("dusk", "sad"),
                 ("ears", "tense"), ("found", "tender"), ("home", "hope"), ("rusty_proud", "tender")):
        mood(0 if k == "hook" else st[k], m)
    breathe(list(C.values()), 0, END); alive(list(C.values()), 0, END); CUES["rich"] = True
    CUES["amb"] = [[0, st["title"], "wind"], [st["dusk"], st["found"], "wind"], [st["found"], st["home"], "wind"], [st["home"], END, "wind"]]
    CUES["rain"] = []
    finish(END, "brave")


# ================================================================== Part 4: Mom said she wasn't hungry
def ep_berries():
    """Part 4: a dry summer; Fern gives the cubs her berries; the cubs find out and bring her a basket from the far hill."""
    global _LOGSNOW
    _LOGSNOW = False
    st, en, nx, who, END = _timing("cozy05-berries")
    bg, TINT = sky((.75, .8, .9), 1.0); sun, fill = golden_lights(2.8, (1, .85, .65))
    DAY, EVE, NIGHT, DAWN, SUNSET = ((.95, .85, .65), 1.15, 3.6, (1, .9, .7)), ((1, .6, .45), .8, 1.6, (1, .55, .35)), \
        ((.07, .1, .22), .28, .25, (.55, .65, 1)), ((1, .75, .65), .9, 2.4, (1, .75, .55)), ((1, .55, .4), .85, 2.0, (1, .5, .3))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["summer"], NIGHT); span(st["summer"], st["fern_eat"], DAY); span(st["fern_eat"], st["journey"], NIGHT)
    span(st["journey"], st["carry"], DAY); span(st["carry"], st["feast"], SUNSET); span(st["feast"], END + 1, NIGHT)
    r = random.Random(9)
    def pine(x, y, s, col=(.1, .32, .15)):
        e = empty((x, y, 0)); cyl((0, 0, 1.0 * s), .25 * s, 2.0 * s, (.3, .18, .1), parent=e, verts=10)
        for k in range(4): cone((0, 0, (1.6 + k * 1.1) * s), (1.9 - k * .38) * s, .05, 1.6 * s, col, parent=e, verts=14)
        return e
    def leafy(x, y, s, col=(.35, .55, .2)):
        e = empty((x, y, 0)); cyl((0, 0, 1.2 * s), .22 * s, 2.4 * s, (.35, .22, .12), parent=e, verts=10)
        for k in range(5): sphere((r.uniform(-.8, .8) * s, r.uniform(-.6, .6) * s, (2.6 + r.uniform(0, 1.2)) * s), (1.3 * s,) * 3, (col[0] + r.uniform(0, .1), col[1], col[2]), e, seg=14, rough=.8)
        return e
    # ---- dry summer meadow and den at x=0
    ground(140, (.5, .55, .25), (0, 0, 0)); grass_patch((0, -1), (22, 12), 30000, (.48, .55, .22), length=.22)
    for i in range(34): pine(r.uniform(-34, 34), r.uniform(10, 40), r.uniform(1.2, 2.2))
    for i in range(10): leafy(r.uniform(-20, 20), r.uniform(6, 14), r.uniform(.8, 1.1), (.5, .55, .2))
    pine(0, 6, 3.2); sphere((0, 3.6, 0), (3.2, 2.4, 1.6), (.42, .3, .18), seg=28, rough=.8)
    for k in range(5):
        a = -1.1 + k * .55; cyl((math.sin(a) * 2.4, 3.6 - math.cos(a) * 1.9, .6), .18, 2.2, (.33, .2, .12), rot=(math.radians(70), 0, a), verts=8)
    sphere((0, 1.35, .55), (.85, .3, .75), (.05, .03, .02), seg=20); sphere((0, 1.42, .5), (.6, .2, .5), (1, .6, .25), seg=16, emit=3)
    for i in range(70):
        x, y = r.uniform(-12, 12), r.uniform(-6, 5)
        if abs(x) < 3 and y > 0: continue
        sphere((x, y, .07), (.06, .06, .05), r.choice([(1, .85, .3), (1, .6, .3), (1, 1, 1)]), seg=6)
    for i in range(5): berry_bush((r.choice([-1, 1]) * r.uniform(3.5, 8), r.uniform(-3, 3), 0), r.uniform(.8, 1.0), berries=1, seed=i)
    # stars for the feast at the end
    for i in range(160):
        a = r.uniform(-1.2, 1.2); el = r.uniform(.15, .9)
        sphere((math.sin(a) * 90 * math.cos(el), 90 * math.cos(a) * math.cos(el), 90 * math.sin(el)), (.18,) * 3, (1, .95, .85), seg=6, emit=r.uniform(6, 14))
    # ---- den interior at x=-200 (lived-in home from Part 2, no snow)
    IX = -200
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=(IX, 0, 0)); dome = bpy.context.object
    dome.scale = (11, 10, 5.0); assign(dome, mat((.36, .22, .13), .9))
    for pp in dome.data.polygons: pp.use_smooth = True
    bpy.ops.mesh.primitive_plane_add(size=24, location=(IX, 0, .01)); assign(bpy.context.object, mat((.32, .22, .14), .95))
    sphere((IX - 1.4, 1.2, .18), (1.7, 1.2, .28), (.3, .5, .2), seg=24, rough=.95)
    for i in range(40):
        a = i * .157; sphere((IX - 1.4 + math.cos(a) * 1.5, 1.2 + math.sin(a) * 1.0, .32), (.18, .18, .1), (.25 + (i % 3) * .04, .45, .18), seg=8, rough=.95)
    fire = empty((IX + 2.2, .4, 0))
    for k in range(6): cyl((math.cos(k) * .25, math.sin(k) * .25, .1), .07, .7, (.3, .18, .1), rot=(math.radians(80), 0, k), parent=fire, verts=8)
    flame = sphere((0, 0, .45), (.25, .25, .4), (1, .55, .15), fire, seg=12, emit=4)
    fl = bpy.data.lights.new("fire", "POINT"); fl.energy = 380; fl.color = (1, .55, .25); fl.shadow_soft_size = .3
    flo = bpy.data.objects.new("fire", fl); sc.collection.objects.link(flo); flo.location = (IX + 2.2, .4, 1.0)
    k = 0.0; i = 0
    while k < END + 1:
        fl.energy = 340 + 90 * ((i * 37) % 5) / 4; fl.keyframe_insert("energy", frame=F(k)); ks(flame, k, (.25, .25, .4 + .08 * ((i * 13) % 3) / 2)); k += .25; i += 1
    rl = bpy.data.lights.new("room", "AREA"); rl.energy = 450; rl.size = 6; rl.color = (1, .75, .5)
    rlo = bpy.data.objects.new("room", rl); sc.collection.objects.link(rlo); rlo.location = (IX - 1, -5, 3.5); rlo.rotation_euler = (math.radians(60), 0, 0); rlo.visible_camera = False
    bowl = empty((IX + .6, -.4, 0)); cyl((0, 0, .08), .26, .16, (.6, .4, .22), parent=bowl, verts=16)
    bowl_berries = [sphere((math.cos(q) * .1, math.sin(q) * .1, .2), (.06,) * 3, (.85, .08, .18), bowl, seg=8, rough=.25) for q in (0, 2.1, 4.2)]
    winter_dress(IX, END, snow=False)
    # ---- the far hill at x=100: strawberries everywhere
    HX = 100; ground(90, (.35, .6, .22), (HX, 0, 0)); grass_patch((HX, 0), (16, 10), 22000, (.32, .6, .18))
    sphere((HX, 14, -4), (22, 12, 9), (.35, .6, .22), seg=32, rough=.9)
    for i in range(26): leafy(HX + r.uniform(-25, 25), r.uniform(12, 30), r.uniform(.9, 1.3), (.3, .6, .2))
    for i in range(60):
        x, y = r.uniform(-8, 8), r.uniform(-4, 6)
        e = empty((HX + x, y, 0))
        for q in range(3): sphere((r.uniform(-.2, .2), r.uniform(-.2, .2), .1), (.22, .22, .1), (.2, .5, .15), e, seg=8, rough=.85)
        for q in range(4): sphere((r.uniform(-.25, .25), r.uniform(-.25, .1), .14), (.06, .06, .08), (.95, .12, .15), e, seg=8, rough=.25)
        for q in range(2): sphere((r.uniform(-.25, .25), r.uniform(-.25, .25), .2), (.04, .04, .02), (1, 1, 1), e, seg=6)
    rim_lights(day=True)
    fireflies((0, -1), 7, 30, st["feast"], END, seed=6)
    # ---- family
    R = make_fox(Fox, (0, 0, -60), 1.0); FN = make_fox(FoxFern, (0, 0, 0), .92)
    bow = empty((-.2, .05, .45), FN.head)
    for sx in (-1, 1): sphere((sx * .08, 0, 0), (.08, .04, .06), (.95, .35, .55), bow, seg=10)
    sc_ = empty((0, -.05, 1.22), R.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, 0)); scarf = bpy.context.object
    scarf.parent = sc_; scarf.scale = (1, .9, .7); assign(scarf, mat((.2, .45, .35), .7))
    BR, JU = make_fox(Fox, (0, 0, -60), .5), make_fox(FoxFern, (0, 0, -60), .48)
    jb = empty((-.2, .05, .45), JU.head); sphere((0, 0, 0), (.07, .04, .05), (1, .8, .3), jb, seg=8)
    C = {"rusty": R, "fern": FN, "juni": JU, "bramble": BR}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in C.values(): ch.face(0, "neutral"); kr(ch.rig, 0, (0, 0, 0)); kl(ch.rig, 0, (0, 0, 0))
    tears = []
    for sx in (-1, 1):
        tr = sphere((sx * .17, -.33, .02), (.035, .03, .055), (.7, .85, 1), FN.head, seg=8, emit=.8); sk(tr, 0, 0); tears.append(tr)
    bk = basket((0, -.42, .35), BR.rig, full=False); bkfill = [sphere((math.cos(q * .9) * .11 * (q < 6), math.sin(q * .9) * .11 * (q < 6), .3 + .05 * (q >= 6)), (.075,) * 3, (.9, .1, .16), bk, seg=8, rough=.25) for q in range(10)]
    for b_ in bkfill: sk(b_, 0, 0)
    sk(bk, 0, 0)
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def away(t, *chs):
        for ch in chs: tele(ch, t, 0, 0, 0, z=-60)
    def lie(ch, t, on=True):
        for tt, o in ((t - 1 / FPS, not on), (t, on)): kr(ch.rig, tt, (0, 75 if o else 0, 0)); kl(ch.rig, tt, (0, 0, .35 if o else 0))
    def eat(ch, t0, t1):
        k = t0
        while k < t1: kr(ch.head, k, (18, 0, 0)); kr(ch.head, k + .25, (0, 0, 0)); k += .6
    def pick(ch, t0, t1):
        for i in range(int((t1 - t0) / .35)): kr(ch.arms[i % 2], t0 + i * .35, (-95 if i % 2 else -20, 0, ch.arms[i % 2]["side"] * 10))
    def hold(ch, t):
        for A in ch.arms: kr(A, t, (-75, 0, A["side"] * 8))

    # ---- hook: night in the den, Fern gives her berries
    a = 0; tele(FN, a, IX + 1.4, -.6, -60); tele(BR, a, IX + .3, -1.2, 40); tele(JU, a, IX + .8, -1.5, 10); away(a, R)
    FN.face(a, "happy"); kr(FN.head, a + 1.0, (12, 0, 0)); kl(bowl, a, (IX + 1.0, -.7, 0)); kl(bowl, a + 2.5, (IX + .55, -1.1, 0))
    for ch in (BR, JU): ch.face(a + 2.6, "happy"); eat(ch, a + 3.0, nx["hook"])
    FN.face(nx["hook"] - 2.5, "sad")
    ccam(a, (IX + 3.4, -4.6, 1.4), (IX + 1.0, -1.0, .7), 34, fstop=2.0, loc2=(IX + 2.9, -4.0, 1.3), t2=nx["hook"])
    t1 = text("\"I'm Not Hungry.\"", (-400, 0, 3.4), .95, (1, .85, .6), emit=.6)
    t2 = text("Part 4", (-400, 0, 1.9), .9, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-400, -12, 2.7), (-400, 0, 2.6), 35, fstop=8, loc2=(-400, -10.8, 2.7), t2=nx["title"])
    # ---- dry summer
    a = st["summer"]; tele(FN, a, 3.4, -1.0, -40); tele(BR, a, 2.4, -1.6, -20); tele(JU, a, 3.0, -2.0, -10); tele(R, a, 4.2, -.4, -60)
    for ch in C.values(): ch.face(a, "neutral")
    ccam(a, (-6, -13, 3.0), (1, 0, 1.0), 28, fstop=5, loc2=(-3.5, -10.5, 2.2), t2=nx["summer"]); sfx(a + .5, "birds")
    FN.walk(a + 2.0, 4.6, -2.4, 2.5, bounce=.03); kr(FN.arms[0], a + 4.8, (-90, 0, -10))
    # ---- evening meal in the den
    a = st["fern_eat"]; tele(FN, a, IX + 1.4, -.6, -60); tele(BR, a, IX + .3, -1.2, 40); tele(JU, a, IX + .8, -1.5, 10); tele(R, a, IX - 1.6, .4, -30)
    kl(bowl, a, (IX + 1.0, -.7, 0)); kl(bowl, a + 1.5, (IX + .55, -1.1, 0)); FN.face(a, "happy"); FN.look(a, 10, -30)
    ccam(a, (IX + 2.4, -3.0, 1.6), None, 50, follow=FN, fz=1.6, fstop=1.8)
    a = st["eat_beat"]; ccam(a, (IX + .4, -3.2, .6), (IX + .55, -1.2, .4), 40, fstop=1.8)
    for ch in (BR, JU): ch.face(a, "happy"); eat(ch, a, nx["eat_beat"])
    for b_ in bowl_berries: sk(b_, nx["eat_beat"] - .1, 1); sk(b_, nx["eat_beat"], 0)
    # ---- night: Bramble hears Mom's tummy
    a = st["notice"]; tele(FN, a, IX - 1.6, 1.4, 0); lie(FN, a); _lid(FN, a, 0); tele(R, a, IX - .8, .8, 0); lie(R, a); _lid(R, a, 0)
    tele(BR, a, IX - 2.2, .4, 20); lie(BR, a); tele(JU, a, IX - 1.4, .2, -20); lie(JU, a); _lid(JU, a, 0)
    ccam(a, (IX - 4.4, -3.4, 1.8), (IX - 1.4, .8, .5), 30, fstop=2.6, loc2=(IX - 3.6, -2.8, 1.5), t2=a + 5)
    T = st["notice"] + 5.2; sfx(T, "gulp"); sfx(T + .5, "gulp"); _lid(BR, T - .3, 1); BR.face(T, "shock")
    ccam(T, (IX - 3.0, -1.4, .7), None, 50, follow=BR, fz=.5, fstop=1.6); kr(BR.head, T + .4, (0, 0, 25))
    a = st["bramble_whisper"]; lie(BR, a, False); lie(JU, a, False); _lid(JU, a, 1); BR.face(a, "sad"); BR.look(a, 0, -30); JU.look(a, 0, 30)
    ccam(a, (IX - 2.4, -2.7, 1.0), None, 45, follow=BR, fz=.7, fstop=1.6)
    a = st["juni_idea"]; JU.face(a, "determined"); ccam(a, (IX - .9, -2.7, 1.0), None, 45, follow=JU, fz=.7, fstop=1.6)
    a = st["plan_beat"]; ccam(a, (IX - 1.8, -2.8, .9), (IX - 1.8, .3, .4), 34, fstop=2.0); BR.face(a, "determined")
    # ---- journey to the far hill
    a = st["journey"]; away(a, R, FN); tele(BR, a, -.4, -.6, 0); tele(JU, a, .3, -.8, 0)
    ccam(a, (5, -11, 2.4), (0, -4, .6), 30, fstop=4, loc2=(4, -10, 2.0), t2=a + 5)
    BR.walk(a + .5, -1.0, -9.0, 5.0, bounce=.08); JU.walk(a + .5, .0, -9.2, 5.0, bounce=.08)
    T = a + 6.0; tele(BR, T, HX - 6, -6, -60); tele(JU, T, HX - 6.6, -5.4, -60)
    BR.walk(T + .2, HX - 2.5, -3.5, nx["journey"] - T - .4, bounce=.05, steps_per_s=3); JU.walk(T + .2, HX - 3.2, -3.0, nx["journey"] - T - .4, bounce=.05, steps_per_s=3)
    BR.face(T, "sad"); JU.face(T, "sad"); ccam(T, (HX - 10, -10, 1.0), (HX - 4, -4, .5), 32, fstop=2.6, loc2=(HX - 8.5, -9, .9), t2=nx["journey"])
    a = st["hill_beat"]; ccam(a, (HX - 1.0, -7.5, .5), None, 45, follow=JU, fz=.6, fstop=2.0); JU.face(a + 1.2, "shock"); BR.face(a + 1.4, "shock")
    a = st["berries"]; ccam(a, (HX - 4.0, -6.0, .5), (HX + 1, 2, 1.4), 26, fstop=6, loc2=(HX - 4.0, -6.0, 1.8), t2=nx["berries"]); sfx(a + .4, "chime")
    a = st["juni_wow"]; JU.face(a, "laugh"); JU.hop(a + .2, .35, .4); ccam(a, (HX - 2.0, -5.6, .55), None, 50, follow=JU, fz=.75, fstop=1.6)
    a = st["pick_beat"]; tele(BR, a, HX - .6, -1.0, 0); tele(JU, a, HX + .4, -1.2, 0)
    for ch in (BR, JU): ch.face(a, "happy")
    pick(BR, a, nx["pick_beat"]); pick(JU, a + .15, nx["pick_beat"]); sk(bk, a - .05, 0); sk(bk, a, 1); kl(bk, a, (.35, -.4, .02))
    for q, b_ in enumerate(bkfill): sk(b_, a + .2 * q - .05, 0); sk(b_, a + .2 * q, 1)
    ccam(a, (HX - .2, -3.6, .7), (HX - .1, -1.0, .35), 40, fstop=1.8, loc2=(HX - .2, -3.2, .6), t2=nx["pick_beat"])
    # ---- carrying it home at sunset
    a = st["carry"]; kl(bk, a, (.3, -.42, .45)); tele(BR, a, 1.6, -10, 180); tele(JU, a, 2.2, -10.2, 180); hold(BR, a); hold(JU, a)
    BR.walk(a + .2, .3, -2.4, nx["carry"] - a - .4, bounce=.05, steps_per_s=3); JU.walk(a + .2, .9, -2.6, nx["carry"] - a - .4, bounce=.05, steps_per_s=3)
    hold(BR, nx["carry"] - .1); hold(JU, nx["carry"] - .1); BR.face(a, "determined"); JU.face(a, "happy")
    ccam(a, (-3.5, -12, 1.2), None, 32, follow=BR, fz=.5, fstop=2.4)
    # ---- Mom searching
    a = st["worry"]; tele(FN, a, -1.6, 1.2, 0); FN.face(a, "scared"); away(a, BR, JU); tele(R, a, 2.4, 1.0, 30); R.face(a, "sad")
    FN.walk(a + .5, -2.6, -.6, 1.6, bounce=.03); FN.look(a + 2.3, 0, -40); FN.look(a + 3.0, 0, 40)
    ccam(a, (-6, -6, 1.6), (-1.8, .4, .9), 34, fstop=2.6)
    a = st["fern_worry"]; tele(FN, a, -2.0, -.8, 10); ccam(a, (-1.2, -4.0, 1.5), None, 50, follow=FN, fz=1.6, fstop=1.8); FN.face(a, "scared")
    tele(BR, a, -1.6, -2.6, 180); tele(JU, a, -2.4, -2.5, 180)
    a = st["reveal_beat"]; ccam(a, (-1.4, 1.6, 1.2), (-2.0, -2.0, .5), 40, fstop=2.0); BR.face(a, "happy"); JU.face(a, "happy"); hold(BR, a)
    a = st["bramble_gift"]; kl(bk, a, (0, -.45, .6)); ccam(a, (-.4, -.9, .9), None, 45, follow=BR, fz=.7, fstop=1.8); BR.look(a, 25, 0)
    a = st["tears_beat"]; FN.face(a, "sad"); FN.face(a + 1.6, "happy")
    for tr in tears: sk(tr, a + .3, 0); sk(tr, a + .8, 1); kl(tr, a + .8, (tr.location.x, -.33, .02)); kl(tr, nx["tears_beat"], (tr.location.x, -.33, -.18))
    ccam(a, (-1.6, -3.6, 1.4), None, 42, follow=FN, fz=1.45, fstop=1.6); kr(FN.head, a + .5, (10, 0, 0))
    # ---- feast under the stars
    a = st["feast"]
    for tr in tears: sk(tr, a, 0)
    tele(FN, a, -.6, -1.6, 20); tele(R, a, .9, -1.4, -30); tele(BR, a, -.2, -2.6, 170); tele(JU, a, .5, -2.7, 190); kl(bk, a, (.1, -.6, .02))
    lantern((-1.6, -2.0, 0), light=50, glow=.9)
    for ch in C.values(): ch.face(a, "happy")
    eat(FN, a + 1.0, a + 5); ccam(a, (3.6, -6.6, 1.9), (0, -1.9, .6), 30, fstop=2.6, loc2=(3.0, -6.0, 1.7), t2=nx["feast"])
    a = st["ending"]; ccam(a, (3, -12, 2.0), (0, 0, 4), 28, fstop=5, loc2=(1, -15, 3.0), t2=END)
    show(text("Rusty, Fern, Juniper & Bramble", (0, 5, 7.5), .8, (1, .85, .6), emit=1.0), st["end"] + .8, pop=.5)
    for k, m in (("hook", "tender"), ("title", "cozy"), ("summer", "cozy"), ("notice", "sad"), ("journey", "hope"), ("berries", "happy"),
                 ("carry", "hope"), ("worry", "sad"), ("bramble_gift", "tender"), ("feast", "cozy")):
        mood(0 if k == "hook" else st[k], m)
    breathe(list(C.values()), 0, END); alive(list(C.values()), 0, END); CUES["rich"] = True
    CUES["amb"] = [[0, st["title"], "fire"], [st["fern_eat"], st["journey"], "fire"], [st["worry"], st["feast"], "wind"]]
    for k in range(8): sfx(st["journey"] + .6 + k * .6, "step")
    for k in range(6): sfx(st["carry"] + .4 + k * .7, "step")
    CUES["rain"] = []
    finish(END, "berries")


class Hedge(Tiko):
    """A small woodland hedgehog (not Tiko): lighter fur, own scarf colour."""
    BODY = (.52, .34, .2); SPIKE = (.36, .22, .12); FACE = (1, .9, .74); SCARF = (.95, .45, .6)
class HedgeMama(Hedge):
    BODY = (.45, .3, .18); SPIKE = (.3, .19, .1); SCARF = (.3, .55, .35)

def leaffall(t0, t1, center, size=24, rate=40, name="leaves"):
    em = snowfall(t0, t1, center, size=size, rate=rate, flake=.09, name=name)
    fl = bpy.data.objects[name + "_flake"]; fl.scale = (1.0, .6, .2)
    assign(fl, mat((.95, .45, .1), .7)); s = em.particle_systems[0].settings
    s.use_rotations = True; s.rotation_mode = "NONE"; s.phase_factor_random = 2.0; s.use_dynamic_rotation = True
    s.angular_velocity_mode = "RAND"; s.angular_velocity_factor = 2.0; s.brownian_factor = .4; s.object_align_factor[2] = -.9
    return em

def ep_hazel():
    """Part 5: autumn; the cubs find a lost baby hedgehog, make room in the full den, and help her find her mama."""
    global _LOGSNOW
    _LOGSNOW = False
    st, en, nx, who, END = _timing("cozy06-hazel")
    bg, TINT = sky((.8, .78, .85), 1.0); sun, fill = golden_lights(2.6, (1, .8, .6))
    DAY, NIGHT, DAWN, GOLD = ((1, .82, .6), 1.1, 3.2, (1, .82, .6)), ((.07, .1, .22), .28, .25, (.55, .65, 1)), \
        ((1, .72, .62), .9, 2.4, (1, .72, .5)), ((1, .62, .42), .95, 2.6, (1, .6, .35))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["autumn"], GOLD); span(st["autumn"], st["bring_home"], DAY); span(st["bring_home"], st["search"], NIGHT)
    span(st["search"], st["goodbye"], DAWN); span(st["goodbye"], END + 1, GOLD)
    r = random.Random(11)
    AUT = [(.95, .45, .1), (.9, .25, .08), (1, .7, .15), (.75, .35, .1)]
    def pine(x, y, s, col=(.1, .3, .15)):
        e = empty((x, y, 0)); cyl((0, 0, 1.0 * s), .25 * s, 2.0 * s, (.3, .18, .1), parent=e, verts=10)
        for k in range(4): cone((0, 0, (1.6 + k * 1.1) * s), (1.9 - k * .38) * s, .05, 1.6 * s, col, parent=e, verts=14)
        return e
    def autumn_tree(x, y, s):
        e = empty((x, y, 0)); cyl((0, 0, 1.2 * s), .22 * s, 2.4 * s, (.35, .22, .12), parent=e, verts=10)
        for k in range(5):
            c = r.choice(AUT); sphere((r.uniform(-.8, .8) * s, r.uniform(-.6, .6) * s, (2.6 + r.uniform(0, 1.2)) * s), (1.3 * s,) * 3, c, e, seg=14, rough=.8)
        return e
    def leaf_carpet(cx, cy, w, h, n):
        for i in range(n):
            sphere((cx + r.uniform(-w, w), cy + r.uniform(-h, h), .02), (r.uniform(.06, .1), r.uniform(.04, .07), .012), r.choice(AUT), seg=6, rough=.8)
    def leaf_pile(x, y, s=1.0):
        e = empty((x, y, 0))
        for i in range(40):
            a = r.uniform(0, 6.28); d = r.uniform(0, .55) * s
            sphere((math.cos(a) * d, math.sin(a) * d, r.uniform(.05, .45) * s * (1 - d / (.7 * s))), (.1 * s, .07 * s, .02), r.choice(AUT), e, seg=6, rough=.8)
        return e
    # ---- autumn meadow and den at x=0
    ground(140, (.45, .45, .2), (0, 0, 0)); grass_patch((0, -1), (22, 12), 26000, (.5, .5, .2), length=.2)
    for i in range(26): pine(r.uniform(-34, 34), r.uniform(14, 40), r.uniform(1.2, 2.2))
    for i in range(16): autumn_tree(r.uniform(-22, 22), r.uniform(6, 16), r.uniform(.8, 1.15))
    pine(0, 6, 3.2); sphere((0, 3.6, 0), (3.2, 2.4, 1.6), (.42, .3, .18), seg=28, rough=.8)
    for k in range(5):
        a = -1.1 + k * .55; cyl((math.sin(a) * 2.4, 3.6 - math.cos(a) * 1.9, .6), .18, 2.2, (.33, .2, .12), rot=(math.radians(70), 0, a), verts=8)
    sphere((0, 1.35, .55), (.85, .3, .75), (.05, .03, .02), seg=20); sphere((0, 1.42, .5), (.6, .2, .5), (1, .6, .25), seg=16, emit=3)
    leaf_carpet(0, -1, 10, 5, 260)
    for (x, y) in ((-3.5, -1.5), (3.8, -.6), (5.5, -3.0)): leaf_pile(x, y, 1.0)
    for i in range(160):
        a = r.uniform(-1.2, 1.2); el = r.uniform(.15, .9)
        sphere((math.sin(a) * 90 * math.cos(el), 90 * math.cos(a) * math.cos(el), 90 * math.sin(el)), (.18,) * 3, (1, .95, .85), seg=6, emit=r.uniform(6, 14))
    leaffall(0, END, (0, -1, 0), size=22, rate=35, name="leaves0")
    # ---- den interior at x=-200
    IX = -200
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=(IX, 0, 0)); dome = bpy.context.object
    dome.scale = (11, 10, 5.0); assign(dome, mat((.36, .22, .13), .9))
    for pp in dome.data.polygons: pp.use_smooth = True
    bpy.ops.mesh.primitive_plane_add(size=24, location=(IX, 0, .01)); assign(bpy.context.object, mat((.32, .22, .14), .95))
    sphere((IX - 1.4, 1.2, .18), (1.7, 1.2, .28), (.55, .35, .15), seg=24, rough=.95)
    for i in range(40):
        a = i * .157; sphere((IX - 1.4 + math.cos(a) * 1.5, 1.2 + math.sin(a) * 1.0, .32), (.18, .18, .1), r.choice(AUT), seg=8, rough=.95)
    fire = empty((IX + 2.2, .4, 0))
    for k in range(6): cyl((math.cos(k) * .25, math.sin(k) * .25, .1), .07, .7, (.3, .18, .1), rot=(math.radians(80), 0, k), parent=fire, verts=8)
    flame = sphere((0, 0, .45), (.25, .25, .4), (1, .55, .15), fire, seg=12, emit=4)
    fl = bpy.data.lights.new("fire", "POINT"); fl.energy = 380; fl.color = (1, .55, .25); fl.shadow_soft_size = .3
    flo = bpy.data.objects.new("fire", fl); sc.collection.objects.link(flo); flo.location = (IX + 2.2, .4, 1.0)
    k = 0.0; i = 0
    while k < END + 1:
        fl.energy = 340 + 90 * ((i * 37) % 5) / 4; fl.keyframe_insert("energy", frame=F(k)); ks(flame, k, (.25, .25, .4 + .08 * ((i * 13) % 3) / 2)); k += .25; i += 1
    rl = bpy.data.lights.new("room", "AREA"); rl.energy = 450; rl.size = 6; rl.color = (1, .75, .5)
    rlo = bpy.data.objects.new("room", rl); sc.collection.objects.link(rlo); rlo.location = (IX - 1, -5, 3.5); rlo.rotation_euler = (math.radians(60), 0, 0); rlo.visible_camera = False
    winter_dress(IX, END, snow=False)
    # ---- autumn woods at x=100
    WX = 100; ground(90, (.42, .36, .18), (WX, 0, 0)); leaf_carpet(WX, 0, 12, 7, 420)
    for i in range(30): autumn_tree(WX + r.uniform(-24, 24), r.uniform(4, 28), r.uniform(.9, 1.3))
    for i in range(8): autumn_tree(WX + r.choice([-1, 1]) * r.uniform(6, 14), r.uniform(-4, 3), r.uniform(.9, 1.2))
    hz_pile = leaf_pile(WX + .8, -.6, 1.1)
    for (x, y) in ((WX - 3.5, 1.0), (WX + 4.5, 1.8), (WX - 5.5, -2.2)): leaf_pile(x, y, .9)
    leaffall(0, END, (WX, 0, 0), size=22, rate=45, name="leaves1")
    mw = bpy.data.lights.new("warmWX", "AREA"); mw.energy = 900; mw.size = 8; mw.color = (1, .8, .6)
    mwo = bpy.data.objects.new("warmWX", mw); sc.collection.objects.link(mwo); mwo.location = (WX + 2, -6, 5); mwo.rotation_euler = (math.radians(50), 0, 0); mwo.visible_camera = False
    rim_lights(day=True)
    fireflies((IX, 0), 5, 14, st["night"], st["search"], seed=4)
    # ---- family and hedgehogs
    R = make_fox(Fox, (0, 0, -60), 1.0); FN = make_fox(FoxFern, (0, 0, -60), .92)
    bow = empty((-.2, .05, .45), FN.head)
    for sx in (-1, 1): sphere((sx * .08, 0, 0), (.08, .04, .06), (.95, .35, .55), bow, seg=10)
    sc_ = empty((0, -.05, 1.22), R.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, 0)); scarf = bpy.context.object
    scarf.parent = sc_; scarf.scale = (1, .9, .7); assign(scarf, mat((.2, .45, .35), .7))
    BR, JU = make_fox(Fox, (0, 0, -60), .5), make_fox(FoxFern, (0, 0, -60), .48)
    jb = empty((-.2, .05, .45), JU.head); sphere((0, 0, 0), (.07, .04, .05), (1, .8, .3), jb, seg=8)
    HZ = Hedge((0, 0, -60), .32); HM = HedgeMama((0, 0, -60), .55)
    C = {"rusty": R, "fern": FN, "juni": JU, "bramble": BR, "hazel": HZ, "mama": HM}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in C.values(): ch.face(0, "neutral"); kr(ch.rig, 0, (0, 0, 0)); kl(ch.rig, 0, (0, 0, 0))
    gift = sphere((0, -.5, .5), (.12, .08, .015), (.9, .15, .08), HZ.rig, seg=8, rough=.7); sk(gift, 0, 0)
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def away(t, *chs):
        for ch in chs: tele(ch, t, 0, 0, 0, z=-60)
    def lie(ch, t, on=True):
        for tt, o in ((t - 1 / FPS, not on), (t, on)): kr(ch.rig, tt, (0, 75 if o else 0, 0)); kl(ch.rig, tt, (0, 0, .35 if o else 0))
    def shiver(ch, t0, t1):
        k = t0
        while k < t1: kr(ch.rig, k, (0, 3, 0)); kr(ch.rig, k + .06, (0, -3, 0)); k += .12
        kr(ch.rig, t1, (0, 0, 0))
    def hug(a, b, t):
        for A in a.arms: kr(A, t, (-80, 0, A["side"] * -25))
        for A in b.arms: kr(A, t, (-80, 0, A["side"] * -25))

    # ---- cold open: tiny Hazel alone in the leaves, shivering (data: viewers left in the first seconds of Part 1)
    a = 0; tele(HZ, a, WX + .8, -.9, 10); HZ.face(a, "sad"); shiver(HZ, a, st["hook"]); away(a, R, FN, BR, JU, HM)
    for t_, pos in ((0, (WX + 1.0, .1, -.25)), (st["find"] - .05, (WX + 1.0, .1, -.25)), (st["find"], (WX + .8, -.6, 0))): kl(hz_pile, t_, pos)
    ccam(a, (WX + 1.0, -2.6, .4), (WX + .8, -.9, .3), 55, fstop=1.6, loc2=(WX + .9, -2.2, .36), t2=st["hook"])
    # ---- hook: Bramble hears something
    a = st["hook"]; tele(BR, a, .6, -1.6, 20); tele(JU, a, -.4, -1.4, -10); away(a, R, FN, HZ, HM)
    BR.face(a, "neutral"); BR.look(a + 2.0, 0, -50); BR.face(a + 2.4, "shock"); JU.look(a + 2.6, 0, 40)
    ccam(a, (3.2, -6.4, 1.2), (0, -1.2, .6), 32, fstop=2.2, loc2=(2.4, -5.2, 1.0), t2=nx["hook"])
    t1 = text("Nowhere to Go", (-400, 0, 3.4), .95, (1, .8, .5), emit=.6)
    t2 = text("Part 5", (-400, 0, 1.9), .9, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-400, -12, 2.7), (-400, 0, 2.6), 35, fstop=8, loc2=(-400, -10.8, 2.7), t2=nx["title"])
    # ---- autumn day: family getting ready for winter
    a = st["autumn"]; tele(FN, a, 2.6, -.6, -40); tele(R, a, 3.8, -.2, -60); tele(BR, a, 1.0, -2.2, -20); tele(JU, a, 1.8, -2.6, 10)
    for ch in (R, FN, BR, JU): ch.face(a, "happy")
    ccam(a, (-6, -13, 3.0), (1, 0, 1.0), 28, fstop=5, loc2=(-3.5, -10.5, 2.2), t2=nx["autumn"]); sfx(a + .5, "birds")
    R.walk(a + 1.5, 1.6, .6, 3.0, bounce=.03)
    a = st["leaf_play"]; tele(BR, a, -3.2, -2.6, 40); tele(JU, a, -2.6, -3.0, -30)
    BR.face(a, "laugh"); JU.face(a, "laugh"); BR.hop(a + .2, .5, .5); JU.hop(a + .6, .45, .5)
    ccam(a, (-2.2, -6.0, .8), (-3.2, -1.8, .5), 36, fstop=2.2)
    # ---- in the woods: a tiny sound under the leaves
    a = st["find"]; away(a, R, FN); tele(BR, a, WX - 2.2, -2.4, -50); tele(JU, a, WX - 3.0, -2.0, -50)
    BR.walk(a + .4, WX - .4, -1.4, 3.0, bounce=.05); JU.walk(a + .6, WX - 1.2, -1.2, 3.0, bounce=.05)
    BR.look(a + 3.6, 10, 30); BR.face(a + 3.6, "shock"); sfx(a + 3.2, "gulp")
    ccam(a, (WX - 6, -8, 1.4), (WX - 1, -1, .5), 30, fstop=2.6, loc2=(WX - 5, -7, 1.2), t2=nx["find"])
    a = st["hazel_found"]; tele(HZ, a, WX + .8, -.9, 10); HZ.face(a, "scared"); kl(hz_pile, a, (WX + .8, -.6, 0)); kl(hz_pile, a + .6, (WX + 1.0, .1, -.25))
    shiver(HZ, a, nx["juni_worry"]); ccam(a, (WX + .4, -3.4, .45), None, 50, follow=HZ, fz=.3, fstop=1.6)
    a = st["hazel_cry"]; HZ.face(a, "sad"); ccam(a, (WX + .9, -2.6, .35), None, 60, follow=HZ, fz=.32, fstop=1.4)
    a = st["juni_worry"]; JU.face(a, "sad"); tele(JU, a, WX - .2, -1.5, -40); tele(BR, a, WX + .2, -2.0, -10)
    ccam(a, (WX - 1.6, -4.4, .9), None, 42, follow=JU, fz=.6, fstop=1.8)
    # ---- bringing her home; the den is full
    a = st["bring_home"]; tele(BR, a, -1.0, -8, 0); tele(JU, a, -.2, -8.2, 0); tele(HZ, a, -.6, -8.6, 0)
    for ch in (BR, JU, HZ): ch.walk(a + .2, ch.root.location.x if False else (-1.0 if ch is BR else (-.2 if ch is JU else -.6)), -2.2, 5.0, bounce=.05, steps_per_s=3)
    ccam(a, (3.5, -10.5, 1.6), (-.5, -4, .5), 30, fstop=3, loc2=(3.0, -8.5, 1.4), t2=a + 5.4)
    T = a + 5.6; tele(R, T, IX - 1.9, 1.5, 0); lie(R, T); tele(FN, T, IX - 1.1, 1.6, 0); lie(FN, T)
    tele(BR, T, IX + .2, -.9, 160); tele(JU, T, IX - .4, -1.0, 200); tele(HZ, T, IX - .1, -1.5, 180); HZ.face(T, "sad")
    ccam(T, (IX + 1.6, -4.2, 1.5), (IX - 1.0, .8, .4), 30, fstop=2.4)
    a = st["full_beat"]; FN.face(a, "sad"); BR.face(a, "sad"); ccam(a, (IX - .4, -4.2, 1.7), (IX - 1.0, .6, .4), 30, fstop=2.4)
    a = st["bramble_give"]; tele(BR, a, IX + .7, -.5, -20); BR.face(a, "determined"); BR.look(a + .3, 0, 30)
    ccam(a, (IX + 1.5, -2.6, .9), None, 45, follow=BR, fz=.7, fstop=1.6)
    a = st["fern_proud"]; lie(FN, a, False); tele(FN, a, IX + 1.3, .2, 30); FN.face(a, "happy")
    ccam(a, (IX + 2.3, -2.5, 1.5), None, 45, follow=FN, fz=1.3, fstop=1.8)
    # ---- night: everyone squeezed together, Hazel asleep
    a = st["night"]; tele(FN, a, IX - 1.6, 1.3, 0); lie(FN, a); _lid(FN, a + 2, 0); tele(R, a, IX - .8, 1.5, 0); lie(R, a); _lid(R, a + 1.5, 0)
    tele(BR, a, IX - 2.2, .6, 20); lie(BR, a); tele(JU, a, IX - 1.0, .5, -20); lie(JU, a); _lid(JU, a + 2.5, 0)
    tele(HZ, a, IX - 1.6, .4, 0); lie(HZ, a); HZ.face(a, "happy"); _lid(HZ, a + 3.0, 0); _lid(BR, a + 4.5, 0)
    ccam(a, (IX - 4.4, -3.4, 1.8), (IX - 1.4, .8, .5), 30, fstop=2.6, loc2=(IX - 3.6, -2.8, 1.5), t2=nx["night"])
    a = st["sleep_beat"]; ccam(a, (IX - 1.5, -1.5, .6), (IX - 1.6, .5, .3), 45, fstop=1.6, loc2=(IX - 1.5, -1.2, .55), t2=nx["sleep_beat"])
    # ---- dawn search through the woods
    a = st["search"]
    for ch in (R, FN, BR, JU, HZ): lie(ch, a, False); _lid(ch, a, 1)
    tele(R, a, WX - 6, -3.0, -60); tele(FN, a, WX - 6.8, -2.4, -60); tele(BR, a, WX - 7.4, -3.4, -60); tele(JU, a, WX - 7.9, -2.9, -60); tele(HZ, a, WX - 7.6, -3.9, -60)
    for ch, (x, y) in ((R, (WX - 1.0, -1.2)), (FN, (WX - 1.8, -.6)), (BR, (WX - 2.4, -1.8)), (JU, (WX - 3.0, -1.2)), (HZ, (WX - 2.8, -2.3))):
        ch.walk(a + .4, x, y, nx["search"] - a - .8, bounce=.04, steps_per_s=3)
    ccam(a, (WX - 11, -9, 2.0), None, 30, follow=FN, fz=.8, fstop=3)
    a = st["call_beat"]; FN.look(a, 0, -40); R.look(a + .5, 0, 40); ccam(a, (WX - 1.2, -5.2, 1.2), (WX - 2.0, -1.2, .8), 34, fstop=2.2)
    a = st["mama_call"]; tele(HM, a, WX + 4.5, 1.6, 140); HM.face(a, "scared"); HM.walk(a + .3, WX + 3.2, .6, 2.0, bounce=.04)
    ccam(a, (WX + 2.4, -2.2, .8), None, 48, follow=HM, fz=.6, fstop=1.6)
    a = st["run_beat"]; HZ.face(a, "shock"); HZ.face(a + .6, "laugh"); HZ.walk(a + .5, WX + 1.2, -.4, 1.6, bounce=.1, steps_per_s=6)
    HM.walk(a + .5, WX + 1.9, -.1, 1.5, bounce=.05); ccam(a, (WX - 1.4, -5.8, 1.0), (WX + 1.2, -.6, .4), 32, fstop=2.2)
    a = st["hazel_mama"]; tele(HZ, a, WX + 1.35, -.45, 60); tele(HM, a, WX + 1.95, -.2, 300); HZ.face(a, "laugh"); HM.face(a, "happy")
    ccam(a, (WX + .5, -2.9, .55), None, 45, follow=HZ, fz=.4, fstop=1.6)
    a = st["hug_beat"]; HM.face(a, "happy"); hug(HM, HZ, a + .2); FN.face(a, "happy"); BR.face(a, "happy"); JU.face(a, "happy")
    ccam(a, (WX + 1.0, -3.4, .7), (WX + 1.65, -.3, .45), 45, fstop=1.6, loc2=(WX + 1.1, -3.0, .65), t2=nx["hug_beat"])
    a = st["goodbye"]; tele(HZ, a, WX - 1.5, -1.6, -60); tele(BR, a, WX - 2.4, -1.9, 60); tele(R, a, WX - 3.8, .8, 20); tele(FN, a, WX - 3.0, 1.1, 10); tele(JU, a, WX - 3.3, -.4, 40); sk(gift, a + 1.5, 1)
    for A in HZ.arms: kr(A, a + 1.5, (-85, 0, A["side"] * 10))
    BR.face(a + 2.0, "happy"); tele(HM, a, WX - .6, -.5, 30)
    ccam(a, (WX - 2.3, -4.6, .9), (WX - 1.95, -1.75, .4), 40, fstop=2.0, loc2=(WX - 2.2, -4.1, .8), t2=nx["goodbye"])
    # ---- ending: family walks home in golden light
    a = st["ending"]; away(a, HZ, HM); sk(gift, a, 0)
    tele(R, a, .6, -4.5, 180); tele(FN, a, -.3, -4.3, 180); tele(BR, a, .2, -5.4, 180); tele(JU, a, -.6, -5.2, 180)
    for ch, x in ((R, .6), (FN, -.3), (BR, .2), (JU, -.6)): ch.walk(a + .3, x, -.4, 6.0, bounce=.04, steps_per_s=3); ch.face(a, "happy")
    ccam(a, (3, -12, 2.0), (0, 0, 2.5), 28, fstop=5, loc2=(1, -15, 3.0), t2=END)
    show(text("Rusty, Fern, Juniper, Bramble & Hazel", (0, 5, 7.5), .75, (1, .85, .6), emit=1.0), st["end"] + .8, pop=.5)
    for k, m in (("hook", "tender"), ("title", "cozy"), ("autumn", "cozy"), ("find", "sad"), ("bring_home", "hope"), ("bramble_give", "tender"),
                 ("night", "cozy"), ("search", "hope"), ("hazel_mama", "happy"), ("goodbye", "tender")):
        mood(0 if k == "hook" else st[k], m)
    breathe(list(C.values()), 0, END); alive(list(C.values()), 0, END); CUES["rich"] = True
    CUES["amb"] = [[0, st["bring_home"], "wind"], [st["bring_home"] + 5.6, st["search"], "fire"], [st["search"], END, "wind"]]
    for k in range(6): sfx(st["find"] + .5 + k * .5, "step")
    for k in range(8): sfx(st["search"] + .5 + k * .6, "step")
    CUES["rain"] = []
    finish(END, "hazel")


# ================================================================== Part 6: the winter lights
def ep_lights():
    """Part 6: Bramble is too sick for the Winter Lights; Juni brings the lanterns home to him."""
    global _LOGSNOW
    _LOGSNOW = True
    st, en, nx, who, END = _timing("cozy07-lights")
    bg, TINT = sky((.5, .55, .75), 1.0); sun, fill = golden_lights(2.0, (1, .8, .65))
    DUSK, NIGHT, DAY = ((.55, .5, .8), .6, .9, (1, .6, .5)), ((.12, .15, .32), .4, .35, (.6, .7, 1)), ((.8, .85, .95), 1.0, 2.4, (1, .92, .85))
    def weather(t, w):
        TINT.inputs[2].default_value = (*w[0], 1); TINT.inputs[2].keyframe_insert("default_value", frame=F(t))
        bg.inputs["Strength"].default_value = w[1]; bg.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
        sun.energy = w[2]; sun.keyframe_insert("energy", frame=F(t)); sun.color = w[3]; sun.keyframe_insert("color", frame=F(t))
    def span(a, b, w): weather(a, w); weather(b - 1 / FPS, w)
    span(0, st["sick"], NIGHT); span(st["sick"], st["juni_go"], DAY); span(st["juni_go"], st["juni_plan"], DUSK); span(st["juni_plan"], END + 1, NIGHT)
    r = random.Random(21)
    def pine(x, y, s, col=(.08, .3, .16)):
        e = empty((x, y, 0)); cyl((0, 0, 1.0 * s), .25 * s, 2.0 * s, (.3, .18, .1), parent=e, verts=10)
        for k in range(4):
            cone((0, 0, (1.6 + k * 1.1) * s), (1.9 - k * .38) * s, .05, 1.6 * s, col, parent=e, verts=14)
            cone((0, 0, (1.75 + k * 1.1) * s), (1.6 - k * .33) * s, .05, 1.0 * s, (.95, .96, 1), parent=e, verts=14)
        return e
    # ---- snowy den outside at x=0
    ground(140, (.92, .94, 1), (0, 0, 0))
    for i in range(36): pine(r.uniform(-32, 32), r.uniform(9, 40), r.uniform(1.2, 2.2))
    for i in range(10): pine(r.choice([-1, 1]) * r.uniform(7, 16), r.uniform(-14, -4), r.uniform(1.0, 1.6))
    pine(0, 6, 3.2); sphere((0, 3.6, 0), (3.2, 2.4, 1.6), (.9, .92, .98), seg=28, rough=.8)
    for k in range(5):
        a = -1.1 + k * .55; cyl((math.sin(a) * 2.4, 3.6 - math.cos(a) * 1.9, .6), .18, 2.2, (.33, .2, .12), rot=(math.radians(70), 0, a), verts=8)
    sphere((0, 1.35, .55), (.85, .3, .75), (.05, .03, .02), seg=20); sphere((0, 1.42, .5), (.6, .2, .5), (1, .6, .25), seg=16, emit=3)
    for i in range(14): sphere((r.uniform(-8, 8), r.uniform(-9, 0), 0), (r.uniform(.4, .9),) * 2 + (r.uniform(.15, .35),), (.95, .96, 1), seg=12, rough=.8)
    for i in range(160):
        a = r.uniform(-1.2, 1.2); el = r.uniform(.15, .9)
        sphere((math.sin(a) * 90 * math.cos(el), 90 * math.cos(a) * math.cos(el), 90 * math.sin(el)), (.18,) * 3, (1, .95, .85), seg=6, emit=r.uniform(6, 14))
    snowfall(0, END, (0, -3, 0), size=26, rate=420, flake=.035, name="snow0")
    # ---- den interior at x=-200
    IX = -200
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=(IX, 0, 0)); dome = bpy.context.object
    dome.scale = (11, 10, 5.0); assign(dome, mat((.36, .22, .13), .9))
    for pp in dome.data.polygons: pp.use_smooth = True
    bpy.ops.mesh.primitive_plane_add(size=24, location=(IX, 0, .01)); assign(bpy.context.object, mat((.32, .22, .14), .95))
    sphere((IX - 1.4, 1.2, .18), (1.7, 1.2, .28), (.3, .5, .2), seg=24, rough=.95)
    for i in range(40):
        a = i * .157; sphere((IX - 1.4 + math.cos(a) * 1.5, 1.2 + math.sin(a) * 1.0, .32), (.18, .18, .1), (.25 + (i % 3) * .04, .45, .18), seg=8, rough=.95)
    fire = empty((IX + 2.2, .4, 0))
    for k in range(6): cyl((math.cos(k) * .25, math.sin(k) * .25, .1), .07, .7, (.3, .18, .1), rot=(math.radians(80), 0, k), parent=fire, verts=8)
    flame = sphere((0, 0, .45), (.22, .22, .35), (1, .55, .15), fire, seg=12, emit=4)
    fl = bpy.data.lights.new("fire", "POINT"); fl.energy = 300; fl.color = (1, .55, .25); fl.shadow_soft_size = .3
    flo = bpy.data.objects.new("fire", fl); sc.collection.objects.link(flo); flo.location = (IX + 2.2, .4, 1.0)
    rl = bpy.data.lights.new("room", "AREA"); rl.energy = 450; rl.size = 6; rl.color = (1, .75, .5)
    rlo = bpy.data.objects.new("room", rl); sc.collection.objects.link(rlo); rlo.location = (IX - 1, -5, 3.5); rlo.rotation_euler = (math.radians(60), 0, 0); rlo.visible_camera = False
    winter_dress(IX, END, snow=True)
    # the den gets dim while Bramble waits alone, then glows when Juni's lanterns go up
    dims = [o.data for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("lant") and abs(o.matrix_world.translation.x - IX) < 20]
    def room_level(t, v):
        rl.energy = 450 * v; rl.keyframe_insert("energy", frame=F(t))
        for d in dims: d.energy = 70 * v; d.keyframe_insert("energy", frame=F(t))
    room_level(0, .8); room_level(st["den_night"] - .05, .8); room_level(st["den_night"], .35); room_level(st["lights_on"], .35); room_level(st["glow_beat"], 1.0)
    k = 0.0; i = 0
    while k < END + 1:
        v = .35 if st["den_night"] <= k < st["lights_on"] else 1.0
        fl.energy = (260 + 80 * ((i * 37) % 5) / 4) * v; fl.keyframe_insert("energy", frame=F(k)); ks(flame, k, (.22, .22, .35 + .08 * ((i * 13) % 3) / 2)); k += .25; i += 1
    sphere((IX - 2.05, 1.15, .44), (.32, .4, .1), (.75, .35, .3), seg=16, rough=.9)          # small blanket at his feet
    hang = []
    for j in range(10):
        a = j * .63; x, y = IX - 1.4 + math.cos(a) * 1.5, 1.2 + math.sin(a) * 1.1
        L = lantern((x, y, 2.2 + (j % 3) * .25), hang=.6, light=60 if j % 3 == 0 else 0, glow=1.2); hang.append(L)
        t_on = st["lights_on"] + .5 + j * .45; sk(L, 0, 0); sk(L, t_on - .05, 0); sk(L, t_on, 1)
        for lo in [c for c in L.children if c.type == "LIGHT"]:
            lo.data.energy = 0; lo.data.keyframe_insert("energy", frame=F(0)); lo.data.keyframe_insert("energy", frame=F(t_on - .05))
            lo.data.energy = 60; lo.data.keyframe_insert("energy", frame=F(t_on))
    fireflies((IX - 1.4, 1.0), 2.5, 10, st["glow_beat"], END, seed=9, z=(1.2, 2.8))
    # ---- the Winter Lights clearing at x=100
    WX = 100; ground(90, (.92, .94, 1), (WX, 0, 0))
    for i in range(30): pine(WX + r.uniform(-26, 26), r.uniform(5, 30), r.uniform(1.2, 2.0))
    for i in range(8): pine(WX + r.choice([-1, 1]) * r.uniform(8, 15), r.uniform(-6, 2), r.uniform(1.0, 1.5))
    cols = ((1, .7, .3), (1, .5, .45), (.95, .85, .45), (.7, .8, 1))
    for i in range(26):
        a = i * .24 - 3.1; rr = 4.5 + (i % 3) * 1.6; x, y = WX + math.cos(a) * rr, 2 + math.sin(a) * rr * .6
        cyl((x, y, .7), .04, 1.4, (.3, .2, .12), verts=6)
        lantern((x, y, 1.35), light=90 if i % 5 == 0 else 0, glow=1.4)
    for p0, p1 in (((WX - 6, 3, 2.4), (WX + 6, 3, 2.4)), ((WX - 5, 6, 2.8), (WX + 5, 6, 2.8)), ((WX - 7, -.5, 2.2), (WX - 1, 5, 2.6)), ((WX + 7, -.5, 2.2), (WX + 1, 5, 2.6))):
        fairy_lights(p0, p1, sag=.4, n=20)
    for i in range(12): sphere((WX + r.uniform(-9, 9), r.uniform(-8, 6), 0), (r.uniform(.4, .9),) * 2 + (r.uniform(.15, .3),), (.95, .96, 1), seg=12, rough=.8)
    fireflies((WX, 2), 7, 26, 0, END, seed=3, z=(.6, 3.5))
    snowfall(0, END, (WX, 0, 0), size=22, rate=300, flake=.035, name="snow1")
    mw = bpy.data.lights.new("warmWX", "AREA"); mw.energy = 700; mw.size = 10; mw.color = (1, .7, .45)
    mwo = bpy.data.objects.new("warmWX", mw); sc.collection.objects.link(mwo); mwo.location = (WX, -5, 6); mwo.rotation_euler = (math.radians(40), 0, 0); mwo.visible_camera = False
    _shade_snow(); rim_lights(day=False)
    # ---- the family
    R = make_fox(Fox, (0, 0, -60), 1.0); FN = make_fox(FoxFern, (0, 0, -60), .92)
    bow = empty((-.2, .05, .45), FN.head)
    for sx in (-1, 1): sphere((sx * .08, 0, 0), (.08, .04, .06), (.95, .35, .55), bow, seg=10)
    sc_ = empty((0, -.05, 1.22), R.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, 0)); scarf = bpy.context.object
    scarf.parent = sc_; scarf.scale = (1, .9, .7); assign(scarf, mat((.2, .45, .35), .7))
    BR, JU = make_fox(Fox, (0, 0, -60), .5), make_fox(FoxFern, (0, 0, -60), .48)
    jb = empty((-.2, .05, .45), JU.head); sphere((0, 0, 0), (.07, .04, .05), (1, .8, .3), jb, seg=8)
    js = empty((0, -.05, 1.22), JU.rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.08, location=(0, 0, 0)); jsc = bpy.context.object
    jsc.parent = js; jsc.scale = (1, .9, .7); assign(jsc, mat((.85, .2, .2), .7)); sk(js, 0, 0); sk(js, st["juni_go"] - .05, 0); sk(js, st["juni_go"], 1)
    carry = [lantern((sx * .55, -.35, .75), JU.rig, glow=.7, light=0) for sx in (-1, 1)]
    for L in carry: sk(L, 0, 0); sk(L, nx["juni_plan"] - 1.0, 0); sk(L, nx["juni_plan"] - .9, 1); sk(L, st["lights_on"] + .5, 1); sk(L, st["lights_on"] + .55, 0)
    C = {"rusty": R, "fern": FN, "juni": JU, "bramble": BR}
    for k, w in who.items():
        if w in C and k in st: C[w].talk(st[k] + .05, en[k])
    for ch in C.values(): ch.face(0, "neutral"); kr(ch.rig, 0, (0, 0, 0)); kl(ch.rig, 0, (0, 0, 0))
    def tele(ch, t, x, y, rz=0, z=0):
        p = ch.root.location; kl(ch.root, t - 1 / FPS, tuple(p)); kr(ch.root, t - 1 / FPS, tuple(math.degrees(a) for a in ch.root.rotation_euler))
        kl(ch.root, t, (x, y, z)); kr(ch.root, t, (0, 0, rz))
    def away(t, *chs):
        for ch in chs: tele(ch, t, 0, 0, 0, z=-60)
    def lie(ch, t, on=True):
        for tt, o in ((t - 1 / FPS, not on), (t, on)): kr(ch.rig, tt, (0, 75 if o else 0, 0)); kl(ch.rig, tt, (0, 0, .35 if o else 0))
    def shiver(ch, t0, t1):
        k = t0
        while k < t1: kr(ch.head, k, (0, 0, 4)); kr(ch.head, k + .07, (0, 0, -4)); k += .14
        kr(ch.head, t1, (0, 0, 0))
    BED = (IX - 1.5, 1.15)
    # ---- cold open: Bramble in bed, sick, telling Juni to go without him
    a = 0; tele(BR, a, *BED, 0); lie(BR, a); BR.face(a, "sad"); tele(JU, a, IX - 2.7, .2, 40); JU.face(a, "sad"); away(a, R, FN)
    shiver(BR, .2, nx["cold_open"])
    ccam(a, (IX - .55, -.5, .75), (IX - 1.05, 1.1, .5), 55, fstop=1.6, loc2=(IX - .6, -.3, .72), t2=nx["cold_open"])
    # ---- hook: the Winter Lights clearing
    a = st["hook"]; away(a, BR, JU)
    ccam(a, (WX, -13, 1.8), (WX, 3, 1.6), 28, fstop=4, loc2=(WX, -10, 1.6), t2=nx["hook"]); sfx(a, "chime")
    t1 = text("The Winter Lights", (-400, 0, 3.4), .95, (1, .85, .55), emit=.6)
    t2 = text("Part 6", (-400, 0, 1.9), .9, (1, 1, 1), emit=.8)
    show(t1, st["title"] + .15, pop=.5); show(t2, st["title"] + .8, pop=.5); sfx(st["title"] + .15, "chime")
    ccam(st["title"], (-400, -12, 2.7), (-400, 0, 2.6), 35, fstop=8, loc2=(-400, -10.8, 2.7), t2=nx["title"])
    a = st["lights_intro"]; ccam(a, (WX - 4, -4, .6), (WX + 1, 3, 1.8), 24, fstop=2.8, loc2=(WX + 3, -4.5, .8), t2=nx["lights_intro"])
    # ---- the fever
    a = st["sick"]; tele(BR, a, *BED, 0); lie(BR, a); BR.face(a, "sad"); tele(FN, a, IX - .2, .3, 25); FN.face(a, "sad"); tele(JU, a, IX + .4, -.6, -60); JU.face(a, "sad")
    shiver(BR, a, nx["sad_beat"])
    ccam(a, (IX + 2.5, -4.2, 1.8), (IX - 1.0, .8, .5), 30, fstop=2.6, loc2=(IX + 2.0, -3.6, 1.6), t2=nx["sick"])
    a = st["fern_sorry"]; ccam(a, (IX + 1.2, -2.2, 1.5), None, 50, follow=FN, fz=1.6, fstop=1.8)
    a = st["sad_beat"]; away(a, FN, JU); ccam(a, (IX - .6, -.5, .75), (IX - 1.1, 1.1, .55), 50, fstop=1.6); _lid(BR, a + 1.2, 0)
    # ---- evening: everyone leaves for the lights... Juni stops
    a = st["juni_go"]; lie(BR, a, False); away(a, BR)
    tele(R, a, 1.6, -2.4, -20); tele(FN, a, .8, -2.8, -10); tele(JU, a, -.1, .3, 180); R.face(a, "happy"); FN.face(a, "happy")
    JU.walk(a + .3, -.1, -1.6, 2.2, bounce=.05)
    ccam(a, (-3.0, -7.0, 1.3), (.4, -1.2, .7), 32, fstop=2.6, loc2=(-2.4, -6.2, 1.1), t2=nx["juni_go"]); sfx(a + .3, "step")
    a = st["juni_stop"]; JU.face(a, "determined"); tele(JU, a, -.1, -1.6, 20)
    ccam(a, (-1.0, -3.3, .85), None, 42, follow=JU, fz=.8, fstop=1.6)
    # ---- Juni runs to the clearing and gathers lanterns
    a = st["juni_plan"]; away(a, R, FN); tele(JU, a, WX - 5, -6, -40); JU.face(a, "determined")
    JU.walk(a + .2, WX - .6, -1.0, nx["juni_plan"] - a - 1.4, bounce=.1, steps_per_s=5)
    ccam(a, (WX - 7.5, -9.5, 1.2), None, 32, follow=JU, fz=.5, fstop=2.2)
    a = st["carry_beat"]; tele(JU, a, 4, -12, 150); JU.face(a, "determined")
    JU.walk(a + .1, 2.2, -8.0, nx["carry_beat"] - a + 1.5, bounce=.06, steps_per_s=3)
    ccam(a, (-1.0, -6.0, .6), (3.2, -10, .5), 36, fstop=2.2)
    a = st["juni_trip"]; tele(JU, a, 1.4, -6.2, 160)
    for tt, rx in ((a + 1.9, 0), (a + 2.2, -65), (a + 3.6, -65), (a + 4.3, 0)): kr(JU.rig, tt, (rx, 0, 0))
    JU.face(a + 2.2, "sad"); JU.face(a + 4.0, "determined"); JU.walk(a + 4.6, .6, -3.6, nx["juni_trip"] - a - 4.6, bounce=.05); sfx(a + 2.2, "crunch")
    ccam(a, (-.4, -3.8, .35), None, 40, follow=JU, fz=.5, fstop=1.8)
    # ---- Bramble alone in the dim den
    a = st["den_night"]; away(a, JU); tele(BR, a, *BED, 0); lie(BR, a); _lid(BR, a, 1); BR.face(a, "sad"); BR.look(a + .5, -25, 0)
    ccam(a, (IX - 4.2, -3.0, 1.6), (IX - 1.4, .9, .5), 30, fstop=2.2, loc2=(IX - 3.4, -2.2, 1.3), t2=nx["den_night"])
    a = st["bramble_whisper"]; ccam(a, (IX - .6, -.5, .75), (IX - 1.1, 1.1, .55), 50, fstop=1.6)
    a = st["door_beat"]; tele(JU, a, IX + 3.6, -3.2, 140); JU.face(a, "happy"); JU.walk(a + .1, IX + .4, -.9, 2.0, bounce=.06, steps_per_s=4)
    BR.look(a + .6, -5, -40); ccam(a, (IX - 2.2, -2.8, 1.0), (IX + 2.0, -2.0, .6), 34, fstop=2.0); sfx(a + .2, "step")
    a = st["juni_arrive"]; tele(JU, a, IX - .3, .05, -30); JU.face(a, "laugh")
    ccam(a, (IX - 1.3, -1.6, .85), None, 42, follow=JU, fz=.8, fstop=1.6); _lid(BR, a + 1.2, 0)
    # ---- the lanterns go up
    a = st["lights_on"]; ccam(a, (IX + 1.6, -3.4, .9), (IX - 1.4, 1.0, 1.9), 26, fstop=2.6, loc2=(IX + 1.2, -3.0, .8), t2=nx["lights_on"])
    for j in range(10): sfx(a + .5 + j * .45, "pop") if j % 3 == 0 else None
    JU.walk(a + .3, IX - .6, -.2, 3.0, bounce=.05); JU.face(a, "happy")
    a = st["glow_beat"]; ccam(a, (IX - 4.0, -4.2, 2.4), (IX - 1.4, 1.0, 1.4), 28, fstop=3.2, loc2=(IX - 3.4, -3.6, 2.0), t2=nx["glow_beat"]); sfx(a, "chime")
    a = st["bramble_open"]; lie(BR, a, False); tele(BR, a, IX - 1.5, .9, 10, z=.35); _lid(BR, a, 1); BR.face(a, "happy")
    ccam(a, (IX - 1.0, -1.2, 1.25), None, 42, follow=BR, fz=1.05, fstop=1.6)
    a = st["juni_answer"]; tele(JU, a, IX - .6, .3, 20); JU.face(a, "happy"); ccam(a, (IX + .1, -1.6, .85), None, 42, follow=JU, fz=.8, fstop=1.6)
    # ---- the family comes home
    a = st["family"]; tele(BR, a, *BED, -10); lie(BR, a); _lid(BR, a, 0); tele(JU, a, IX - .9, 1.0, 10); lie(JU, a); _lid(JU, a, 0)
    tele(R, a, IX + 3.4, -3.0, 140); tele(FN, a, IX + 2.8, -3.5, 140); R.face(a, "happy"); FN.face(a, "happy")
    R.walk(a + .3, IX + 1.0, -1.2, 3.0, bounce=.03); FN.walk(a + .3, IX + .4, -1.7, 3.0, bounce=.03)
    ccam(a, (IX - 4.6, -4.6, 2.0), (IX - .6, .5, .8), 28, fstop=3.0, loc2=(IX - 4.0, -4.0, 1.8), t2=nx["family"])
    a = st["ending"]; away(a, R, FN, BR, JU)
    ccam(a, (3, -12, 2.0), (0, 1, 1.6), 28, fstop=5, loc2=(1, -15, 3.0), t2=END)
    show(text("Rusty, Fern, Juniper & Bramble", (0, 5, 7.5), .8, (1, .85, .6), emit=1.0), st["end"] + .8, pop=.5)
    for k, m in (("hook", "tender"), ("title", "cozy"), ("sick", "sad"), ("juni_stop", "hope"), ("juni_trip", "tense"), ("den_night", "sad"),
                 ("lights_on", "hope"), ("bramble_open", "tender"), ("family", "cozy")):
        mood(0 if k == "hook" else st[k], m)
    breathe(list(C.values()), 0, END); alive(list(C.values()), 0, END); CUES["rich"] = True
    CUES["amb"] = [[0, st["hook"], "fire"], [st["hook"], st["sick"], "wind"], [st["sick"], st["juni_go"], "fire"], [st["juni_go"], st["den_night"], "wind"],
                   [st["den_night"], st["ending"], "fire"], [st["ending"], END, "wind"]]
    for k in range(8): sfx(st["juni_plan"] + .4 + k * .4, "step")
    for k in range(6): sfx(st["carry_beat"] + .3 + k * .5, "crunch")
    sfx(st["sick"] + 1.0, "sniff"); sfx(st["cold_open"] + 2.5, "sniff")
    CUES["rain"] = []
    finish(END, "lights")
