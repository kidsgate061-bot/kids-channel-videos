"""Small But Brave: Tiko the hedgehog. Original long-form 3D episodes (16:9), Blender Cycles CPU.

Run:  blender -b -P tools/tiko3d.py -- EPISODE OUT_DIR [RES_PCT=40] [FRAME=0] [STEP=2]
  EPISODE: cast | storm | bear | city
Recurring cast (same in every episode):
  TIKO  tiny brave hedgehog, red scarf
  BO    big gentle bear, blue cap, Tiko's best friend
  SNAP  sneaky orange fox, green eyes, the rival
Everything is built from primitives in this file: fully original.
"""
import bpy, math, sys, os, json, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EP = argv[0] if argv else "cast"
OUT = argv[1] if len(argv) > 1 else "/tmp/tiko"
RES = int(argv[2]) if len(argv) > 2 else 40
STILL = int(argv[3]) if len(argv) > 3 else 0
STEP = int(argv[4]) if len(argv) > 4 else 2
os.makedirs(OUT, exist_ok=True)
FPS = 24
F = lambda s: int(round(s * FPS)) + 1
CUES = {"moods": [], "sfx": [], "lines": []}
def sfx(t, kind): CUES["sfx"].append([round(t, 3), kind])
def mood(t, m): CUES["moods"].append([round(t, 3), m])
def say(t, who, line): CUES["lines"].append([round(t, 3), who, line])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = RES
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = int(os.environ.get("SAMPLES", 12)); sc.cycles.adaptive_threshold = .08; sc.cycles.use_denoising = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"

# ------------------------------------------------------------------ basics
_mats = {}
def mat(col, rough=.45, emit=0.0, alpha=1.0):
    k = (tuple(round(c, 3) for c in col), rough, emit, alpha)
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new(str(k)); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha; m.blend_method = "BLEND"
    _mats[k] = m; return m

def assign(o, m): o.data.materials.clear(); o.data.materials.append(m)
def sphere(loc, scale, col, parent=None, seg=24, rough=.45, emit=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(6, seg // 2), location=loc)
    o = bpy.context.object; o.scale = scale
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat(col, rough, emit))
    if parent: o.parent = parent
    return o
def cone(loc, r1, r2, depth, col, rot=(0, 0, 0), parent=None, verts=16, rough=.5):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat(col, rough))
    if parent: o.parent = parent
    return o
def cyl(loc, r, depth, col, rot=(0, 0, 0), parent=None, verts=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; assign(o, mat(col, .6))
    if parent: o.parent = parent
    return o
def cube(loc, scale, col, parent=None, bevel=.05, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = scale
    if bevel:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 2
    assign(o, mat(col, .6))
    if parent: o.parent = parent
    return o
def empty(loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new("e", None); sc.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e
def text(body, loc, size, col, rot=(90, 0, 0), emit=.6):
    bpy.ops.object.text_add(location=loc); t = bpy.context.object
    t.data.body = body; t.data.size = size; t.data.extrude = .08; t.data.bevel_depth = .02
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    t.rotation_euler = [math.radians(a) for a in rot]
    assign(t, mat(col, .3, emit=emit)); return t

def kl(o, t, loc): o.location = loc; o.keyframe_insert("location", frame=F(t))
def kr(o, t, rot): o.rotation_euler = [math.radians(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=F(t))
def ks(o, t, s): o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert("scale", frame=F(t))
def show(o, t0, t1=None, s=1.0, pop=.25):
    ks(o, 0, 0); ks(o, t0, 0); ks(o, t0 + pop * .6, s * 1.2); ks(o, t0 + pop, s)
    if t1 is not None: ks(o, t1, s); ks(o, t1 + .15, 0)

# ------------------------------------------------------------------ cast
BLK = (.02, .02, .02); WHT = (1, 1, 1)
class Toon:
    """Shared rig: root (position/heading) > rig (squash/lean) > body parts; head and limbs on pivots."""
    def __init__(self, loc, s):
        self.root = empty(loc); self.rig = empty((0, 0, 0), self.root); self.s = s
        self.root.scale = (s, s, s); self.arms = []; self.legs = []
    def eyes(self, h, x, y, z, r, iris=BLK, lid=None):
        self.pupils = []
        for sx in (-1, 1):
            sphere((sx * x, y, z), (r, r * .7, r * 1.15), WHT, h, seg=20, rough=.15)
            p = empty((sx * x, y - r * .55, z), h)
            sphere((0, 0, 0), (r * .62, r * .35, r * .72), iris, p, seg=16, rough=.1)
            sphere((r * .2, -r * .3, r * .3), (r * .2, r * .1, r * .22), WHT, p, seg=8, emit=1.5)
            self.pupils.append(p)
            if lid:
                sphere((sx * x, y + .01, z + r * .55), (r * 1.08, r * .8, r * .55), lid, h, seg=16)
    def at(self, t, x=None, y=None, z=None, rz=None):
        p = self.root.location
        kl(self.root, t, (p.x if x is None else x, p.y if y is None else y, p.z if z is None else z))
        if rz is not None: kr(self.root, t, (0, 0, rz))
    def walk(self, t, x1, y1, dur, rz=None, bounce=.08, steps_per_s=4, z1=None):
        p = Vector(self.root.location); n = max(1, int(dur * steps_per_s)); z1 = p.z if z1 is None else z1
        if rz is None and (abs(x1 - p.x) + abs(y1 - p.y)) > .05:
            rz = math.degrees(math.atan2(x1 - p.x, -(y1 - p.y)))
            kr(self.root, t - .2, tuple(math.degrees(v) for v in self.root.rotation_euler))
        for i in range(n + 1):
            a = i / n; ts = t + dur * a
            self.at(ts, p.x + (x1 - p.x) * a, p.y + (y1 - p.y) * a, p.z + (z1 - p.z) * a + (bounce if i % 2 else 0), rz)
            for j, L in enumerate(self.legs):
                kr(L, ts, (25 if (i + j) % 2 else -25, 0, 0))
            for j, A in enumerate(self.arms):
                kr(A, ts, (-30 if (i + j) % 2 else 30, 0, A["side"] * 10))
        for L in self.legs: kr(L, t + dur + .1, (0, 0, 0))
        for A in self.arms: kr(A, t + dur + .1, (0, 0, A["side"] * 10))
        return t + dur
    def hop(self, t, h=.6, dur=.5, x1=None, y1=None):
        p = Vector(self.root.location); x1 = p.x if x1 is None else x1; y1 = p.y if y1 is None else y1
        ks(self.rig, t, 1); ks(self.rig, t + .08, (1.15, 1.15, .8))
        self.at(t + .08, p.x, p.y, p.z); self.at(t + .08 + dur / 2, (p.x + x1) / 2, (p.y + y1) / 2, p.z + h)
        ks(self.rig, t + .2, (.9, .9, 1.12)); self.at(t + .08 + dur, x1, y1, p.z)
        ks(self.rig, t + .08 + dur, 1); ks(self.rig, t + .14 + dur, (1.12, 1.12, .85)); ks(self.rig, t + .3 + dur, 1)
        return t + .3 + dur
    def look(self, t, tilt=0, turn=0, roll=0): kr(self.head, t, (tilt, roll, turn))
    def eyes_to(self, t, dx=0, dz=0):
        for p in self.pupils: kl(p, t, (p.location.x * 0 + p["x0"] + dx, p.location.y, p["z0"] + dz))
    def lean(self, t, x=0, y=0): kr(self.rig, t, (x, y, 0))
    def squash(self, t, sz): ks(self.rig, t, (1 / sz ** .5, 1 / sz ** .5, sz))
    def shake(self, t, dur=1.0, amp=6):
        k, i = t, 0
        while k < t + dur: kr(self.rig, k, (0, amp if i % 2 else -amp, 0)); k += .06; i += 1
        kr(self.rig, k, (0, 0, 0))
    def wave(self, t, arm=1, n=3):
        A = self.arms[arm]
        for i in range(n * 2 + 1): kr(A, t + i * .18, (0, 0, A["side"] * (150 if i % 2 else 120)))
        kr(A, t + n * .36 + .4, (0, 0, A["side"] * 10))
    def arms_up(self, t, up=True):
        for A in self.arms: kr(A, t, (0, 0, A["side"] * (150 if up else 10)))
    def limb(self, parent, loc, side, kind="arm"):
        piv = empty(loc, parent); piv["side"] = side
        (self.arms if kind == "arm" else self.legs).append(piv); return piv
    def mouth(self, h, loc, w):
        self.mo = sphere(loc, (w, w * .4, w * .3), (.25, .04, .04), h, seg=12, rough=.4)
        self.mo_s = (w, w * .4, w * .3)
    def talk(self, t0, t1):
        w, d, z = self.mo_s; k = t0; i = 0
        while k < t1 - .1:
            ks(self.mo, k, (w, d, z * (3.2 if i % 2 else 1))); k += .13 + .04 * (i % 3); i += 1
        ks(self.mo, t1, (w, d, z))
    def _store_pupils(self):
        for p in self.pupils: p["x0"] = p.location.x; p["z0"] = p.location.z

class Tiko(Toon):
    BODY = (.40, .23, .11); SPIKE = (.26, .14, .06); FACE = (.98, .86, .66); SCARF = (.9, .1, .12)
    def __init__(self, loc=(0, 0, 0), s=1.0):
        super().__init__(loc, s); r = self.rig
        sphere((0, 0, .48), (.5, .46, .48), self.BODY, r)                       # brown body
        sphere((0, -.2, .44), (.33, .3, .34), self.FACE, r)                     # cream belly patch
        def spikes(parent, center, rad, n_rings, ymin, length, base):
            for ring in range(n_rings):
                el = math.radians(-10 + ring * (95 / max(1, n_rings - 1)))
                n = max(3, int(12 * math.cos(el)) + 2)
                for k in range(n):
                    az = math.radians(-180 + (k + .5 * (ring % 2)) * 360 / n)
                    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
                    if d.y < ymin: continue
                    c = cone(Vector(center) + d * (rad + length * .35), base, 0, length, self.SPIKE, parent=parent, verts=6, rough=.75)
                    c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        spikes(r, (0, .05, .5), .44, 4, -.15, .38, .09)
        self.head = empty((0, -.05, 1.05), r); h = self.head
        sphere((0, 0, 0), (.4, .38, .38), self.BODY, h)
        sphere((0, -.17, -.04), (.33, .26, .3), self.FACE, h)                   # cream face mask
        spikes(h, (0, .04, .06), .32, 4, -.05, .34, .085)
        sphere((0, -.38, -.08), (.16, .18, .12), self.FACE, h)                  # snout
        sphere((0, -.55, -.04), (.065, .05, .055), BLK, h, seg=12, rough=.15)   # nose
        for sx in (-1, 1):
            sphere((sx * .3, -.05, .26), (.1, .05, .1), self.FACE, h, seg=12)    # ears
            sphere((sx * .24, -.36, -.15), (.07, .03, .045), (1, .5, .55), h, seg=10)
        self.eyes(h, .14, -.34, .06, .105)
        self.mouth(h, (0, -.42, -.2), .07)
        self._store_pupils()
        sc_ = empty((0, -.02, .84), r)                                          # signature red scarf
        bpy.ops.mesh.primitive_torus_add(major_radius=.33, minor_radius=.08, location=(0, 0, 0))
        t = bpy.context.object; t.parent = sc_; assign(t, mat(self.SCARF, .8))
        self.scarf_tail = empty((.2, -.25, -.02), sc_)
        cube((0, -.02, -.18), (.08, .03, .2), self.SCARF, self.scarf_tail, bevel=.02)
        for sx in (-1, 1):
            a = self.limb(r, (sx * .42, -.1, .62), sx)
            sphere((sx * .05, 0, -.16), (.08, .08, .18), self.FACE, a, seg=12)
            L = self.limb(r, (sx * .2, -.08, .14), sx, "leg")
            sphere((0, -.1, -.1), (.12, .17, .07), self.FACE, L, seg=12)

class Bo(Toon):
    FUR = (.45, .27, .13); TAN = (.85, .68, .45); CAP = (.12, .35, .85); HAS_CAP = True; ANGRY = False
    def __init__(self, loc=(0, 0, 0), s=1.0):
        super().__init__(loc, s); r = self.rig
        sphere((0, 0, 1.15), (1.0, .85, 1.1), self.FUR, r)
        sphere((0, -.5, 1.05), (.7, .45, .8), self.TAN, r)                       # belly
        self.head = empty((0, -.1, 2.45), r); h = self.head
        sphere((0, 0, 0), (.68, .62, .6), self.FUR, h)
        sphere((0, -.52, -.14), (.3, .25, .22), self.TAN, h)                       # muzzle
        sphere((0, -.75, -.05), (.12, .08, .09), BLK, h, seg=12, rough=.15)
        for sx in (-1, 1):
            sphere((sx * .5, .05, .5), (.2, .1, .2), self.FUR, h, seg=14)
            sphere((sx * .5, -.03, .5), (.12, .05, .12), self.TAN, h, seg=12)
            sphere((sx * .38, -.48, -.2), (.1, .04, .06), (1, .5, .5), h, seg=10)
        self.eyes(h, .22, -.48, .12, .12)
        self.mouth(h, (0, -.64, -.32), .12)
        self._store_pupils()
        if self.HAS_CAP:
            self.cap = empty((0, 0, 0), h)
            sphere((0, .05, .42), (.58, .55, .28), self.CAP, self.cap)                     # cap dome
            cube((0, -.55, .4), (.4, .3, .03), self.CAP, self.cap, rot=(math.radians(-12), 0, 0))  # brim
        if self.ANGRY:
            for sx in (-1, 1):
                cube((sx * .22, -.58, .3), (.16, .04, .035), (.08, .04, .02), h, bevel=.01, rot=(0, math.radians(sx * 22), 0))
        for sx in (-1, 1):
            a = self.limb(r, (sx * .82, -.15, 1.8), sx)
            sphere((sx * .1, 0, -.42), (.24, .24, .52), self.FUR, a, seg=14)
            sphere((sx * .1, -.1, -.85), (.2, .18, .16), self.TAN, a, seg=12)
            L = self.limb(r, (sx * .45, -.1, .35), sx, "leg")
            sphere((0, -.1, -.15), (.3, .38, .2), self.FUR, L, seg=14)
            sphere((0, -.35, -.15), (.18, .05, .14), self.TAN, L, seg=10)

class Grumble(Bo):
    FUR = (.2, .12, .07); TAN = (.5, .38, .26); HAS_CAP = False; ANGRY = False

class Snap(Toon):
    ORA = (.95, .42, .06); CRM = (1, .95, .88); DARK = (.15, .08, .05); EYE = (.15, .7, .2)
    def __init__(self, loc=(0, 0, 0), s=1.0):
        super().__init__(loc, s); r = self.rig
        sphere((0, 0, .75), (.42, .36, .6), self.ORA, r)
        sphere((0, -.22, .72), (.26, .16, .42), self.CRM, r)
        self.head = empty((0, -.05, 1.5), r); h = self.head
        sphere((0, 0, 0), (.4, .36, .36), self.ORA, h)
        cone((0, -.42, -.07), .2, .03, .45, self.ORA, rot=(math.radians(90), 0, 0), parent=h)   # snout
        sphere((0, -.32, -.16), (.2, .25, .08), self.CRM, h)
        sphere((0, -.66, -.06), (.05, .04, .045), BLK, h, seg=10, rough=.15)
        for sx in (-1, 1):
            e = cone((sx * .22, .02, .42), .15, 0, .42, self.ORA, rot=(0, math.radians(sx * 14), 0), parent=h)
            cone((sx * .22, -.03, .42), .08, 0, .3, self.DARK, rot=(0, math.radians(sx * 14), 0), parent=h)
        self.eyes(h, .15, -.25, .08, .09, iris=self.EYE, lid=self.ORA)          # half-lidded sly eyes
        self.mouth(h, (0, -.5, -.21), .08)
        self._store_pupils()
        tail = empty((0, .3, .45), r); self.tail = tail
        t1 = sphere((0, .35, .15), (.22, .5, .22), self.ORA, tail); t1.rotation_euler = (math.radians(35), 0, 0)
        sphere((0, .72, .43), (.16, .22, .16), self.CRM, tail)
        for sx in (-1, 1):
            a = self.limb(r, (sx * .38, -.05, 1.0), sx)
            sphere((sx * .04, 0, -.22), (.07, .07, .26), self.ORA, a, seg=12)
            sphere((sx * .04, 0, -.48), (.07, .07, .07), self.DARK, a, seg=10)
            L = self.limb(r, (sx * .18, -.02, .3), sx, "leg")
            sphere((0, 0, -.12), (.08, .08, .2), self.ORA, L, seg=12)
            sphere((0, -.06, -.28), (.09, .13, .06), self.DARK, L, seg=10)
    def swish(self, t0, t1, amp=20):
        k = t0; i = 0
        while k < t1: kr(self.tail, k, (0, 0, amp if i % 2 else -amp)); k += .5; i += 1

exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])), "cast_v2.py")).read())

# ------------------------------------------------------------------ sets
def world(col, strength=1.0):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (*col, 1); bg.inputs["Strength"].default_value = strength
    return bg
def lights(sun=3.0, fill=300):
    s = bpy.data.lights.new("sun", "SUN"); s.energy = sun; s.angle = math.radians(10)
    so = bpy.data.objects.new("sun", s); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    f = bpy.data.lights.new("fill", "AREA"); f.energy = fill; f.size = 10
    fo = bpy.data.objects.new("fill", f); sc.collection.objects.link(fo); fo.visible_camera = False
    fo.location = (0, -10, 6); fo.rotation_euler = (math.radians(60), 0, 0)
    return s, f
def tree(x, y, s=1.0, leaf=(.16, .5, .14)):
    e = empty((x, y, 0)); cyl((0, 0, 1.2 * s), .22 * s, 2.4 * s, (.38, .22, .1), parent=e, verts=10)
    for dx, dz, r in [(0, 3.0, 1.3), (-.7, 2.5, .9), (.75, 2.6, 1.0), (0, 3.8, .9)]:
        sphere((dx * s, 0, dz * s), (r * s, r * s, r * s * .9), leaf, e, seg=14, rough=.85)
    return e
def forest(avoid=lambda x, y: False):
    bpy.ops.mesh.primitive_plane_add(size=120); g = bpy.context.object; assign(g, mat((.2, .55, .14), .85))
    random.seed(11)
    for i in range(40):
        x, y = random.uniform(-26, 26), random.uniform(4, 30)
        if avoid(x, y): continue
        tree(x, y, random.uniform(.8, 1.5), (.1 + random.random() * .1, .42 + random.random() * .15, .12))
    for i in range(30):
        x, y = random.uniform(-12, 12), random.uniform(-3, 10)
        if abs(x) < 4 and y < 5: continue
        sphere((x, y, .15), (.5, .5, .35), (.15, .48, .12), seg=10, rough=.9)
    for i in range(40):
        x, y = random.uniform(-9, 9), random.uniform(-4, 6)
        c = random.choice([(1, .35, .5), (1, .9, .2), (.7, .5, 1), (1, 1, 1)])
        sphere((x, y, .07), (.09, .09, .05), c, seg=8)
def tiko_house(x, y):
    e = empty((x, y, 0))
    sphere((0, 0, 0), (1.6, 1.6, 1.3), (.55, .38, .2), e, seg=20)              # hollow-log dome home
    sphere((0, -1.25, .45), (.5, .2, .6), (.12, .06, .02), e, seg=14)          # door
    sphere((.9, -1.15, .8), (.22, .1, .22), (1, .85, .4), e, seg=10, emit=.4)  # window
    cone((0, 0, 1.45), 1.9, 0, 1.1, (.85, .25, .15), parent=e, verts=20)
    return e

CAM = TGT = None
def camera(loc, tgt, lens=35):
    global CAM, TGT
    c = bpy.data.cameras.new("cam"); c.lens = lens
    CAM = bpy.data.objects.new("cam", c); sc.collection.objects.link(CAM); sc.camera = CAM; CAM.location = loc
    TGT = empty(tgt); tc = CAM.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
def cut(t, loc, tgt, lens=None):
    """Hard cut at t (holds the previous framing until the frame before)."""
    for o in (CAM, TGT):
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == "location":
                    pass
    if t > 0:
        kl(CAM, t - 1 / FPS, tuple(CAM.location)); kl(TGT, t - 1 / FPS, tuple(TGT.location))
        if lens: CAM.data.lens = CAM.data.lens; CAM.data.keyframe_insert("lens", frame=F(t - 1 / FPS))
    kl(CAM, t, loc); kl(TGT, t, tgt)
    if lens: CAM.data.lens = lens; CAM.data.keyframe_insert("lens", frame=F(t))
def move(t, loc, tgt, lens=None):
    kl(CAM, t, loc); kl(TGT, t, tgt)
    if lens: CAM.data.lens = lens; CAM.data.keyframe_insert("lens", frame=F(t))

def finish(end_s, title):
    _finish_blinks()
    sc.frame_start, sc.frame_end = 1, F(end_s)
    for a in bpy.data.actions:
        for fc in a.fcurves:
            for kp in fc.keyframe_points:
                if kp.interpolation not in ("LINEAR", "CONSTANT"): kp.interpolation = "BEZIER"; kp.easing = "AUTO"
    CUES["duration"] = end_s; CUES["title"] = title
    json.dump(CUES, open(os.path.join(OUT, "cues.json"), "w"), indent=1)
    sc.render.image_settings.file_format = "PNG"
    if os.environ.get("DN"):  # low samples + albedo/normal passes, denoised later by tools/oidn_frames.py
        sc.view_layers[0].cycles.denoising_store_passes = True
        sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
        sc.render.image_settings.color_depth = "16"; sc.render.image_settings.exr_codec = "DWAA"
    if os.environ.get("VERT"):   # native 9:16 for Shorts: portrait frame, every camera a bit tighter
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        for c in bpy.data.cameras: c.lens *= float(os.environ.get("VERT_ZOOM", "1.3")); c.sensor_fit = "AUTO"
    if os.environ.get("NORENDER"): return
    if os.environ.get("STILLS"):   # contact sheet: several frames in one run, e.g. STILLS=100,400,900
        for fr in map(int, os.environ["STILLS"].split(",")):
            sc.frame_set(fr); sc.render.filepath = os.path.join(OUT, f"still_{EP}_{fr:05d}.png"); bpy.ops.render.render(write_still=True)
        return
    if STILL:
        sc.frame_set(STILL); sc.render.filepath = os.path.join(OUT, f"still_{EP}_{STILL:05d}.png")
        bpy.ops.render.render(write_still=True)
    else:
        if os.environ.get("FSTART"): sc.frame_start = int(os.environ["FSTART"])
        sc.frame_step = STEP; sc.render.use_overwrite = False; sc.render.filepath = os.path.join(OUT, "f_")
        if os.environ.get("FRAMES"):   # only these ranges, e.g. FRAMES=100-180,400-460 (for Short cuts)
            for rg in os.environ["FRAMES"].split(","):
                a, b = map(int, rg.split("-")); sc.frame_start, sc.frame_end = a, b
                bpy.ops.render.render(animation=True)
        else:
            bpy.ops.render.render(animation=True)

# ================================================================== EPISODES
def ep_cast():
    """Character line-up still (design sheet)."""
    world((.35, .65, 1), .9); lights(); forest(); tiko_house(-4.5, 5)
    t = Tiko((0, 0, 0), 1.0); b = Bo((2.6, .6, 0), 1.0); f = Snap((-2.2, .4, 0), 1.0); g = Grumble((6.8, 5, 0), 1.6)
    kr(b.root, 0, (0, 0, -15)); kr(f.root, 0, (0, 0, 20)); f.look(0, 0, 0, -8); kr(g.root, 0, (0, 0, -30))
    FACE = os.environ.get("FACE", "happy")
    for ch in (t, b, f, g): ch.face(0, FACE)
    f.face(0, "smirk" if FACE == "happy" else FACE); g.face(0, "angry" if FACE == "happy" else FACE)
    camera((1.2, -9.5, 2.0), (1.6, 1.5, 1.6), lens=30)
    finish(2, "cast")

exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])), "tiko_ep01.py")).read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])), "tiko_ep02.py")).read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])), "tiko_ep03.py")).read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])), "tiko_cozy.py")).read())
EPISODES = {"cast": ep_cast, "storm": ep_storm, "bear": ep_bear, "city": ep_city, "treehouse": ep_treehouse, "foxden": ep_foxden, "cubsnow": ep_cubsnow, "brave": ep_brave, "berries": ep_berries, "hazel": ep_hazel, "lights": ep_lights}
if os.environ.get("DBG"):
    _f = finish; finish = lambda *a, **k: None
EPISODES[EP]()
if os.environ.get("DBG"): exec(open(os.environ["DBG"]).read())
