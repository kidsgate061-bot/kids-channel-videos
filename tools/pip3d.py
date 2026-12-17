"""Pip the Chick — original wordless 3D story Shorts, rendered with Blender (Cycles, CPU).

Run:  blender -b -P tools/pip3d.py -- EPISODE OUT_DIR [RES_PCT=40] [FRAME=0] [STEP=2]
  EPISODE: lonely | fly | shell | snow | gift | ball
  FRAME>0 renders one still (for checks); FRAME=0 renders the animation every STEP frames.
Writes OUT_DIR/cues.json (music moods + sound-effect times) for tools/finish_story.py.
Every model, material and motion is built here from primitives: fully original.
"""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EP = argv[0] if argv else "lonely"
OUT = argv[1] if len(argv) > 1 else "/tmp/pip"
RES = int(argv[2]) if len(argv) > 2 else 40
STILL = int(argv[3]) if len(argv) > 3 else 0
STEP = int(argv[4]) if len(argv) > 4 else 2
os.makedirs(OUT, exist_ok=True)
FPS = 30
F = lambda s: int(round(s * FPS)) + 1          # seconds -> frame
CUES = {"moods": [], "sfx": []}
def sfx(t, kind): CUES["sfx"].append([round(t, 3), kind])
def mood(t, m): CUES["moods"].append([round(t, 3), m])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = RES
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 10
sc.cycles.adaptive_threshold = .08
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"

# ------------------------------------------------------------------ basics
_mats = {}
def mat(col, rough=.45, emit=0.0, key=None):
    k = key or (tuple(round(c, 3) for c in col), rough, emit)
    if k in _mats:
        return _mats[k]
    m = bpy.data.materials.new(str(k)); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    _mats[k] = m
    return m

def assign(o, m): o.data.materials.clear(); o.data.materials.append(m)

def sphere(loc, scale, col, parent=None, seg=24, rough=.45, emit=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(6, seg // 2), location=loc)
    o = bpy.context.object; o.scale = scale
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat(col, rough, emit))
    if parent: o.parent = parent
    return o

def cone(loc, r1, r2, depth, col, rot=(0, 0, 0), parent=None, verts=24):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat(col, .5))
    if parent: o.parent = parent
    return o

def cube(loc, scale, col, parent=None, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = scale
    if bevel:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 3
    assign(o, mat(col, .4))
    if parent: o.parent = parent
    return o

def empty(loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new("e", None); sc.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e

def text(body, loc, size, col, rot_x=90):
    bpy.ops.object.text_add(location=loc); t = bpy.context.object
    t.data.body = body; t.data.size = size; t.data.extrude = .1; t.data.bevel_depth = .025
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    t.rotation_euler = (math.radians(rot_x), 0, 0)
    assign(t, mat(col, .3, emit=.3))
    return t

# keyframe helpers (t in seconds)
def kl(o, t, loc): o.location = loc; o.keyframe_insert("location", frame=F(t))
def kr(o, t, rot): o.rotation_euler = [math.radians(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=F(t))
def ks(o, t, s):
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert("scale", frame=F(t))
def show(o, t0, t1=None, s=1.0, pop=.25):
    """Pop an object in at t0 (with overshoot) and out at t1."""
    ks(o, 0, 0); ks(o, t0, 0); ks(o, t0 + pop * .6, s * 1.25); ks(o, t0 + pop, s)
    if t1 is not None:
        ks(o, t1, s); ks(o, t1 + .15, 0)

# ------------------------------------------------------------------ sets
def set_meadow():
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (.18, .55, 1, 1); bg.inputs["Strength"].default_value = .85
    bpy.ops.mesh.primitive_plane_add(size=80); assign(bpy.context.object, mat((.18, .62, .12), .8))
    for i, (x, y, s) in enumerate([(-6, 14, 7), (5, 16, 8), (0, 22, 10), (12, 20, 7), (-13, 19, 8)]):
        sphere((x, y, -s * .55), (s, s * .7, s), (.12 + .04 * i, .55, .15), rough=.9)
    for i, (x, z) in enumerate([(-5, 9), (4, 11), (0, 14), (7, 8.5)]):
        for dx, dz, r in [(0, 0, 1), (1.1, .3, 1.2), (2.2, 0, .9)]:
            sphere((x + dx, 25, z + dz), (r, r * .8, r), (1, 1, 1), rough=1, emit=.6)
    flowers(); lights()

def set_snow():
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (.45, .65, .95, 1); bg.inputs["Strength"].default_value = .8
    bpy.ops.mesh.primitive_plane_add(size=80); assign(bpy.context.object, mat((.92, .95, 1.0), .7))
    for i, (x, y, s) in enumerate([(-6, 14, 7), (5, 16, 8), (0, 22, 10), (12, 20, 7), (-13, 19, 8)]):
        sphere((x, y, -s * .55), (s, s * .7, s), (.85, .9, 1), rough=.8)
    random.seed(9)
    for i in range(14):
        x, y = random.choice([-1, 1]) * random.uniform(3.2, 9), random.uniform(3, 12)
        h = random.uniform(1.6, 3)
        cone((x, y, h * .5 + .3), h * .4, 0, h, (.05, .38, .2))
        cone((x, y, h * .9), h * .28, 0, h * .6, (.9, .95, 1))
        cube((x, y, .2), (.12, .12, .2), (.35, .2, .1), bevel=0)
    lights(sun=2.2)

def flowers():
    random.seed(3)
    for i in range(26):
        x, y = random.uniform(-6, 6), random.uniform(-1.5, 8)
        if abs(x) < 3.6 and -1.2 < y < 2.4:
            continue
        c = random.choice([(1, .4, .6), (1, .9, .2), (.6, .5, 1), (1, 1, 1)])
        for k in range(5):
            a = k * 2 * math.pi / 5
            sphere((x + .13 * math.cos(a), y + .13 * math.sin(a), .06), (.1, .1, .04), c, seg=10, rough=.6)
        sphere((x, y, .08), (.07, .07, .05), (1, .7, .1), seg=10)

def lights(sun=2.6):
    s = bpy.data.lights.new("sun", "SUN"); s.energy = sun; s.angle = math.radians(12)
    so = bpy.data.objects.new("sun", s); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
    f = bpy.data.lights.new("fill", "AREA"); f.energy = 250; f.size = 8
    fo = bpy.data.objects.new("fill", f); sc.collection.objects.link(fo)
    fo.location = (0, -9, 6); fo.rotation_euler = (math.radians(60), 0, 0)

CAM = TGT = None
def camera(loc=(0, -5.6, 1.8), tgt=(0, .6, 1.3)):
    global CAM, TGT
    c = bpy.data.cameras.new("cam"); c.lens = 26; c.shift_y = .14
    CAM = bpy.data.objects.new("cam", c); sc.collection.objects.link(CAM); sc.camera = CAM; CAM.location = loc
    TGT = empty(tgt)
    tc = CAM.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"

# ------------------------------------------------------------------ characters & props
YEL = (1, .82, .15); ORA = (1, .45, .05); BLK = (.02, .02, .02); WHT = (1, 1, 1); PINK = (1, .45, .5)

class Chick:
    def __init__(self, loc, col=YEL, s=.62, bow=None, hat=False):
        self.root = empty(loc); self.base = Vector(loc); self.s = s
        self.rig = empty((0, 0, 0), self.root)           # rig takes squash / tilt so root stays clean
        r = self.rig
        sphere((0, 0, .62), (.62, .58, .6), col, r)
        self.head = empty((0, -.05, 1.3), r)
        h = self.head
        sphere((0, 0, 0), (.45, .43, .43), col, h)
        sphere((0, .05, .45), (.08, .08, .16), col, h, seg=12)
        cone((0, -.45, -.06), .12, 0, .26, ORA, rot=(math.radians(90), 0, 0), parent=h)
        for sx in (-1, 1):
            sphere((sx * .17, -.32, .08), (.11, .07, .14), BLK, h, seg=16, rough=.15)
            sphere((sx * .17 + .04, -.39, .15), (.035, .02, .04), WHT, h, seg=8, rough=.15)
            sphere((sx * .28, -.28, -.1), (.08, .03, .05), PINK, h, seg=10)
        self.wings = []
        for sx in (-1, 1):
            piv = empty((sx * .5, 0, .95), r)
            w = sphere((sx * .1, 0, -.25), (.12, .3, .38), col, piv); w.rotation_euler = (0, sx * math.radians(25), 0)
            self.wings.append(piv)
            sphere((sx * .22, -.2, .04), (.14, .22, .05), ORA, r, seg=12)
        if bow:
            for sx in (-1, 1):
                sphere((sx * .12, .02, .42), (.12, .06, .08), bow, h, seg=12)
            sphere((0, .02, .42), (.05, .05, .05), bow, h, seg=10)
        if hat:
            cone((0, 0, .45), .33, .02, .5, (.85, .05, .1), rot=(math.radians(-15), 0, 0), parent=h)
            sphere((0, .12, .7), (.08, .08, .08), WHT, h, seg=10)
            bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.07, location=(0, 0, .22))
            t = bpy.context.object; assign(t, mat(WHT, .9)); t.parent = h
        self.root.scale = (s, s, s)

    def at(self, t, x=None, y=None, z=0.0, rz=None):
        p = self.root.location
        kl(self.root, t, (p.x if x is None else x, p.y if y is None else y, z))
        if rz is not None:
            kr(self.root, t, (0, 0, rz))

    def hop(self, t, n=1, h=.45, dur=.5, x0=None, x1=None, y0=None, y1=None, rz=None):
        """n hops starting at t, optionally travelling from (x0,y0) to (x1,y1)."""
        p = self.root.location
        x0 = p.x if x0 is None else x0; y0 = p.y if y0 is None else y0
        x1 = x0 if x1 is None else x1; y1 = y0 if y1 is None else y1
        for i in range(n):
            a, b = i / n, (i + 1) / n
            ts = t + i * dur
            self.at(ts, x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, 0, rz)
            self.at(ts + dur * .5, x0 + (x1 - x0) * (a + b) / 2, y0 + (y1 - y0) * (a + b) / 2, h, rz)
            self.at(ts + dur, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b, 0, rz)
            ks(self.rig, ts, (1, 1, 1)); ks(self.rig, ts + .06, (1.12, 1.12, .82)); ks(self.rig, ts + .16, (.92, .92, 1.1))
            ks(self.rig, ts + dur * .9, (1, 1, 1)); ks(self.rig, ts + dur + .06, (1.1, 1.1, .85)); ks(self.rig, ts + dur + .16, (1, 1, 1))
        return t + n * dur

    def flap(self, t, dur=1.0, speed=.12, amp=55):
        k, i = t, 0
        while k < t + dur:
            for j, w in enumerate(self.wings):
                sx = -1 if j == 0 else 1
                kr(w, k, (0, sx * (amp if i % 2 else 0), 0))
            k += speed; i += 1
        for j, w in enumerate(self.wings):
            kr(w, k, (0, 0, 0))

    def look(self, t, tilt=0, turn=0, roll=0):
        kr(self.head, t, (tilt, roll, turn))

    def lean(self, t, x=0, y=0):
        kr(self.rig, t, (x, y, 0))

    def squash(self, t, sz):
        ks(self.rig, t, (1 / max(.4, sz) ** .5, 1 / max(.4, sz) ** .5, sz))

    def shiver(self, t, dur=1.0):
        k, i = t, 0
        while k < t + dur:
            kr(self.rig, k, (0, 6 if i % 2 else -6, 0)); k += .06; i += 1
        kr(self.rig, k, (0, 0, 0))

    def appear(self, t, s=None):
        show(self.root, t, s=s or self.s)

def heart(loc, t0, t1=None, s=.35, col=(1, .2, .4)):
    e = empty(loc)
    sphere((-.32, 0, .18), (.38, .3, .38), col, e, rough=.3, emit=.2)
    sphere((.32, 0, .18), (.38, .3, .38), col, e, rough=.3, emit=.2)
    c = cone((0, 0, -.25), .55, 0, .8, col, rot=(math.radians(180), 0, 0), parent=e, verts=4)
    c.rotation_euler = (math.radians(180), 0, math.radians(45)); c.scale = (1, .55, 1)
    show(e, t0, t1, s=s)
    for k in range(int(((t1 or t0 + 3) - t0) / .4)):
        kl(e, t0 + k * .4, (loc[0], loc[1], loc[2] + .12 * (k % 2)))
    return e

def tear(loc, t0):
    d = empty(loc); sphere((0, 0, 0), (.06, .06, .09), (.3, .6, 1), d, rough=.1)
    show(d, t0, s=1, pop=.15)
    kl(d, t0 + .2, loc); kl(d, t0 + .9, (loc[0], loc[1], .05)); ks(d, t0 + .9, 1); ks(d, t0 + 1.0, 0)

def dizzy(parent_loc, t0, t1):
    e = empty(parent_loc)
    for k in range(3):
        a = k * 2 * math.pi / 3
        st = sphere((.5 * math.cos(a), .5 * math.sin(a), 0), (.09, .09, .09), (1, .85, .1), e, seg=10, emit=1)
    show(e, t0, t1, s=1)
    kr(e, t0, (0, 0, 0)); kr(e, t1, (0, 0, 360 * (t1 - t0) * 1.2))
    for fc in (e.animation_data.action.fcurves if e.animation_data else []):
        if fc.data_path == "rotation_euler":
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    return e

def egg(loc, col, r=.5, cut=.6):
    hh = 2.6 * r; cz = cut * hh; parts = []
    for keep_bottom in (True, False):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=r)
        for v in bm.verts:
            zn = v.co.z / r; k = 1 - .16 * zn
            v.co.x *= k; v.co.y *= k; v.co.z = v.co.z * 1.3 + r * 1.3
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cz), plane_no=(0, 0, 1),
                               clear_outer=keep_bottom, clear_inner=not keep_bottom)
        for v in bm.verts:
            if abs(v.co.z - cz) < 1e-4:
                ang = math.atan2(v.co.y, v.co.x)
                v.co.z += .07 * (1 if int((ang + math.pi) / (2 * math.pi) * 16) % 2 else -1)
            if not keep_bottom: v.co.z -= cz
        me = bpy.data.meshes.new("egg"); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new("egg", me); sc.collection.objects.link(o)
        o.location = (loc[0], loc[1], 0 if keep_bottom else cz)
        so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .03
        assign(o, mat(col, .25)); parts.append(o)
    return parts

def hatch(bot, top, t, chick):
    """Wobble from t, crack at t+1.0, chick pops at t+1.0."""
    for k, a in enumerate([0, 12, -12, 14, -14, 0]):
        for o in (bot, top): kr(o, t + k * .17, (0, a, 0))
    x, y, tz = top.location.x, top.location.y, top.location.z
    kl(top, t + 1.0, (x, y, tz)); kl(top, t + 1.6, (x + 1.2, y, tz + 2.8))
    kr(top, t + 1.0, (0, 0, 0)); kr(top, t + 1.6, (200, 90, 0))
    ks(top, t + 1.45, 1); ks(top, t + 1.75, 0)
    ks(bot, t + 2.0, 1); ks(bot, t + 2.4, (.6, .6, .3))
    chick.appear(t + 1.0)
    for k in range(5): sfx(t + .05 + k * .17, "crack")
    sfx(t + 1.0, "boing"); sfx(t + 1.35, "cheep")

def balloon(loc, col):
    e = empty(loc)
    sphere((0, 0, 0), (.45, .45, .55), col, e, rough=.2)
    cone((0, 0, -.58), .08, 0, .12, col, rot=(math.radians(180), 0, 0), parent=e)
    bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=1.6, location=(0, 0, -1.4)); s = bpy.context.object
    assign(s, mat((.3, .3, .3))); s.parent = e
    return e

def finish(end_s, title):
    sc.frame_start, sc.frame_end = 1, F(end_s)
    for a in bpy.data.actions:
        for fc in a.fcurves:
            for kp in fc.keyframe_points:
                if kp.interpolation != "LINEAR":
                    kp.interpolation = "BEZIER"; kp.easing = "AUTO"
    CUES["duration"] = end_s; CUES["title"] = title
    json.dump(CUES, open(os.path.join(OUT, "cues.json"), "w"), indent=1)
    sc.render.image_settings.file_format = "PNG"
    if STILL:
        sc.frame_set(STILL); sc.render.filepath = os.path.join(OUT, f"still_{STILL:04d}.png")
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_step = STEP; sc.render.use_overwrite = False; sc.render.filepath = os.path.join(OUT, "f_")
        bpy.ops.render.render(animation=True)

# ================================================================== EPISODES
def ep_lonely():
    set_meadow(); camera()
    mood(0, "happy")
    pip = Chick((-1.3, 0, 0), col=(1, .86, .3), bow=(.3, .6, 1))
    gang = [Chick((1.0 + i * .9, .8 + (i % 2) * .4, 0)) for i in range(3)]
    for i, g in enumerate(gang):
        g.hop(.2 + i * .1, n=4, h=.35, dur=.55)
    pip.look(0, turn=-30); pip.look(2.2, turn=-30); pip.look(2.5, turn=0)
    pip.hop(2.5, n=3, dur=.5, x1=-.2)
    for i, g in enumerate(gang):                                   # they hop away
        x = g.root.location.x
        g.hop(3.2 + i * .1, n=4, dur=.45, x0=x, x1=x + 6, rz=-90)
    mood(5.2, "sad")
    pip.at(5.0); pip.lean(5.2, 0); pip.lean(5.8, 18); pip.look(5.8, tilt=15)
    tear((-.05, -.4, .95), 6.4); tear((.1, -.4, .95), 7.6)
    sfx(5.4, "sad")
    b, t = egg((-3.6, -.1), (.75, .5, 1))                          # a little egg rolls in
    for o in (b, t):
        z = o.location.z
        kl(o, 0, (-3.6, -.1, z)); kl(o, 8.6, (-3.6, -.1, z)); kl(o, 10.0, (-1.3, -.1, z))
        kr(o, 8.6, (0, 0, 0)); kr(o, 10.0, (0, 360, 0))
    sfx(8.8, "roll")
    pip.look(10.2, turn=-60, tilt=5); pip.lean(10.2, 0)
    baby = Chick((-1.3, -.1, 0), col=(1, .75, .8), s=.45)
    mood(11.0, "happy")
    hatch(b, t, 11.0, baby)
    pip.hop(13.0, n=1, x0=-.2, x1=-.4); pip.look(13.5, turn=-80)
    baby.hop(13.8, n=1, x0=-1.3, x1=-1.0)
    pip.look(14.4, turn=-30); baby.look(14.4, turn=30)
    for k in range(4):
        pip.hop(15 + k * .6, n=1, dur=.6, x0=-.4, x1=-.4); baby.hop(15.1 + k * .6, n=1, dur=.6, x0=-1.0, x1=-1.0)
    heart((-.7, -.2, 2.0), 15.0, 22.0, s=.35); sfx(15.0, "sparkle")
    pip.flap(15.0, 2.0); baby.flap(15.0, 2.0)
    tx = text("BEST\nFRIENDS!", (0, 2.2, 3.55), .85, (1, .3, .55)); show(tx, 17.6); sfx(17.6, "ding")
    finish(22.5, "lonely")

def ep_fly():
    set_meadow(); camera(tgt=(0, .6, 1.3))
    mood(0, "happy")
    pip = Chick((0, 0, 0))
    pip.look(0, tilt=-20); pip.look(1.0, tilt=-25)
    pip.flap(1.2, 1.6, speed=.08); sfx(1.2, "flap")
    pip.hop(1.4, n=2, h=.3, dur=.6)
    pip.lean(2.6, 0); pip.lean(2.9, 80); pip.squash(2.9, .8); sfx(2.95, "thud")      # flops forward
    pip.lean(3.8, 80); pip.lean(4.2, 0); pip.squash(4.2, 1)
    box = empty((1.3, .4, 0)); cube((0, 0, .45), (.5, .5, .45), (.75, .5, .3), box)
    show(box, 4.0, s=1); sfx(4.0, "pop")
    pip.hop(4.6, n=1, h=1.4, dur=.7, x0=0, x1=1.3, y1=.4)                            # jump on crate
    pip.at(5.3, 1.3, .4, .9); pip.at(5.9, 1.3, .4, .9)
    pip.flap(5.9, 1.2, speed=.07); sfx(5.9, "flap")
    pip.at(6.3, .9, .2, 1.7); pip.at(7.0, .4, 0, 0); sfx(7.0, "thud")                 # falls
    pip.squash(7.0, 1); pip.squash(7.05, .5); pip.squash(7.6, .5); pip.squash(7.9, 1)
    dizzy((.4, -.2, 1.35), 7.2, 9.4); sfx(7.2, "dizzy")
    mood(7.2, "sad")
    bl = balloon((-.6, -.3, 8), (1, .15, .2))
    kl(bl, 0, (-.6, -.3, 8)); kl(bl, 9.0, (-.6, -.3, 8)); kl(bl, 10.8, (.25, -.15, 2.6))
    pip.look(9.6, tilt=-25, turn=20); sfx(9.0, "whoosh")
    mood(10.8, "happy")
    pip.hop(11.0, n=1, h=.3)
    for k, (t, z) in enumerate([(11.6, .3), (13, 1.5), (14.5, 3.2), (16.5, 5.2), (19, 6.8)]):   # floats up
        pip.at(t, .4 + .2 * math.sin(k), 0, z)
        kl(bl, t, (.25 + .2 * math.sin(k), -.15, z + 2.6))
    pip.flap(11.6, 8, speed=.18, amp=40)
    kl(TGT, 0, (0, .6, 1.3)); kl(TGT, 11.6, (0, .6, 1.3)); kl(TGT, 19, (0, .6, 6.6))
    kl(CAM, 0, (0, -5.6, 1.8)); kl(CAM, 11.6, (0, -5.6, 1.8)); kl(CAM, 19, (0, -6.4, 6.4))
    sfx(12, "sparkle")
    tx = text("I CAN\nFLY!", (-.2, 2.2, 5.0), .9, (1, .3, .55)); show(tx, 15.0); sfx(15.0, "ding")
    finish(20.5, "fly")

def ep_shell():
    set_meadow(); camera(loc=(0, -5.4, 2.4), tgt=(0, .3, 1.0))
    mood(0, "happy")
    cols = [(1, .3, .35), (.3, .6, 1), (.3, .85, .4)]
    xs = [-1.5, 0, 1.5]
    cups = [cone((x, 0, .75), .75, .45, 1.5, c) for x, c in zip(xs, cols)]
    pip = Chick((0, 0, 0), s=.5)
    tx = text("WATCH\nPIP!", (0, 2.2, 3.4), .8, (1, .3, .55)); show(tx, .2, 2.4)
    for c, x in zip(cups, xs): kl(c, 0, (x, 0, .75))
    kl(cups[1], .4, (0, 0, .75)); kl(cups[1], .9, (0, 0, 2.6)); sfx(.5, "whoosh")
    pip.hop(1.0, n=2, h=.3, dur=.5); pip.flap(1.0, 1.0)
    kl(cups[1], 2.2, (0, 0, 2.6)); kl(cups[1], 2.6, (0, 0, .75)); sfx(2.6, "thud")
    pos = [0, 1, 2]          # pos[cup] = slot index
    swaps = [(0, 1), (1, 2), (0, 2), (0, 1), (1, 2), (0, 1), (0, 2)]
    t = 3.0
    pip_cup = 1
    pip.at(2.6, 0, 0, 0)
    for a, b in swaps:
        ca = pos.index(a); cb = pos.index(b)
        for c, frm, to, dy in [(ca, a, b, -.9), (cb, b, a, .9)]:
            kl(cups[c], t, (xs[frm], 0, .75)); kl(cups[c], t + .3, ((xs[frm] + xs[to]) / 2, dy, .75)); kl(cups[c], t + .6, (xs[to], 0, .75))
            if c == pip_cup:
                pip.at(t, xs[frm], 0, 0); pip.at(t + .3, (xs[frm] + xs[to]) / 2, dy, 0); pip.at(t + .6, xs[to], 0, 0)
        pos[ca], pos[cb] = b, a
        sfx(t, "swish")
        t += .7
    final_slot = pos[pip_cup]
    mood(t, "tense")
    q = text("WHERE IS\nPIP?", (0, 2.2, 3.4), .8, (.2, .5, 1)); show(q, t + .1, t + 3.4); sfx(t + .1, "ding")
    for k, n in enumerate("321"):
        d = text(n, (0, 2.2, 2.0), .9, (1, .55, 0)); show(d, t + .5 + k, t + 1.4 + k); sfx(t + .5 + k, "tick")
    t += 3.6
    wrong = [s for s in range(3) if s != final_slot]
    for s in wrong:
        c = pos.index(s)
        kl(cups[c], t, (xs[s], 0, .75)); kl(cups[c], t + .3, (xs[s], 0, 1.9)); sfx(t, "whoosh")
        t += .8
    c = pos.index(final_slot)
    mood(t, "happy")
    kl(cups[c], t, (xs[final_slot], 0, .75)); kl(cups[c], t + .3, (xs[final_slot], 0, 1.9)); sfx(t + .1, "boing")
    pip.hop(t + .3, n=4, h=.4, dur=.5); pip.flap(t + .3, 2); sfx(t + .4, "cheep")
    a = text("DID YOU\nFIND PIP?", (0, 2.2, 3.75), .75, (1, .3, .55)); show(a, t + .6); sfx(t + .6, "sparkle")
    finish(t + 3.6, "shell")

def ep_snow():
    set_snow(); camera()
    mood(0, "calm")
    random.seed(4)
    END = 24.0
    for i in range(60):                                          # falling snow
        x, y = random.uniform(-3, 3), random.uniform(-2.5, 3)
        f = sphere((x, y, 7), (.05, .05, .05), WHT, seg=8, emit=.4)
        dur = random.uniform(5, 8); st = -random.uniform(0, dur)
        while st < END:
            kl(f, st, (x, y, 7)); kl(f, st + dur, (x + .3, y, -.1)); st += dur + 1 / FPS
        for fc in f.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    pip = Chick((-1.2, -.2, 0))
    pip.look(0, tilt=-25); pip.look(1.5, tilt=-25, turn=20); pip.look(2.4, 0)
    pip.shiver(2.4, 1.2); sfx(2.4, "brr")
    # roll a growing snowball
    sb = sphere((-.6, -.2, .2), (1, 1, 1), (.95, .97, 1), rough=.8)
    ks(sb, 0, 0); ks(sb, 3.8, 0); ks(sb, 4.1, .25)
    kl(sb, 4.1, (-.6, -.2, .25)); ks(sb, 6.5, .55); kl(sb, 6.5, (.8, .3, .55)); kr(sb, 4.1, (0, 0, 0)); kr(sb, 6.5, (0, 400, 0))
    pip.hop(4.1, n=4, dur=.6, x0=-1.2, x1=.0, y1=.1); sfx(4.1, "roll")
    mid = sphere((.8, .3, 1.35), (1, 1, 1), (.95, .97, 1), rough=.8); show(mid, 7.2, s=.4); sfx(7.2, "pop")
    kl(mid, 7.0, (.8, .3, 3.5)); kl(mid, 7.5, (.8, .3, 1.38))
    hd = sphere((.8, .3, 1.95), (1, 1, 1), (.95, .97, 1), rough=.8); show(hd, 8.4, s=.3); sfx(8.4, "pop")
    kl(hd, 8.2, (.8, .3, 4)); kl(hd, 8.7, (.8, .3, 1.98))
    face = empty((.8, .3, 1.98))
    for sx in (-1, 1): sphere((sx * .1, -.27, .06), (.04, .03, .04), BLK, face, seg=10)
    cone((0, -.38, -.02), .05, 0, .3, ORA, rot=(math.radians(90), 0, 0), parent=face)
    for k in range(3): sphere((0, -.39, -.45 - .17 * k), (.04, .03, .04), BLK, face, seg=8)
    show(face, 9.3, s=1); sfx(9.3, "sparkle")
    hat = cone((.8, .3, 2.45), .28, .26, .35, (.85, .05, .1)); show(hat, 10.2, s=1)
    kl(hat, 10.2, (.8, .3, 4)); kl(hat, 10.7, (.8, .3, 2.42)); sfx(10.7, "boing")
    for sx in (-1, 1):
        arm = cone((.8 + sx * .45, .3, 1.5), .03, .015, .7, (.35, .2, .1), rot=(0, sx * math.radians(60), 0)); show(arm, 11.2, s=1)
    mood(11.5, "happy")
    pip.look(11.5, turn=-30); pip.hop(12, n=2, dur=.6)
    pip.hop(13.5, n=2, dur=.5, x0=0, x1=.35, y1=.0)                   # snuggle up to the snowman
    pip.flap(14.6, 1.5); heart((-.45, -.5, 1.9), 15.0, END, s=.3); sfx(15, "sparkle")
    kr(hd, 15.5, (0, 0, 0)); kr(hd, 16, (0, -10, 0)); kr(hd, 16.5, (0, 10, 0)); kr(hd, 17, (0, 0, 0))
    tx = text("SNOW\nFRIEND!", (0, 2.2, 3.55), .85, (.2, .45, 1)); show(tx, 17.5); sfx(17.5, "ding")
    pip.hop(18.5, n=6, h=.3, dur=.6)
    finish(END - .5, "snow")

def ep_gift():
    set_snow(); camera()
    mood(0, "calm")
    # little decorated tree
    tr = (1.7, 1.6)
    for k, (r, z) in enumerate([(1.0, 1.0), (.8, 1.7), (.55, 2.3)]):
        cone((tr[0], tr[1], z), r, 0, 1.2, (.05, .45, .2))
    random.seed(2)
    for k in range(14):
        a = random.uniform(0, 6.28); z = random.uniform(.7, 2.5); r = (2.9 - z) * .37
        sphere((tr[0] + r * math.cos(a), tr[1] + r * math.sin(a), z), (.08, .08, .08), random.choice([(1, .1, .1), (1, .8, 0), (.2, .5, 1)]), seg=10, rough=.1, emit=.6)
    star = empty((tr[0], tr[1], 3.0)); sphere((0, 0, 0), (.18, .06, .18), (1, .85, .1), star, seg=12, emit=3)
    pip = Chick((-1.2, -.3, 0))
    pip.hop(.4, n=3, h=.3, dur=.5)
    box = empty((0, -.3, 0))
    cube((0, 0, .4), (.45, .45, .4), (.85, .1, .15), box)
    cube((0, 0, .4), (.47, .08, .41), (1, .85, .1), box, bevel=.02); cube((0, 0, .4), (.08, .47, .41), (1, .85, .1), box, bevel=.02)
    lid = empty((0, 0, .82), box)
    cube((0, 0, 0), (.5, .5, .08), (.85, .1, .15), lid, bevel=.03)
    for sx in (-1, 1): sphere((sx * .15, 0, .16), (.18, .08, .12), (1, .85, .1), lid, seg=12)
    kl(box, 0, (0, -.3, 8)); kl(box, 2.0, (0, -.3, 8)); kl(box, 2.8, (0, -.3, 0)); kl(box, 3.0, (0, -.3, .3)); kl(box, 3.2, (0, -.3, 0))
    sfx(2.0, "whoosh"); sfx(2.8, "thud")
    pip.look(2.0, tilt=-25); pip.look(2.9, tilt=0, turn=-30)
    pip.hop(3.6, n=2, dur=.5, x0=-1.2, x1=-.75)
    for k in range(6): kr(box, 5.0 + k * .12, (0, 10 if k % 2 else -10, 0))     # shake it
    kr(box, 5.8, (0, 0, 0)); sfx(5.0, "rattle")
    pip.look(6.0, roll=15); pip.look(6.8, roll=-15); pip.look(7.4, 0)
    pip.flap(7.4, .8)
    mood(8.0, "happy")
    kl(lid, 8.0, (0, 0, .82)); kl(lid, 8.5, (-1.2, 0, 3)); kr(lid, 8.0, (0, 0, 0)); kr(lid, 8.6, (180, 0, 90)); ks(lid, 8.5, 1); ks(lid, 8.8, 0)
    sfx(8.0, "boing")
    random.seed(7)
    for k in range(40):                                                    # confetti burst
        c = sphere((0, -.3, .8), (.05, .05, .05), random.choice([(1, .2, .3), (1, .85, .1), (.2, .6, 1), (.3, .9, .4), (.8, .4, 1)]), seg=6, emit=.5)
        a = random.uniform(0, 6.28); v = random.uniform(.6, 1.6)
        ks(c, 0, 0); ks(c, 8.0, 0); ks(c, 8.05, .05)
        kl(c, 8.0, (0, -.3, .8)); kl(c, 8.6, (v * math.cos(a), -.3 + v * .5 * math.sin(a), 2.4 + random.uniform(0, .8)))
        kl(c, 10.0, (v * 1.4 * math.cos(a), -.3 + v * .7 * math.sin(a), 0)); ks(c, 10.0, .05); ks(c, 10.3, 0)
    sfx(8.05, "sparkle")
    baby = Chick((0, -.3, .75), col=(1, .88, .35), s=.42, hat=True)
    baby.appear(8.1); baby.at(8.1, 0, -.3, .75); baby.at(8.6, 0, -.3, 1.4); baby.at(9.0, 0, -.3, .82); sfx(8.4, "cheep")
    baby.flap(9.0, 1.2)
    pip.squash(8.0, 1); pip.lean(8.1, -15); pip.lean(8.8, 0)                 # surprised lean back
    pip.hop(9.5, n=2, dur=.5, x0=-.75, x1=-.6)
    baby.at(10.6, 0, -.3, .82); baby.at(11.0, -.2, -.35, 1.2); baby.at(11.4, -.3, -.4, 0)
    heart((-.45, -.5, 1.9), 11.6, 20.5, s=.32); sfx(11.6, "sparkle")
    ks(star, 0, 1); ks(star, 11.6, 1); ks(star, 12.0, 1.8); ks(star, 12.4, 1.2)
    mood(11.6, "jingle")
    for k in range(6):
        pip.hop(12.2 + k * .6, n=1, dur=.6, x0=-.6, x1=-.6); baby.hop(12.5 + k * .6, n=1, dur=.6, x0=-.3, x1=-.3, y0=-.4, y1=-.4)
    tx = text("MERRY\nCHRISTMAS!", (0, 2.2, 4.0), .72, (.9, .1, .2)); show(tx, 13.0); sfx(13.0, "ding")
    finish(20.5, "gift")

def ep_ball():
    set_meadow(); camera()
    mood(0, "happy")
    pip = Chick((-1.4, -.2, 0))
    ball = empty((.2, -.3, .4))
    sphere((0, 0, 0), (.4, .4, .4), (1, .25, .3), ball, rough=.2)
    for k in range(6):
        a = k * math.pi / 3
        sphere((.4 * math.cos(a) * .97, .4 * math.sin(a) * .97, 0), (.09, .09, .09), WHT, ball, seg=10, rough=.2)
    sphere((0, 0, .39), (.1, .1, .03), WHT, ball, seg=10); sphere((0, 0, -.39), (.1, .1, .03), WHT, ball, seg=10)
    pip.look(0, turn=-40); pip.look(1.0, turn=-40); pip.look(1.3, 0)
    pip.hop(1.3, n=3, dur=.45, x0=-1.4, x1=-.35)
    pip.lean(2.65, 0); pip.lean(2.8, -25); pip.lean(3.0, 10); pip.lean(3.3, 0)
    kl(ball, 0, (.2, -.3, .4)); kl(ball, 2.85, (.2, -.3, .4)); kl(ball, 3.8, (1.2, 1.5, 9)); sfx(2.85, "kick"); sfx(2.9, "whoosh")
    kr(ball, 2.85, (0, 0, 0)); kr(ball, 3.8, (500, 200, 0))
    pip.look(3.1, tilt=-30); pip.look(4.0, tilt=-35, turn=10); pip.look(5.0, tilt=-35, turn=-10); pip.look(6.0, tilt=-35)
    mood(4.0, "tense")
    q = text("?", (-.35, -.1, 2.4), .7, (1, .55, 0)); show(q, 4.4, 7.0); sfx(4.4, "ding")
    pip.at(6.4, -.35, -.2, 0); pip.at(7.6, -.35, -.2, 0)
    kl(ball, 6.5, (1.2, 1.5, 9)); kl(ball, 6.6, (-.35, -.2, 9)); kl(ball, 7.6, (-.35, -.2, 1.25)); sfx(7.2, "fall")
    sfx(7.6, "boing")
    pip.squash(7.55, 1); pip.squash(7.65, .45); pip.squash(8.6, .45); pip.squash(8.9, 1.15); pip.squash(9.1, 1)
    kl(ball, 8.3, (-.1, -.2, 2.4)); kl(ball, 9.0, (.6, -.2, .4)); kl(ball, 9.4, (1.0, -.2, 1.0)); kl(ball, 9.8, (1.4, -.2, .4))
    kl(ball, 11, (3.8, .3, .4)); kr(ball, 8.3, (0, 0, 0)); kr(ball, 11, (0, 720, 0)); sfx(9.0, "boing")
    dizzy((-.35, -.3, 1.45), 8.0, 10.4); sfx(8.0, "dizzy")
    mood(8.0, "silly")
    pip.look(10.4, 0, turn=-90)
    o = text("OOPS!", (0, 2.2, 3.55), 1.0, (1, .3, .55)); show(o, 9.0, 11.6); sfx(9.0, "ding")
    pip.hop(11.0, n=5, dur=.45, x0=-.35, x1=2.6, rz=-70)
    kl(ball, 13.2, (3.8, .3, .4)); kl(ball, 14.0, (.8, .0, .4)); kr(ball, 14.0, (0, 360, 0)); sfx(13.4, "roll")
    pip.at(13.3, 2.6, -.2, 0, -70); pip.at(13.6, 2.6, -.2, 0, 90)
    pip.hop(14.2, n=4, dur=.45, x0=2.6, x1=.2, rz=60); pip.at(16.1, .2, -.2, 0, 0)
    mood(14.0, "happy")
    pip.flap(16.2, 1.2); sfx(16.2, "cheep")
    t2 = text("PLAY\nAGAIN?", (0, 2.2, 3.55), .85, (.2, .5, 1)); show(t2, 16.6); sfx(16.6, "sparkle")
    finish(19.5, "ball")

{"lonely": ep_lonely, "fly": ep_fly, "shell": ep_shell, "snow": ep_snow, "gift": ep_gift, "ball": ep_ball}[EP]()
