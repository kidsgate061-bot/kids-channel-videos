"""Satisfying 3D loops for the second channel, rendered with Blender (Cycles, CPU).

Run:  blender -b -P loops/loops3d.py -- KIND OUT_DIR [RES_PCT=40] [FRAME=0] [STEP=2] [SEED=1]
  KIND: lastpiece | sorter | marbles
Each video ends exactly where it starts, so it replays seamlessly. Writes OUT_DIR/cues.json for loops/finish_loop.py.
All geometry, materials, motion and sound are generated here: fully original.
"""
import bpy, math, sys, os, json, random, colorsys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
KIND = argv[0] if argv else "lastpiece"
OUT = argv[1] if len(argv) > 1 else "/tmp/loop"
RES = int(argv[2]) if len(argv) > 2 else 40
STILL = int(argv[3]) if len(argv) > 3 else 0
STEP = int(argv[4]) if len(argv) > 4 else 2
SEED = int(argv[5]) if len(argv) > 5 else 1
os.makedirs(OUT, exist_ok=True)
random.seed(SEED)
FPS = 30
F = lambda s: int(round(s * FPS)) + 1
CUES = {"sfx": []}
def sfx(t, kind, pitch=0): CUES["sfx"].append([round(t, 3), kind, pitch])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = RES
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 12; sc.cycles.adaptive_threshold = .08
sc.cycles.use_denoising = False; sc.cycles.max_bounces = 4; sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"

_m = {}
def mat(col, rough=.25, emit=0.0, metal=0.0):
    k = (tuple(round(c, 3) for c in col), rough, emit, metal)
    if k in _m: return _m[k]
    m = bpy.data.materials.new(str(k)); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    _m[k] = m; return m
def assign(o, m): o.data.materials.clear(); o.data.materials.append(m)
def cube(loc, size, col, bevel=.06, **kw):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object
    o.scale = size if isinstance(size, tuple) else (size, size, size)
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4; b.limit_method = "NONE"
    assign(o, mat(col, **kw)); return o
def sphere(loc, r, col, **kw):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=loc); o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat(col, **kw)); return o
def kl(o, t, loc): o.location = loc; o.keyframe_insert("location", frame=F(t))
def ks(o, t, s): o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert("scale", frame=F(t))
def kr(o, t, r): o.rotation_euler = [math.radians(a) for a in r]; o.keyframe_insert("rotation_euler", frame=F(t))

def studio(bg=(.06, .06, .09), floor=(.12, .12, .16)):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    n = w.node_tree.nodes["Background"]; n.inputs["Color"].default_value = (*bg, 1); n.inputs["Strength"].default_value = 1
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.02)); assign(bpy.context.object, mat(floor, .5))
    for loc, en, sz, rot in [((-4, -4, 7), 260, 5, (40, 0, -45)), ((5, -2, 5), 120, 4, (50, 0, 60)), ((0, 6, 6), 160, 6, (-50, 0, 0))]:
        l = bpy.data.lights.new("a", "AREA"); l.energy = en; l.size = sz
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]

def camera(dist=8.6, height=7.0, look=(0, 0, .6), dur=12.0, sway=12, ang=-35, lens=42):
    c = bpy.data.cameras.new("c"); c.lens = lens
    cam = bpy.data.objects.new("c", c); sc.collection.objects.link(cam); sc.camera = cam
    tgt = bpy.data.objects.new("t", None); sc.collection.objects.link(tgt); tgt.location = look
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    steps = 24
    for i in range(steps + 1):                                  # gentle sway that ends where it starts
        t = dur * i / steps; a = math.radians(ang + sway * math.sin(2 * math.pi * t / dur))
        kl(cam, t, (dist * math.sin(a), -dist * math.cos(a), height))
    return cam

def palette(n, h0=None, sat=.55, val=.95):
    h0 = random.random() if h0 is None else h0
    return [colorsys.hsv_to_rgb((h0 + .75 * i / n) % 1, sat, val) for i in range(n)]

def spiral(n):
    order, top, left, bot, right = [], 0, 0, n - 1, n - 1
    while top <= bot and left <= right:
        order += [(top, c) for c in range(left, right + 1)]; top += 1
        order += [(r, right) for r in range(top, bot + 1)]; right -= 1
        if top <= bot: order += [(bot, c) for c in range(right, left - 1, -1)]; bot -= 1
        if left <= right: order += [(r, left) for r in range(bot, top - 1, -1)]; left += 1
    return order


def empty(loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new("e", None); sc.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e

class Face:
    """Googly eyes + brows + blush on the -Y side of an object (parented, so they move with it)."""
    def __init__(self, parent, size=.92, z=.08, gap=.2, er=.13):
        h = size / 2
        self.eyes, self.pupils, self.brows = [], [], []
        for sx in (-1, 1):
            e = empty((sx * gap, -h - .01, z), parent)
            w = sphere((0, 0, 0), er, (1, 1, 1), rough=.2); w.parent = e; w.scale = (1, .45, 1.15)
            pv = empty((0, -er * .35, 0), e)
            pu = sphere((0, 0, 0), er * .55, (.02, .02, .02), rough=.1); pu.parent = pv; pu.scale = (1, .5, 1.1)
            br = cube((0, -.02, er * 1.45), (er * 1.6, .04, .045), (.05, .05, .05), bevel=0); br.parent = e
            self.eyes.append(e); self.pupils.append(pv); self.brows.append(br)
        self.blush = []
        for sx in (-1, 1):
            b = sphere((sx * gap * 1.65, -h - .02, z - .17), .07, (1, .4, .5), rough=.6); b.parent = parent; b.scale = (1, .3, .6)
            self.blush.append(b); ks(b, 0, 0)
    def look(self, t, dx=0, dz=0):
        for p in self.pupils: kl(p, t, (dx * .06, -.045, dz * .06))
    def blink(self, t):
        for e in self.eyes: ks(e, t, 1); ks(e, t + .06, (1, 1, .1)); ks(e, t + .14, 1)
    def happy(self, t, t1=None):
        for e in self.eyes: ks(e, t, 1); ks(e, t + .1, (1, 1, .25))
        if t1:
            for e in self.eyes: ks(e, t1, (1, 1, .25)); ks(e, t1 + .1, 1)
    def worried(self, t, on=True):
        for i, b in enumerate(self.brows):
            kr(b, t, (0, (-1 if i == 0 else 1) * (-22 if on else 0), 0))
    def angry(self, t):
        for i, b in enumerate(self.brows): kr(b, t, (0, (-1 if i == 0 else 1) * 22, 0))
    def blushing(self, t, t1):
        for b in self.blush: ks(b, t, 0); ks(b, t + .2, (1, .3, .6)); ks(b, t1, (1, .3, .6)); ks(b, t1 + .2, 0)

def sweat(parent_loc, t0, t1):
    d = sphere(parent_loc, .08, (.4, .75, 1), rough=.05); d.scale = (1, 1, 1.5)
    ks(d, 0, 0); ks(d, t0, 0); ks(d, t0 + .15, (1, 1, 1.5))
    x, y, z = parent_loc; kl(d, t0, (x, y, z)); kl(d, t1, (x, y, z - .5)); ks(d, t1, (1, 1, 1.5)); ks(d, t1 + .1, 0)

def smooth_all():
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "AUTO"

# ------------------------------------------------------------------ 1. the last piece clicks in
def lastpiece():
    DUR = 12.0; N = 5; C = 1.0
    studio()
    half = N * C / 2
    cube((0, 0, .1), (N * C + .5, N * C + .5, .2), (.2, .2, .26), bevel=.08, rough=.35)          # tray base
    for sx, sy, w, d in [(0, 1, N * C + .5, .25), (0, -1, N * C + .5, .25), (1, 0, .25, N * C + .5), (-1, 0, .25, N * C + .5)]:
        cube((sx * (half + .125), sy * (half + .125), .45), (w, d, .7), (.2, .2, .26), bevel=.06, rough=.35)
    order = spiral(N)
    cols = palette(len(order) - 1)
    t, gap = .5, .27
    cubes = []
    for i, (r, c) in enumerate(order):
        x, y = (c - (N - 1) / 2) * C, ((N - 1) / 2 - r) * C
        last = i == len(order) - 1
        o = cube((x, y, 6), .92, (1, .78, .2) if last else cols[i], rough=.15 if last else .3, metal=.9 if last else 0)
        cubes.append(o)
        if not last:
            kl(o, 0, (x, y, 7)); kl(o, t, (x, y, 7)); kl(o, t + .32, (x, y, .66)); kl(o, t + .4, (x, y, .78)); kl(o, t + .48, (x, y, .66))
            ks(o, t + .3, 1); ks(o, t + .34, (1.06, 1.06, .88)); ks(o, t + .44, 1)
            sfx(t + .32, "tock", i); t += gap
        else:
            t += .3
            root = empty((x, y, 7)); o.parent = root; o.location = (0, 0, 0)
            face = Face(o); face.look(0, 0, 0)
            kl(root, 0, (x, y, 7)); kl(root, t, (x, y, 7)); kl(root, t + .5, (x, y, 2.0)); sfx(t + .3, "whoosh")
            face.look(t + .6, 0, -1); face.worried(t + .6); face.worried(t + .55, False)          # looks down... nervous
            sweat((x - .38, y - .5, 2.4), t + .9, t + 1.8)
            for k in range(6): kr(root, t + 1.0 + k * .12, (0, 0, 14 if k % 2 else -14))            # shakes "no"
            kr(root, t + 1.75, (0, 0, 0)); sfx(t + 1.0, "nope")
            kl(root, t + 1.0, (x, y, 2.0)); kl(root, t + 1.9, (x, y, 2.6))                           # backs away upward
            # the neighbour cube jumps up and bonks it in
            nb = cubes[-1]; nx, ny, _ = nb.location
            kl(nb, t + 2.0, (nx, ny, .66)); kl(nb, t + 2.35, (nx, ny, 3.3)); kl(nb, t + 2.55, (nx, ny, 3.3)); kl(nb, t + 2.9, (nx, ny, .66))
            kr(nb, t + 2.35, (0, 0, 0)); kr(nb, t + 2.55, (0, 25, 0)); kr(nb, t + 2.9, (0, 0, 0))
            face.look(t + 2.3, 1, 0); face.worried(t + 2.3)
            kl(root, t + 2.5, (x, y, 2.6)); kl(root, t + 2.75, (x, y, .66)); sfx(t + 2.5, "bonk"); sfx(t + 2.75, "click"); sfx(t + 2.8, "chime")
            ks(o, t + 2.72, 1); ks(o, t + 2.8, (1.1, 1.1, .82)); ks(o, t + 2.95, 1)
            flash = cube((x, y, .66), .95, (1, .85, .3), bevel=.06, emit=6)
            ks(flash, 0, 0); ks(flash, t + 2.74, 0); ks(flash, t + 2.8, 1.15); ks(flash, t + 3.2, 0)
            face.worried(t + 3.0, False); face.happy(t + 3.1); face.blushing(t + 3.1, t + 4.6)
            t = t + .6
            t_end = t + 3.6
    # every cube pops out in a wave, back to the empty tray (= first frame)
    DUR = max(DUR, t_end + 3.0)
    t0 = DUR - 2.4
    for i, o in enumerate(cubes):
        x, y, _ = o.location
        tgt = o.parent if o.parent else o
        x, y, _ = tgt.location
        d = math.hypot(x, y); ts = t0 + d * .18
        kl(tgt, ts, (x, y, .66)); kl(tgt, ts + .35, (x, y, 1.9)); ks(tgt, ts, 1); ks(tgt, ts + .35, 0)
    sfx(t0, "sweep"); smooth_all(); camera(dur=DUR)
    return DUR, "The Last Cube Was Too Scared to Go In 😰🟨"

# ------------------------------------------------------------------ 2. marbles fill the gaps
def marbles():
    DUR = 12.0; N = 6; R = .38; C = .8
    studio(bg=(.93, .9, .86), floor=(.85, .8, .74)); camera(dur=DUR, dist=9.5, height=9.5)
    half = N * C / 2
    cube((0, 0, .08), (N * C + .4, N * C + .4, .16), (.95, .95, .97), bevel=.1, rough=.2)
    cols = palette(N, sat=.5)
    slots = [(r, c) for r in range(N) for c in range(N)]
    missing = random.sample(slots, 9)
    sph = []
    for (r, c) in slots:
        x, y = (c - (N - 1) / 2) * C, ((N - 1) / 2 - r) * C
        o = sphere((x, y, .16 + R), R, cols[(r + c) % N], rough=.08)
        sph.append((o, (r, c) in missing, x, y))
    t = 1.2
    for o, miss, x, y in sph:
        if not miss:
            kl(o, 0, (x, y, .16 + R)); continue
        start = (x + random.choice([-1, 1]) * 4, y + 6, .16 + R)
        kl(o, 0, start); kl(o, t, start)
        kl(o, t + .55, (x, y, .16 + R + .25)); kl(o, t + .65, (x, y, .16 + R)); sfx(t + .62, "marble", len(CUES["sfx"]))
        kr(o, t, (0, 0, 0)); kr(o, t + .65, (720, 0, 0))
        t += .65
    sfx(t + .1, "chime")
    t0 = DUR - 2.2                                                   # the missing ones roll back out to loop
    for o, miss, x, y in sph:
        if miss:
            st = o.animation_data.action.fcurves[0].keyframe_points[0].co[1]
            kl(o, t0, (x, y, .16 + R)); kl(o, t0 + 1.6, (x + 4 * (1 if x > 0 else -1), y + 6, .16 + R))
    sfx(t0, "sweep")
    return DUR, "Tiny Marbles Fill Every Gap 🔮"


# ------------------------------------------------------------------ 3. the square that didn't fit
def sorter():
    studio(bg=(.08, .07, .12), floor=(.16, .14, .2))
    board = cube((0, 0, .35), (5.2, 2.4, .7), (.95, .9, .82), bevel=.12, rough=.35)
    holes = {"circle": -1.6, "tri": 0.0, "square": 1.6}
    bpy.ops.mesh.primitive_cylinder_add(radius=.5, depth=.02, location=(holes["circle"], 0, .71)); assign(bpy.context.object, mat((.02, .02, .03), .9))
    bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=.58, depth=.02, location=(holes["tri"], 0, .71), rotation=(0, 0, math.radians(90))); assign(bpy.context.object, mat((.02, .02, .03), .9))
    sqh = cube((holes["square"], 0, .71), (.95, .95, .02), (.02, .02, .03), bevel=0, rough=.9)
    # a cloth hides the square hole until the reveal
    cloth = cube((holes["square"], 0, .74), (1.15, 1.15, .04), (.95, .9, .82), bevel=.02, rough=.35)
    def char(kind, col, start):
        root = empty(start)
        if kind == "circle":
            bpy.ops.mesh.primitive_cylinder_add(radius=.45, depth=.5, location=(0, 0, .25)); o = bpy.context.object
            bv = o.modifiers.new("b", "BEVEL"); bv.width = .08; bv.segments = 4
            for p in o.data.polygons: p.use_smooth = True
        elif kind == "tri":
            bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=.52, depth=.5, location=(0, 0, .25), rotation=(0, 0, math.radians(90))); o = bpy.context.object
            bv = o.modifiers.new("b", "BEVEL"); bv.width = .06; bv.segments = 3
        else:
            o = cube((0, 0, .45), .9, col, rough=.25)
        assign(o, mat(col, .25)); o.parent = root
        f = Face(o if kind == "square" else root, size=.9, z=.05 if kind == "square" else .3, gap=.19, er=.14)
        return root, o, f
    C, co, cf = char("circle", (.3, .65, 1), (-4.2, -.2, .7))
    T, to, tf = char("tri", (1, .45, .4), (-4.6, .3, .7))
    S, so, sf = char("square", (1, .8, .2), (-5.2, -.1, .7))
    def slide(r, t0, t1, frm, to_):
        kl(r, t0, frm); kl(r, t1, to_)
    def drop(r, t, x, sound):
        kl(r, t, (x, 0, .7)); kl(r, t + .25, (x, 0, .9)); kl(r, t + .55, (x, 0, -.6)); ks(r, t + .45, 1); ks(r, t + .6, 0); sfx(t + .45, sound)
    # circle: smooth
    slide(C, 0, .4, (-4.2, -.2, .7), (-4.2, -.2, .7)); slide(C, .4, 1.4, (-4.2, -.2, .7), (-1.6, 0, .7)); cf.look(.4, 1, 0)
    drop(C, 1.6, -1.6, "plop"); cf.happy(1.5)
    # triangle: smooth
    slide(T, 0, 1.8, (-4.6, .3, .7), (-4.6, .3, .7)); slide(T, 1.8, 2.8, (-4.6, .3, .7), (0, 0, .7)); tf.look(1.8, 1, 0)
    drop(T, 3.0, 0, "plop"); tf.happy(2.9)
    # square: confident... tries the circle hole
    slide(S, 0, 3.4, (-5.2, -.1, .7), (-5.2, -.1, .7)); slide(S, 3.4, 4.4, (-5.2, -.1, .7), (-1.6, 0, .7)); sf.look(3.4, 1, -1)
    sf.angry(3.4)
    kl(S, 4.6, (-1.6, 0, .7)); kl(S, 4.8, (-1.6, 0, 1.1)); kl(S, 5.0, (-1.6, 0, .7)); sfx(5.0, "bonk")       # BONK
    ks(so, 4.98, 1); ks(so, 5.05, (1.15, 1.15, .7)); ks(so, 5.25, 1)
    kl(S, 5.5, (-1.6, 0, .7)); kl(S, 5.7, (-1.6, 0, 1.3)); kl(S, 5.95, (-1.6, 0, .7)); sfx(5.95, "bonk")      # BONK again
    ks(so, 5.93, 1); ks(so, 6.0, (1.25, 1.25, .55)); ks(so, 6.3, 1)
    sf.worried(6.3); sweat((-1.95, -.55, 1.7), 6.4, 7.4)
    for k in range(5): kr(S, 6.6 + k * .1, (0, 0, 45 * (k + 1)))                                      # tries spinning
    kr(S, 7.2, (0, 0, 225)); sfx(6.6, "spin")
    ks(so, 7.3, 1); ks(so, 7.6, (.6, .6, 1.5)); ks(so, 8.0, (.6, .6, 1.5)); sfx(7.4, "squeeze")        # tries squeezing
    ks(so, 8.3, 1); sfx(8.3, "boing")
    sf.look(8.4, -1, 0); tf.look(0, 0, 0)
    # the reveal: the cloth blows off the square hole
    kl(cloth, 8.6, (1.6, 0, .74)); kl(cloth, 9.1, (3.5, 1.5, 2.6)); kr(cloth, 8.6, (0, 0, 0)); kr(cloth, 9.1, (40, 60, 90))
    ks(cloth, 9.0, (1.15, 1.15, .04)); ks(cloth, 9.2, 0); sfx(8.6, "whoosh")
    sf.look(9.0, 1, -1); sf.worried(9.0, False); sf.blushing(9.2, 10.6)
    kr(S, 9.3, (0, 0, 225)); kr(S, 9.6, (0, 0, 180))
    slide(S, 9.6, 10.4, (-1.6, 0, .7), (1.6, 0, .7)); sfx(9.7, "tiptoe")
    drop(S, 10.6, 1.6, "click"); sfx(10.7, "chime"); sf.happy(10.5)
    # reset for the loop: everyone hops back to the start, the cloth floats back
    DUR = 13.5
    for r, st in [(C, (-4.2, -.2, .7)), (T, (-4.6, .3, .7)), (S, (-5.2, -.1, .7))]:
        ks(r, 11.6, 0); kl(r, 11.6, st); ks(r, 12.2, 1)
    kr(S, 11.6, (0, 0, 0))
    for f in (cf, tf, sf):
        for e in f.eyes: ks(e, 11.6, 1)
    kl(cloth, 11.6, (3.5, 1.5, 2.6)); kl(cloth, 12.6, (1.6, 0, .74)); kr(cloth, 12.6, (0, 0, 0)); ks(cloth, 11.6, 0); ks(cloth, 12.0, (1.15, 1.15, .04))
    sfx(11.6, "pop")
    smooth_all(); camera(dur=DUR, look=(0, 0, .5), dist=9.4, height=6.6)
    return DUR, "The Square Didn't Know Where to Go 😭🟨"

# ------------------------------------------------------------------ 4. the tiny ball wants to join the Newton's cradle
def cradle():
    DUR = 12.2; L = 2.0; R = .35; TOP = 3.2; A = 35
    studio(bg=(.1, .09, .14), floor=(.18, .16, .22))
    cube((0, 0, .7), (7.6, 1.8, .2), (.95, .92, .86), bevel=.08, rough=.3)
    for x in (-3.4, 3.4): cube((x, 0, 1.95), (.14, .14, 2.5), (.85, .85, .9), bevel=.04, rough=.15, metal=.8)
    cube((0, 0, TOP + .05), (7.0, .14, .14), (.85, .85, .9), bevel=.04, rough=.15, metal=.8)
    cols = palette(5, h0=.55, sat=.55)
    piv, faces = [], []
    for i in range(5):
        x = (i - 2) * (2 * R)
        pv = empty((x, 0, TOP))
        b = sphere((0, 0, -L), R, cols[i], rough=.12); b.parent = pv
        bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=L, location=(0, 0, -L / 2)); st = bpy.context.object
        assign(st, mat((.9, .9, .95), .3)); st.parent = pv
        f = Face(b, size=2 * R, z=.05, gap=.12, er=.085); piv.append(pv); faces.append(f)
    tiny = empty((6.0, 0, 1.02)); tb = sphere((0, 0, 0), .22, (1, .45, .62), rough=.2); tb.parent = tiny
    tf = Face(tb, size=.44, z=.03, gap=.08, er=.06)
    def sw(i, t, ang): kr(piv[i], t, (0, ang, 0))
    # the steady clack-clack: left out (+A) at even seconds, right out (-A) at odd seconds, a clack every half second between
    def half(t_out, side, ang=A):
        i = 0 if side == "L" else 4; a_ = ang if side == "L" else -ang
        sw(i, t_out - .5, 0); sw(i, t_out, a_); sw(i, t_out + .5, 0); sfx(t_out + .5, "click")
    for i in range(5): sw(i, 0, 0)
    sw(0, 0, A); sw(0, .5, 0); sfx(.5, "click")
    t = 1.0
    while t < 9.1:
        half(t, "R" if round(t) % 2 == 1 else "L"); t += 1.0
    # 9.0 right was out; the tiny ball headbutts it on the way back: the left ball flies out HUGE
    sw(0, 9.5, 0); sw(0, 10.1, 85); sw(0, 10.7, 0); sfx(10.1, "boing"); sfx(10.7, "click")
    sw(4, 10.7, 0); sw(4, 11.2, -A); sw(4, 11.7, 0); sfx(11.7, "click"); sw(0, 11.7, 0); sw(0, DUR, A)
    for f in faces:                                                                          # the big balls are shocked
        for e in f.eyes: ks(e, 9.4, 1); ks(e, 9.6, 1.45); ks(e, 10.8, 1.45); ks(e, 11.1, 1)
    # the tiny ball: rolls in, curious
    kl(tiny, 0, (6.0, 0, 1.02)); kl(tiny, 1.0, (6.0, 0, 1.02)); kl(tiny, 2.1, (2.75, 0, 1.02)); kr(tiny, 1.0, (0, 0, 0)); kr(tiny, 2.1, (0, -540, 0))
    tf.look(2.2, -1, 1); sfx(1.2, "tiptoe")
    # attempt 1: hops up just as the right ball swings out: BONK, flies away
    kl(tiny, 2.55, (2.75, 0, 1.02)); kl(tiny, 2.8, (2.55, 0, 1.55)); sfx(2.82, "bonk")
    kl(tiny, 3.35, (6.5, 0, 3.6)); kr(tiny, 2.8, (0, -540, 0)); kr(tiny, 3.35, (0, 180, 0)); sfx(2.9, "whoosh")
    # attempt 2: back, grumpy; ducks under the next swing (squash), relieved
    kl(tiny, 5.4, (6.5, 0, 1.02)); kl(tiny, 6.3, (2.6, 0, 1.02)); kr(tiny, 5.4, (0, 0, 0)); kr(tiny, 6.3, (0, -500, 0))
    tf.angry(5.6); tf.look(6.3, -1, 1); sfx(5.6, "tiptoe")
    ks(tiny, 6.6, 1); ks(tiny, 6.8, (1.35, 1.35, .55)); kl(tiny, 6.6, (2.6, 0, 1.02)); kl(tiny, 6.8, (2.6, 0, .89))
    kl(tiny, 7.2, (2.6, 0, .89)); ks(tiny, 7.2, (1.35, 1.35, .55)); ks(tiny, 7.4, 1); kl(tiny, 7.4, (2.6, 0, 1.02)); sfx(7.4, "boing")
    tf.worried(7.5, False); tf.happy(7.5, 8.0)
    # attempt 3: perfect timing, a headbutt as the right ball swings back
    kl(tiny, 9.0, (2.6, 0, 1.02)); kl(tiny, 9.28, (2.45, 0, 1.25)); kl(tiny, 9.5, (2.6, 0, 1.02)); sfx(9.3, "tock", 12)
    tf.blushing(9.8, 10.8); tf.happy(9.8, 10.6); sfx(10.3, "chime")
    # proud exit, back to where it started (seamless loop)
    kl(tiny, 10.9, (2.6, 0, 1.02)); kl(tiny, 12.0, (6.0, 0, 1.02)); kr(tiny, 10.9, (0, -500, 0)); kr(tiny, 12.0, (0, 0, 0))
    for f in (tf,):
        for e in f.eyes: ks(e, 11.2, 1)
    kl(tiny, DUR, (6.0, 0, 1.02))
    for b in tf.brows: kr(b, 11.0, (0, 0, 0))
    smooth_all(); camera(dur=DUR, dist=7.0, height=2.6, look=(.9, 0, 1.5), sway=6, ang=48, lens=32)
    return DUR, "The Tiny Ball Wanted to Join the Big Balls 🥺⚪"

DUR, TITLE = {"lastpiece": lastpiece, "marbles": marbles, "sorter": sorter, "cradle": cradle}[KIND]()
sc.frame_start, sc.frame_end = 1, int(DUR * FPS)
CUES["duration"] = DUR; CUES["title"] = TITLE
json.dump(CUES, open(os.path.join(OUT, "cues.json"), "w"), indent=1)
sc.render.image_settings.file_format = "PNG"
if STILL:
    sc.frame_set(STILL); sc.render.filepath = os.path.join(OUT, f"still_{STILL:04d}.png"); bpy.ops.render.render(write_still=True)
else:
    sc.frame_step = STEP; sc.render.use_overwrite = False; sc.render.filepath = os.path.join(OUT, "f_"); bpy.ops.render.render(animation=True)
