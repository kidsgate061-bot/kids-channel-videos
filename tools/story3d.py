"""Narrated 3D cartoon stories (faceless storytelling Shorts), rendered with Blender (Cycles, CPU).

Run:  blender -b -P tools/story3d.py -- STORY WORK_DIR [RES_PCT=40] [STILL_SEC=-1] [STEP=2]
  STORY: sandwich
  WORK_DIR must hold timing.json from tools/narrate.py: every shot is timed to its narration line.
  STILL_SEC>=0 renders one still at that second (for checks); otherwise the animation every STEP frames.
Every model, material and motion is built here from primitives: fully original.
"""
import bpy, math, sys, os, json, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STORY = argv[0] if argv else "sandwich"
OUT = argv[1] if len(argv) > 1 else "/tmp/story"
RES = int(argv[2]) if len(argv) > 2 else 40
STILL = float(argv[3]) if len(argv) > 3 else -1
STEP = int(argv[4]) if len(argv) > 4 else 2
TM = json.load(open(os.path.join(OUT, "timing.json")))
LINES = TM["lines"]; DUR = TM["duration"]
FPS = 30
F = lambda s: int(round(s * FPS)) + 1
random.seed(4)

def shot(i):
    """(start, end) of the shot for narration line i: from its line's start to the next line's start."""
    t0 = 0 if i == 0 else LINES[i]["start"] - .2
    t1 = LINES[i + 1]["start"] - .2 if i + 1 < len(LINES) else DUR
    return t0, t1

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = RES
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 12
sc.cycles.adaptive_threshold = .08
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"

# ------------------------------------------------------------------ basics
_mats = {}
def mat(col, rough=.5, emit=0.0):
    k = (tuple(round(c, 3) for c in col), rough, emit)
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new(str(k)); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    _mats[k] = m; return m

def assign(o, m): o.data.materials.clear(); o.data.materials.append(m)
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def sphere(loc, scale, col, parent=None, seg=24, rough=.5, emit=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8, seg // 2), location=loc)
    o = bpy.context.object; o.scale = scale if not isinstance(scale, (int, float)) else (scale,) * 3
    smooth(o); assign(o, mat(col, rough, emit))
    if parent: o.parent = parent
    return o

def cyl(loc, r, depth, col, rot=(0, 0, 0), parent=None, verts=20, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                    location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.object; smooth(o); assign(o, mat(col))
    if parent: o.parent = parent
    return o

def cube(loc, scale, col, parent=None, bevel=.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.object; o.scale = scale
    if bevel:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 2
    assign(o, mat(col, .6))
    if parent: o.parent = parent
    return o

def empty(loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new("e", None); sc.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e

def text(body, loc, size, col, parent=None, font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    bpy.ops.object.text_add(location=loc); t = bpy.context.object
    t.data.body = body; t.data.size = size; t.data.extrude = .002
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.font = bpy.data.fonts.load(font, check_existing=True)
    assign(t, mat(col, .6))
    if parent: t.parent = parent
    return t

# keyframes. Every channel remembers its last value, so a cut can "teleport" an object cleanly.
def key(o, path, t, val):
    fr = F(t) if not isinstance(t, tuple) else t[0]
    setattr(o, path, val); o.keyframe_insert(path, frame=fr)
def kl(o, t, loc): key(o, "location", t, Vector(loc))
def kr(o, t, rot): key(o, "rotation_euler", t, [math.radians(a) for a in rot])
def ks(o, t, s): key(o, "scale", t, (s, s, s) if isinstance(s, (int, float)) else s)
def cut(o, t, loc=None, rot=None, s=None):
    """Hold the current value up to the frame before t, then jump to the new one at t."""
    fr = F(t)
    for path, val in (("location", loc), ("rotation_euler", rot), ("scale", s)):
        if val is None: continue
        o.keyframe_insert(path, frame=fr - 1)
        if path == "rotation_euler": val = [math.radians(a) for a in val]
        if path == "scale" and isinstance(val, (int, float)): val = (val,) * 3
        setattr(o, path, val); o.keyframe_insert(path, frame=fr)
OFF = (0, 60, -40)   # where hidden things wait

def heading(p0, p1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    return math.degrees(math.atan2(dx, -dy))

# ------------------------------------------------------------------ people
SKIN = (.93, .68, .52); DARK = (.03, .025, .02); WHITE = (1, 1, 1)

class Person:
    """A cartoon person built from rounded primitives. Faces -y (towards the camera) at rot 0."""
    def __init__(s, h=1.0, top=(.8, .1, .1), pants=(.15, .25, .55), hair=(.25, .14, .07), shoes=(.15, .1, .08),
                 kid=False, old=False, beard=False, pigtails=False, cap=None, skin=SKIN, granny=False):
        s.root = empty(OFF); s.root.scale = (h, h, h); s.old = old
        s.body = empty((0, 0, 0), s.root)
        legl = .40 if not kid else .30
        s.hip = legl + .05
        s.legs = []
        for x in (-.085, .085):
            p = empty((x, 0, s.hip), s.body)
            cyl((0, 0, -legl / 2), .068, legl, pants, parent=p)
            sphere((0, -.04, -legl - .01), (.075, .12, .055), shoes, parent=p)
            s.legs.append(p)
        tz = s.hip + .22
        s.torso = sphere((0, 0, tz), (.2, .15, .27 if not kid else .22), top, parent=s.body)
        s.arms = []
        sh = tz + (.17 if not kid else .13)
        for x in (-.21, .21):
            p = empty((x, 0, sh), s.body)
            al = .36 if not kid else .29
            cyl((0, 0, -al / 2), .055, al, top, parent=p)
            sphere((0, 0, -al - .02), .058, skin, parent=p)
            s.arms.append(p)
        s.hand = empty((0, -.02, -(.36 if not kid else .29) - .05), s.arms[1])
        hs = 1.18 if kid else 1.0
        s.head = empty((0, 0, sh + .06), s.body); s.head.scale = (hs, hs, hs)
        sphere((0, 0, .2), (.2, .19, .21), skin, parent=s.head, seg=32)
        for x in (-.2, .2): sphere((x, .01, .19), (.035, .03, .05), skin, parent=s.head)
        s.eyes, s.brows = [], []
        for x in (-.075, .075):
            e = empty((x, -.16, .23), s.head)
            sphere((0, 0, 0), (.052, .035, .062), WHITE, parent=e, rough=.2)
            sphere((0, -.03, -.005), (.03, .015, .034), DARK, parent=e, rough=.1)
            sphere((.012, -.044, .012), .009, WHITE, parent=e, emit=1.5)
            s.eyes.append(e)
            b = empty((x, -.17, .315), s.head)
            cube((0, 0, 0), (.045, .012, .011), hair if not old else (.85, .85, .85), parent=b, bevel=.006)
            s.brows.append(b)
        sphere((0, -.2, .165), (.032, .03, .03), (skin[0] * .95, skin[1] * .8, skin[2] * .75), parent=s.head)
        s.mouth = empty((0, -.18, .095), s.head); s.mouth_open = empty((0, -.18, .095), s.head)
        sphere((0, 0, 0), (.045, .012, .012), (.35, .08, .08), parent=s.mouth)
        sphere((0, 0, 0), (.042, .012, .03), (.35, .06, .06), parent=s.mouth_open); s.mouth_open.scale = (0, 0, 0)
        if granny:
            sphere((0, .03, .25), (.215, .2, .17), (.9, .9, .92), parent=s.head)             # white hair
            for x, z in ((-.1, .36), (.05, .385), (.14, .33)):
                sphere((x, -.07, z), .065, (.9, .9, .92), parent=s.head)
            sphere((0, .17, .33), .1, (.88, .88, .9), parent=s.head)                          # bun
            for x in (-.075, .075):                                                           # round glasses
                g = cyl((x, -.205, .225), .055, .01, (.55, .45, .2), rot=(90, 0, 0), parent=s.head, verts=16)
        elif old:
            sphere((0, -.185, .125), (.075, .03, .022), (.9, .9, .9), parent=s.head)          # moustache
            sphere((0, .05, .2), (.205, .18, .17), (.88, .88, .88), parent=s.head)            # white hair at back/sides
            cyl((0, 0, .37), .2, .07, cap or (.35, .3, .25), parent=s.head)                  # flat cap
            cube((0, -.17, .345), (.15, .07, .012), cap or (.35, .3, .25), parent=s.head, bevel=.01)
        else:
            sphere((0, .03, .26), (.212, .2, .16), hair, parent=s.head)
            for x, z in ((-.08, .36), (.04, .38), (.12, .34), (-.14, .3)):
                sphere((x, -.08, z), .07, hair, parent=s.head)
        if beard:
            sphere((0, -.08, .07), (.19, .14, .11), hair, parent=s.head)
            s.mouth.location = (0, -.215, .085); s.mouth_open.location = (0, -.215, .085)
        if pigtails:
            for x in (-.22, .22): sphere((x, .05, .26), .075, hair, parent=s.head)
        s.walk_keys = []

    # --- whole-body moves
    def place(s, t, loc, rz=0):
        cut(s.root, t, loc=loc, rot=(0, 0, rz))
        for p in s.legs + s.arms: cut(p, t, rot=(0, 0, 0))
        cut(s.body, t, loc=(0, 0, 0), rot=(0, 0, 0)); cut(s.head, t, rot=(0, 0, 0))
    def hide(s, t): cut(s.root, t, loc=OFF)
    def turn(s, t0, t1, rz): kr(s.root, t0, [math.degrees(a) for a in s.root.rotation_euler]); kr(s.root, t1, (0, 0, rz))
    def walk(s, t0, t1, p0, p1, run=False, face=True):
        if face:
            h = heading(p0, p1); kr(s.root, t0, (0, 0, h))
        kl(s.root, t0, p0); kl(s.root, t1, p1)
        per = .34 if run else (.55 if s.old else .48)
        sw = 42 if run else 24
        t, i = t0, 0
        while t < t1 - per / 4:
            a = sw if i % 2 == 0 else -sw
            kr(s.legs[0], t + per / 4, (a, 0, 0)); kr(s.legs[1], t + per / 4, (-a, 0, 0))
            kr(s.arms[0], t + per / 4, (-a * .8, 0, 0)); kr(s.arms[1], t + per / 4, (a * .8, 0, 0))
            kl(s.body, t + per / 4, (0, 0, .03 if run else .015)); kl(s.body, t + per / 2, (0, 0, 0))
            t += per / 2; i += 1
        for p in s.legs + s.arms: kr(p, t1, (0, 0, 0))
        if run: kr(s.body, t0, (0, 0, 0)); kr(s.body, t0 + .15, (-12, 0, 0)); kr(s.body, t1 - .1, (-12, 0, 0)); kr(s.body, t1 + .1, (0, 0, 0))
    def reach(s, t, dur=.8, side=1, ang=-75, bend=18):
        a = s.arms[side]
        kr(a, t, (0, 0, 0)); kr(a, t + dur * .35, (ang, 0, 0)); kr(a, t + dur * .65, (ang, 0, 0)); kr(a, t + dur, (0, 0, 0))
        kr(s.body, t, (0, 0, 0)); kr(s.body, t + dur * .35, (-bend, 0, 0)); kr(s.body, t + dur * .65, (-bend, 0, 0)); kr(s.body, t + dur, (0, 0, 0))
    def wave(s, t0, t1, side=0):
        a = s.arms[side]; sgn = -1 if side == 0 else 1
        kr(a, t0, (0, 0, 0)); kr(a, t0 + .25, (0, sgn * -150, 0))
        t, i = t0 + .25, 0
        while t < t1 - .3:
            t += .22; i += 1; kr(a, t, (0, sgn * (-130 if i % 2 else -165), 0))
        kr(a, t1, (0, 0, 0))
    def sit(s, t, loc, rz=0):
        s.place(t, loc, rz)
        for p in s.legs: cut(p, t, rot=(-88, 0, 0))
    def look(s, t, yaw=0, pitch=0, dur=.25):
        kr(s.head, t, [math.degrees(a) for a in s.head.rotation_euler]); kr(s.head, t + dur, (pitch, 0, yaw))
    def lean(s, t, ang, dur=.3, axis=1):
        r = [0, 0, 0]; r[axis] = ang
        kr(s.body, t, [math.degrees(a) for a in s.body.rotation_euler]); kr(s.body, t + dur, r)
    # --- faces
    def mood(s, t, m, dur=.2):
        tilt = {"sad": 22, "worried": 18, "happy": -8, "neutral": 0, "surprised": -10}[m]
        lift = {"sad": 0, "worried": .01, "happy": .005, "neutral": 0, "surprised": .03}[m]
        for b, sg in zip(s.brows, (1, -1)):
            kr(b, t, [math.degrees(a) for a in b.rotation_euler]); kr(b, t + dur, (0, sg * tilt, 0))
            kl(b, t, tuple(b.location)); kl(b, t + dur, (b.location.x, -.17, .315 + lift))
        eye_z = {"happy": .55, "sad": .85, "worried": 1.0, "neutral": 1.0, "surprised": 1.25}[m]
        for e in s.eyes:
            ks(e, t, tuple(e.scale)); ks(e, t + dur, (1, 1, eye_z))
        op = m in ("happy", "surprised")
        ks(s.mouth, t, tuple(s.mouth.scale)); ks(s.mouth, t + dur, (0, 0, 0) if op else ((.8, 1, 1) if m == "sad" else (1, 1, 1)))
        ks(s.mouth_open, t, tuple(s.mouth_open.scale)); ks(s.mouth_open, t + dur, (1, 1, 1) if op else (0, 0, 0))
    def blink(s, t):
        for e in s.eyes:
            z = e.scale.z
            ks(e, t, (1, 1, z)); ks(e, t + .06, (1, 1, .08)); ks(e, t + .14, (1, 1, z))

# ------------------------------------------------------------------ the park
def world(col, strength=1.0):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
    return bg

SUN = None
def lights():
    global SUN
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 3.2; s.angle = math.radians(8); s.color = (1, .93, .8)
    SUN = bpy.data.objects.new("sun", s); sc.collection.objects.link(SUN)
    SUN.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-35))

def tree(x, y, s=1.0, col=(.18, .45, .14)):
    cyl((x, y, 1.1 * s), .17 * s, 2.2 * s, (.32, .2, .11), r2=.11 * s)
    for dx, dy, dz, r in ((0, 0, 2.6, .95), (-.6, .1, 2.2, .7), (.6, -.1, 2.25, .72), (.1, .3, 3.1, .7), (-.2, -.4, 2.7, .6)):
        sphere((x + dx * s, y + dy * s, dz * s), r * s, (col[0] * random.uniform(.85, 1.1), col[1] * random.uniform(.85, 1.1), col[2]), seg=16, rough=.8)

def bush(x, y, s=1.0):
    for dx, dy, dz, r in ((0, 0, .45, .55), (-.5, .1, .35, .45), (.5, .05, .38, .47), (-.2, -.2, .6, .4), (.25, -.15, .65, .38), (0, .25, .7, .4)):
        sphere((x + dx * s, y + dy * s, dz * s), r * s, (.14 * random.uniform(.85, 1.15), .4 * random.uniform(.9, 1.1), .12), seg=16, rough=.8)
    for i in range(7):  # little flowers
        a = random.uniform(-2.6, -.5)
        sphere((x + math.cos(a) * .7 * s, y + math.sin(a) * .5 * s, random.uniform(.3, .8) * s), .045, (1, .85, .2) if i % 2 else (1, .5, .6), seg=8, rough=.6)

def bench(x, y):
    wood = (.55, .32, .15); iron = (.12, .12, .13)
    for i in range(3): cube((x, y - .14 + i * .14, .46), (.85, .055, .025), wood)
    for i in range(2): cube((x, y + .24, .64 + i * .16), (.85, .025, .055), wood, rot=(-10, 0, 0))
    for sx in (-.75, .75):
        cube((x + sx, y, .23), (.03, .22, .23), iron, bevel=.01)
        cube((x + sx, y + .24, .62), (.03, .03, .2), iron, bevel=.01)

def lamp(x, y):
    cyl((x, y, 1.4), .05, 2.8, (.1, .12, .12)); sphere((x, y, 2.9), (.16, .16, .22), (1, .9, .6), emit=.4)

def sandwich(loc=(0, 0, 0), parent=None, s=1.0):
    e = empty(loc, parent); e.scale = (s, s, s)
    cube((0, 0, -.03), (.12, .085, .02), (.92, .72, .42), parent=e, bevel=.015)
    sphere((0, 0, .0), (.135, .1, .012), (.3, .75, .2), parent=e, seg=12)
    cube((0, 0, .01), (.115, .08, .012), (.95, .3, .2), parent=e, bevel=.008)
    cube((0, 0, .035), (.12, .085, .02), (.92, .72, .42), parent=e, bevel=.015)
    return e

def paper(loc, kind, parent=None):
    e = empty(loc, parent)
    cube((0, 0, 0), (.17, .22, .003), (.98, .97, .92), parent=e, bevel=0)
    if kind == "drawing":
        text("THANK YOU", (0, -.13, .006), .055, (.15, .3, .8), parent=e)
        h = text("\u2665", (0, .02, .006), .2, (.9, .12, .2), parent=e)
        for x, hgt in ((-.1, 1.0), (.1, .7)):  # an old man and a kid, holding hands
            k = (.15, .15, .15); y0 = -.04
            cube((x, y0 + .045 * hgt, .006), (.004, .035 * hgt, .002), k, parent=e, bevel=0)
            sphere((x, y0 + .095 * hgt, .006), (.016, .016, .002), k, parent=e)
            cube((x, y0 + .055 * hgt, .006), (.03, .004, .002), k, parent=e, bevel=0)
            for lx in (-.012, .012): cube((x + lx, y0 - .01, .006), (.004, .02 * hgt, .002), k, parent=e, bevel=0, rot=(0, 0, 25 if lx > 0 else -25))
        sphere((.11, .17, .006), (.03, .03, .003), (1, .8, .1), parent=e, emit=.3)  # sun
    else:
        f = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
        text("Sorry,", (0, .12, .006), .045, (.1, .1, .25), parent=e, font=f)
        text("I was sick.", (0, .055, .006), .045, (.1, .1, .25), parent=e, font=f)
        text("Same time", (0, -.03, .006), .045, (.1, .1, .25), parent=e, font=f)
        text("tomorrow?", (0, -.095, .006), .045, (.1, .1, .25), parent=e, font=f)
        text("\u263A", (0, -.17, .006), .06, (.1, .1, .25), parent=e)
    return e

def park(clear=False):
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 10, 0)); g = bpy.context.object; assign(g, mat((.25, .55, .18), .9))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -.75, .005)); p = bpy.context.object; p.scale = (40, 1.3, 1); assign(p, mat((.78, .7, .55), .9))
    if not clear: bench(0, .45)
    tree(-2.9, 1.8, 1.0); tree(4.6, 4.5, 1.2, (.2, .5, .16)); tree(-6, 7, 1.4); tree(1.5, 9, 1.5, (.22, .5, .18)); tree(7.5, 9, 1.3)
    tree(-9, 3, 1.2); tree(-3, 12, 1.6, (.2, .42, .15))
    if not clear: bush(2.7, 1.25, 1.0)
    bush(-5.2, 1.5, .8)
    lamp(-1.5, .95)
    for i in range(30):  # grass tufts / small flowers far away
        sphere((random.uniform(-9, 9), random.uniform(1, 10), .02), .05, (1, 1, .9) if i % 3 else (1, .6, .7), seg=8)

# ------------------------------------------------------------------ cameras: one per shot, switched with markers
CLIP = .1    # near clip (raised in snowy stories so flakes at the lens vanish)
DOF = None   # set to an f-stop (e.g. 3.5) for a film-like blurred background
def cam(t, loc, tgt, lens=30, loc2=None, tgt2=None, t2=None, focus=None, follow=None):
    """follow=a Person: the camera keeps aiming at that person's chest (tgt is then ignored)."""
    c = bpy.data.cameras.new("c"); c.lens = lens; c.clip_end = 200; c.clip_start = CLIP
    o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); o.location = loc
    g = empty((0, 0, .85), follow.root) if follow else empty(tgt)
    if follow: tgt2 = None
    tc = o.constraints.new("TRACK_TO"); tc.target = g; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    if DOF:
        c.dof.use_dof = True; c.dof.aperture_fstop = DOF; c.dof.focus_object = focus or g
    if loc2 or tgt2:
        if loc2: kl(o, t, loc); kl(o, t2, loc2)
        if tgt2: kl(g, t, tgt); kl(g, t2, tgt2)
    m = sc.timeline_markers.new("s", frame=F(t)); m.camera = o
    return o

# ------------------------------------------------------------------ the stories
def story_sandwich():
    sky = world((.55, .75, 1.0), 1.0); lights(); park()
    old = Person(1.0, top=(.45, .3, .2), pants=(.3, .3, .32), old=True, cap=(.3, .32, .35))
    boy = Person(.78, top=(.85, .12, .1), pants=(.2, .3, .6), hair=(.18, .1, .05), kid=True)
    man = Person(1.06, top=(.85, .12, .1), pants=(.2, .3, .6), hair=(.18, .1, .05), beard=True)
    girl = Person(.7, top=(1, .8, .15), pants=(.55, .3, .7), hair=(.08, .05, .03), kid=True, pigtails=True)
    seat = .49
    bsand = sandwich(OFF)                      # the sandwich lying on the bench
    hs_old = sandwich((0, 0, 0), old.hand, .9); hs_boy = sandwich((0, 0, 0), boy.hand, 1.0); hs_man = sandwich((0, 0, 0), man.hand, .9)
    for h in (hs_old, hs_boy, hs_man): ks(h, 0, 0)
    drawing = paper(OFF, "drawing"); note = paper(OFF, "note")
    leaves = [sphere(OFF, (.05, .035, .006), (.85, .45, .1), seg=8) for _ in range(14)]
    SPOT = (.25, .45, seat + .03)

    # 0 — the old man leaves a sandwich
    a, b = shot(0); d = b - a
    cam(a, (0, -5.0, 1.45), (-.7, .2, .85), 34, loc2=(0, -4.2, 1.3), t2=b)
    old.place(a, (-4.2, -.7, 0), 90); ks(hs_old, a, 1)
    old.walk(a, a + d * .55, (-4.2, -.7, 0), (.15, -.35, 0))
    old.turn(a + d * .55, a + d * .65, 180); old.reach(a + d * .62, .9)
    ks(hs_old, a + d * .62 + .3, 1); ks(hs_old, a + d * .62 + .35, 0)
    cut(bsand, a + d * .62 + .35, loc=SPOT); old.mood(a, "happy"); old.blink(a + 1.2)
    # 1 — and walks away
    a, b = shot(1); d = b - a
    cam(a, (1.3, 2.0, .9), (-.5, -.4, .9), 34, tgt2=(-2.2, -.6, 1.0), t2=b)
    old.place(a, (.15, -.35, 0), -90); old.mood(a, "neutral")
    old.walk(a + .1, b, (.15, -.35, 0), (-4.5, -.7, 0))
    # 2 — a hungry boy grabs it
    a, b = shot(2); d = b - a
    cam(a, (1.3, -3.6, 1.15), (1.4, .7, .6), 33)
    old.hide(a)
    boy.place(a, (2.7, 2.05, -.35), 180); boy.mood(a, "worried")
    kl(boy.root, a + d * .1, (2.7, 2.05, -.35)); kl(boy.root, a + d * .2, (2.7, 2.05, 0)); boy.look(a + d * .2, 30); boy.look(a + d * .3, -30)
    boy.walk(a + d * .32, a + d * .5, (2.7, 2.05, 0), (1.5, .95, 0), run=True)
    boy.walk(a + d * .5, a + d * .62, (1.5, .95, 0), (.3, -.25, 0), run=True)
    boy.turn(a + d * .62, a + d * .66, 180); boy.reach(a + d * .62, .5, ang=-60, bend=25)
    cut(bsand, a + d * .72, loc=OFF); ks(hs_boy, a + d * .72 - .03, 0); ks(hs_boy, a + d * .72, 1)
    boy.mood(a + d * .7, "happy")
    boy.walk(a + d * .74, a + d * .98, (.3, -.25, 0), (2.7, 2.05, 0), run=True)
    # 3 — he thought nobody knew (reveal: the old man is watching, smiling)
    a, b = shot(3); d = b - a
    cam(a, (3.5, 3.1, 1.0), (2.75, 2.05, .8), 45, tgt2=(-3.3, 2.1, 1.1), loc2=(3.6, 3.3, 1.15), t2=a + d * .7)
    boy.place(a, (2.75, 2.05, 0), 140); boy.mood(a, "happy")
    kr(boy.arms[1], a, (-125, 0, 0))
    old.place(a, (-3.3, 2.15, 0), 70); old.mood(a, "happy"); old.lean(a, 10, .4, axis=0)
    # 4 — the boy leaves a drawing
    a, b = shot(4); d = b - a
    cam(a, (.9, -2.5, 1.05), (.5, .3, .65), 32)
    ks(hs_boy, a, 0); kr(boy.arms[1], a, (0, 0, 0))
    old.hide(a)
    boy.place(a, (2.0, .1, 0), 0); boy.mood(a, "neutral")
    boy.walk(a, a + d * .28, (2.0, .1, 0), (.15, -.25, 0)); boy.turn(a + d * .28, a + d * .34, 180)
    boy.reach(a + d * .32, .7, ang=-60, bend=25)
    cut(drawing, a + d * .45, loc=(-.05, .43, seat + .02), rot=(0, 0, 8))
    cam(a + d * .52, (-.05, .2, 1.35), (-.05, .43, seat), 50)
    # 5 — the next morning, no sandwich
    a, b = shot(5); d = b - a
    cam(a, (.7, -4.0, 1.05), (1.4, .8, .65), 34, loc2=(.8, -3.4, 1.0), t2=b)
    cut(drawing, a, loc=OFF)
    boy.place(a, (2.7, 2.0, -.3), 200); boy.mood(a, "worried")
    kl(boy.root, a + d * .15, (2.7, 2.0, -.3)); kl(boy.root, a + d * .3, (2.7, 2.0, 0))
    boy.look(a + d * .35, 35); boy.look(a + d * .6, -35); boy.look(a + d * .85, 0)
    # 6 — a whole week, the bench stays empty
    a, b = shot(6); d = b - a
    cam(a, (0, -3.4, 1.05), (0, .45, .75), 34, loc2=(0, -2.3, .95), t2=b)
    boy.sit(a, (-.1, .38, seat - boy.hip * .78 + .04), 0); boy.mood(a, "sad"); boy.look(a, 0, -18, .01)
    bgc = sky.inputs[0]; bgc.default_value = (.55, .75, 1.0, 1); bgc.keyframe_insert("default_value", frame=F(a) - 1)
    bgc.default_value = (.38, .42, .5, 1); bgc.keyframe_insert("default_value", frame=F(a))
    SUN.data.energy = 3.2; SUN.data.keyframe_insert("energy", frame=F(a) - 1); SUN.data.energy = .9; SUN.data.keyframe_insert("energy", frame=F(a))
    for i, lf in enumerate(leaves):
        t = a + (i / len(leaves)) * d * .8; x = random.uniform(-1.6, 1.6); y = random.uniform(-.6, 1.4)
        cut(lf, t, loc=(x, y, 3.2), rot=(0, 0, 0)); kl(lf, t + 2.2, (x + random.uniform(-.5, .5), y, .02))
        kr(lf, t + 2.2, (random.uniform(-200, 200), random.uniform(-200, 200), 0))
    boy.blink(a + d * .5)
    # 7 — on the eighth day, it's back, with a note
    a, b = shot(7); d = b - a
    bgc.keyframe_insert("default_value", frame=F(a) - 1); bgc.default_value = (.55, .75, 1.0, 1); bgc.keyframe_insert("default_value", frame=F(a))
    SUN.data.keyframe_insert("energy", frame=F(a) - 1); SUN.data.energy = 3.4; SUN.data.keyframe_insert("energy", frame=F(a))
    for lf in leaves: cut(lf, a, loc=OFF)
    cam(a, (.6, -4.4, 1.25), (1.0, .5, .65), 32)
    cut(bsand, a, loc=(.3, .45, seat + .03)); cut(note, a, loc=(-.2, .43, seat + .02), rot=(0, 0, -6))
    boy.place(a, (2.7, 2.05, 0), 200); boy.mood(a, "surprised")
    boy.walk(a + d * .2, a + d * .45, (2.7, 2.05, 0), (1.5, .95, 0), run=True)
    boy.walk(a + d * .45, a + d * .62, (1.5, .95, 0), (0, -.25, 0), run=True)
    boy.turn(a + d * .62, a + d * .68, 180); boy.look(a + d * .7, 0, -25)
    # 8 — the note
    a, b = shot(8); d = b - a
    cam(a, (-.2, .22, 1.3), (-.2, .43, seat), 52)
    boy.place(a, (-.25, -.15, 0), -81); boy.mood(a, "happy")
    old.place(a, (-3.3, -.6, 0), 60); old.mood(a, "happy")
    cam(a + d * .5, (1.7, -2.7, 1.05), (-1.3, -.35, .9), 32)
    old.wave(a + d * .5, b, 1); boy.wave(a + d * .62, b, 1)
    # 9 — twenty years later
    a, b = shot(9); d = b - a
    for o in (note,): cut(o, a, loc=OFF)
    cut(bsand, a, loc=OFF)
    boy.hide(a); old.hide(a)
    SUN.data.keyframe_insert("color", frame=F(a) - 1); SUN.data.color = (1, .78, .55); SUN.data.keyframe_insert("color", frame=F(a))
    bgc.keyframe_insert("default_value", frame=F(a) - 1); bgc.default_value = (1.0, .78, .6, 1); bgc.keyframe_insert("default_value", frame=F(a))
    cam(a, (0, -5.2, 1.5), (-.7, .2, .9), 34, loc2=(0, -4.4, 1.35), t2=b)
    man.place(a, (-4.2, -.7, 0), 90); ks(hs_man, a, 1); man.mood(a, "happy")
    man.walk(a, a + d * .5, (-4.2, -.7, 0), (.15, -.35, 0))
    man.turn(a + d * .5, a + d * .58, 180); man.reach(a + d * .56, .9)
    ks(hs_man, a + d * .56 + .3, 1); ks(hs_man, a + d * .56 + .35, 0); cut(bsand, a + d * .56 + .35, loc=SPOT)
    man.turn(a + d * .8, a + d * .88, -90)
    man.walk(a + d * .88, b + 2, (.15, -.35, 0), (-2.6, -.6, 0))
    # 10 — someone small is watching
    a, b = shot(10); d = b - a
    cam(a, (4.7, -.7, .8), (3.5, 1.5, .62), 40, loc2=(4.55, -.35, .78), t2=b)
    girl.place(a, (3.1, 1.75, 0), -25); girl.mood(a, "worried")
    kl(girl.root, a + d * .2, (3.0, 1.75, 0)); kl(girl.root, a + d * .4, (3.75, 1.5, 0)); girl.lean(a + d * .2, -12, .5)
    girl.look(a + d * .4, -25); girl.mood(a + d * .7, "happy"); girl.blink(a + d * .55)
    return "He Left a Sandwich on the Same Bench Every Day"


def sapling(loc):
    e = empty(loc)
    cyl((0, 0, .16), .025, .32, (.4, .25, .12), parent=e, verts=8)
    sphere((0, 0, .36), .13, (.3, .7, .2), parent=e, seg=12, rough=.8)
    sphere((.07, .02, .3), .09, (.28, .62, .18), parent=e, seg=12, rough=.8)
    e.scale = (0, 0, 0); return e

def bigtree(loc, s=1.0):
    e = empty(loc); col = (.18, .47, .14)
    cyl((0, 0, 1.1 * s), .17 * s, 2.2 * s, (.32, .2, .11), r2=.11 * s, parent=e)
    for dx, dy, dz, r in ((0, 0, 2.6, .95), (-.6, .1, 2.2, .7), (.6, -.1, 2.25, .72), (.1, .3, 3.1, .7), (-.2, -.4, 2.7, .6)):
        sphere((dx * s, dy * s, dz * s), r * s, (col[0] * random.uniform(.85, 1.1), col[1] * random.uniform(.85, 1.1), col[2]), parent=e, seg=16, rough=.8)
    e.scale = (0, 0, 0); return e

def house(x, y, col, roof=(.65, .25, .18)):
    cube((x, y, .7), (.8, .7, .7), col, bevel=.03)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.35, depth=.8, location=(x, y, 1.8), rotation=(0, 0, math.radians(45)))
    o = bpy.context.object; o.scale = (1, .9, 1); assign(o, mat(roof, .7))
    cube((x, y - .71, .45), (.18, .02, .3), (.35, .2, .1), bevel=.01)
    for wx in (-.45, .45): cube((x + wx, y - .71, .95), (.16, .02, .16), (.6, .8, .95), bevel=.01)

HILL = (0, 8); HR = 8.0; HH = 1.2
def hz(x, y): return HH * math.sqrt(max(0, 1 - ((x - HILL[0]) ** 2 + (y - HILL[1]) ** 2) / HR ** 2))
def on(x, y, dz=0): return (x, y, hz(x, y) + dz)

def story_trees():
    sky = world((.55, .75, 1.0), 1.0); lights()
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 10, 0)); g = bpy.context.object; assign(g, mat((.27, .56, .19), .9))
    sphere((HILL[0], HILL[1], 0), (HR, HR, HH), (.3, .6, .2), seg=48, rough=.9)
    for x, y, s_ in ((-9, 3, 1.2), (9, 14, 1.4), (-12, 16, 1.5), (14, 6, 1.2)): tree(x, y, s_)
    house(-3.5, -2.2, (.95, .9, .8)); bush(-6, 0, .7); bush(9, 1, .8)
    # the hot town (far to the right)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(40, 6, .01)); tg = bpy.context.object; assign(tg, mat((.78, .66, .35), .9))
    for (x, y), c in zip(((36, 3), (40, 4.5), (44.5, 3), (37.5, 8), (43, 8.5), (47, 6)), ((.95, .85, .7), (.9, .75, .6), (.85, .88, .9), (.95, .9, .75), (.9, .8, .8), (.8, .85, .75))):
        house(x, y, c)
    sun_disc = empty((52, 60, 26)); sphere((0, 0, 0), 4.5, (1, .85, .4), parent=sun_disc, emit=6); sun_disc.scale = (0, 0, 0)
    pos = [(-1.2, 6.05), (.2, 5.75), (1.35, 6.9), (1.85, 6.45)]
    random.seed(11)
    while len(pos) < 26:
        a = random.uniform(0, 2 * math.pi); r = random.uniform(.6, 5.2)
        x, y = HILL[0] + math.cos(a) * r, HILL[1] + math.sin(a) * r
        if all((x - px) ** 2 + (y - py) ** 2 > .8 for px, py in pos): pos.append((x, y))
    saps = [sapling(on(x, y, -.02)) for x, y in pos]
    SEAT = (2.3, 3.5)
    bigpos = [p_ for i, p_ in enumerate(pos) if i % 2 == 0 and not (p_[1] < 4.6 and abs(p_[0] - SEAT[0]) < 2.4)][:12] + [(SEAT[0] - .2, SEAT[1] + .9)]
    bigs = [bigtree(on(x, y, -.05), random.uniform(.8, 1.0)) for x, y in bigpos]
    def pop(o, t, s_=1.0): ks(o, t, 0); ks(o, t + .25, s_ * 1.25); ks(o, t + .4, s_)

    boy = Person(.78, top=(.25, .55, .85), pants=(.35, .3, .25), hair=(.15, .08, .04), kid=True, shoes=(.45, .4, .35))
    k1 = Person(.82, top=(.2, .65, .3), pants=(.15, .15, .2), hair=(.85, .6, .2), kid=True)
    k2 = Person(.8, top=(.6, .25, .7), pants=(.2, .25, .5), hair=(.1, .06, .03), kid=True)
    man = Person(1.06, top=(.25, .55, .85), pants=(.35, .3, .25), hair=(.15, .08, .04), beard=True)
    a1 = Person(1.04, top=(.2, .65, .3), pants=(.15, .15, .2), hair=(.85, .6, .2))
    a2 = Person(1.0, top=(.6, .25, .7), pants=(.2, .25, .5), hair=(.1, .06, .03), beard=True)
    fam = [Person(h_, top=c, pants=(.2, .25, .4), hair=hc, kid=kd) for h_, c, hc, kd in
           ((1.0, (.9, .55, .1), (.2, .1, .05), False), (.95, (.85, .3, .4), (.5, .3, .1), False), (.7, (.95, .85, .2), (.2, .1, .05), True),
            (1.02, (.3, .3, .35), (.6, .6, .6), False), (.72, (.3, .8, .7), (.1, .05, .02), True))]
    hs_man = sapling((0, 0, .02)); hs_man.parent = man.hand
    mud = sphere(OFF, (.7, .5, .02), (.3, .2, .1), rough=.3)
    bgc = sky.inputs[0]
    def skycol(t, col, sun_e=None, sun_c=None):
        bgc.keyframe_insert("default_value", frame=F(t) - 1); bgc.default_value = (*col, 1); bgc.keyframe_insert("default_value", frame=F(t))
        if sun_e is not None:
            SUN.data.keyframe_insert("energy", frame=F(t) - 1); SUN.data.energy = sun_e; SUN.data.keyframe_insert("energy", frame=F(t))
        if sun_c is not None:
            SUN.data.keyframe_insert("color", frame=F(t) - 1); SUN.data.color = sun_c; SUN.data.keyframe_insert("color", frame=F(t))
    def laugh(k, t0, t1, point=True):
        k.mood(t0, "happy"); t = t0
        while t < t1 - .3:
            kr(k.body, t, (0, 0, 0)); kr(k.body, t + .15, (12, 0, 0)); t += .3
        kr(k.body, t1, (0, 0, 0))
        if point: kr(k.arms[1], t0, (0, 0, 0)); kr(k.arms[1], t0 + .25, (-85, 0, 0)); kr(k.arms[1], t1, (-85, 0, 0))
    def plant(t, x, y, i, d):
        boy.place(t, on(x, y + .45), 0); boy.mood(t, "neutral")
        boy.reach(t + d * .1, d * .5, ang=-70, bend=38); pop(saps[i], t + d * .3); boy.mood(t + d * .55, "happy")
    cam_hill = lambda t, x, y: cam(t, (x + 1.2, y - 3.0, hz(x, y) + 1.0), (x, y + .2, hz(x, y) + .45), 36)

    # 0 — every time someone was mean, he planted a tree
    a, b = shot(0); d = b - a
    cam(a, (-.4, 3.0, 2.0), (-1.2, 6.2, 1.45), 38, loc2=(-.6, 3.6, 1.9), t2=b)
    plant(a, *pos[0], 0, d)
    # 1 — laughed at his old shoes … he planted one
    a, b = shot(1); d = b - a
    cam(a, (5.4, -3.6, 1.1), (6.2, .1, .7), 34)
    boy.place(a, (5.4, -.5, 0), 40); boy.mood(a, "sad"); boy.look(a, 0, -28)
    k1.place(a, (6.5, .25, 0), -130); k2.place(a, (7.2, .6, 0), -120)
    laugh(k1, a, a + d * .55); laugh(k2, a + .1, a + d * .55, False)
    cam_hill(a + d * .55, *pos[1]); plant(a + d * .55, *pos[1], 1, d * .45)
    k1.hide(a + d * .55); k2.hide(a + d * .55)
    # 2 — pushed into the mud … he planted two
    a, b = shot(2); d = b - a
    cam(a, (4.0, -3.4, 1.0), (5.8, 0, .55), 34)
    boy.place(a, (5.4, -.5, 0), 40); boy.mood(a, "neutral")
    k1.place(a, (6.05, .05, 0), -130); k2.place(a, (6.9, .55, 0), -120); laugh(k2, a, a + d * .55, False)
    k1.reach(a + d * .05, .4, side=0, ang=-80, bend=15); k1.reach(a + d * .05, .4, side=1, ang=-80, bend=15)
    boy.mood(a + d * .1, "surprised"); kr(boy.root, a + d * .12, (0, 0, 40)); kr(boy.root, a + d * .25, (-78, 0, 40))
    cut(mud, a + d * .1, loc=(5.2, -.85, .01)); boy.mood(a + d * .3, "sad")
    cam_hill(a + d * .55, 1.6, 6.7); plant(a + d * .55, 1.6, 6.95, 2, d * .45); pop(saps[3], a + d * .55 + d * .45 * .45)
    k1.hide(a + d * .55); k2.hide(a + d * .55); cut(mud, a + d * .55, loc=OFF)
    # 3 — the hill fills with little trees
    a, b = shot(3); d = b - a
    cam(a, (0, 2.0, 2.4), (0, 7.5, 1.2), 32, loc2=(0, -1.8, 4.0), tgt2=(0, 7.5, .8), t2=b)
    boy.place(a, on(-.4, 7.6), 0); boy.mood(a, "happy")
    for i in range(4, len(saps)): pop(saps[i], a + .3 + (i - 4) / (len(saps) - 4) * d * .7)
    # 4 — the weird tree kid
    a, b = shot(4); d = b - a
    cam(a, (3.8, -2.0, 1.15), (1.6, 3.6, 1.0), 34)
    boy.place(a, on(.6, 4.4), 160); boy.mood(a, "happy"); boy.wave(a + d * .3, b, 1)
    k1.place(a, (2.7, 1.3, 0), 160); k2.place(a, (3.4, 1.5, 0), 170)
    laugh(k1, a, b); laugh(k2, a + .1, b, False)
    # 5 — twenty years later, the hottest summer
    a, b = shot(5); d = b - a
    k1.hide(a); k2.hide(a); boy.hide(a)
    for sp in saps: ks(sp, a - .05, sp.scale.x if sp.scale.x else 1); ks(sp, a, 0)
    for bt in bigs: ks(bt, a - .05, 0); ks(bt, a, 1)
    skycol(a, (1.0, .62, .32), 4.5, (1, .75, .45)); cut(sun_disc, a, s=1)
    cam(a, (40, -5.6, 1.7), (40, 3, 1.6), 30, loc2=(40, -4.6, 1.5), t2=b)
    for pp, (x, y) in zip(fam[:3], ((38.6, -.4), (40.3, -.9), (41.6, -.2))):
        pp.place(a, (x, y, 0), random.uniform(-25, 25)); pp.mood(a, "worried"); pp.wave(a + random.uniform(0, .5), b, 1)
    # 6 — no shade anywhere… except one place
    a, b = shot(6); d = b - a
    cam(a, (40, -6.0, 1.6), (40, 4, 1.5), 30, loc2=(26, -9, 4), tgt2=(0, 8, 3.2), t2=a + d * .8)
    for pp in fam[:3]: kr(pp.root, a + d * .3, [math.degrees(v) for v in pp.root.rotation_euler]); kr(pp.root, a + d * .5, (0, 0, -80)); pp.mood(a + d * .5, "surprised")
    # 7 — the hill behind his house
    a, b = shot(7); d = b - a
    for pp in fam[:3]: pp.hide(a)
    cam(a, (1.0, -2.5, 2.0), (0, 8, 2.8), 30, loc2=(.6, -.5, 2.3), t2=b)
    # 8 — every family climbs up to sit in the shade
    a, b = shot(8); d = b - a
    cam(a, (4.6, .6, 2.1), (-.2, 6.2, 1.4), 30, loc2=(4.2, 1.4, 2.1), t2=b)
    seats = [(bx + .5, by - .6) for bx, by in bigpos[:9]]
    for pp, (x, y) in zip(fam, seats):
        pp.sit(a, on(x, y, -(pp.hip - .07) * pp.root.scale.x), random.uniform(-40, 40)); pp.mood(a, "happy")
    for pp, (x0, y0), (x1, y1) in zip((a1, a2), ((-2.5, .8), (-1.6, .4)), ((-1.4, 3.6), (-.6, 3.3))):
        pp.place(a, (x0, y0, 0), 0); pp.walk(a, b, (x0, y0, 0), on(x1, y1)); pp.mood(a, "worried")
    man.place(a, on(*seats[5], 0), 180); man.mood(a, "happy")
    # 9 — even the kids who laughed at him
    a, b = shot(9); d = b - a
    sx, sy = SEAT
    for pp, dx in ((a1, -.35), (a2, .35)):
        pp.sit(a, on(sx + dx, sy, -(pp.hip - .07) * pp.root.scale.x), 0); pp.mood(a, "worried"); pp.look(a, 0, -15, .01)
    cam(a, (sx + .3, sy - 2.6, hz(sx, sy) + .8), (sx, sy, hz(sx, sy) + .45), 40, loc2=(sx + .2, sy - 2.0, hz(sx, sy) + .75), t2=b)
    man.hide(a)
    # 10 — he just hands each of them a little tree
    a, b = shot(10); d = b - a
    cam(a, (sx - .9, sy - 2.9, hz(sx, sy) + 1.0), (sx + .35, sy - .1, hz(sx, sy) + .55), 34)
    man.place(a, on(sx + 2.2, sy + .3), -110); man.mood(a, "neutral")
    ks(hs_man, a, 1.3)
    man.walk(a + .1, a + d * .35, on(sx + 2.2, sy + .3), on(sx + .8, sy - .45))
    man.turn(a + d * .35, a + d * .42, -125)
    kr(man.arms[1], a + d * .42, (0, 0, 0)); kr(man.arms[1], a + d * .55, (-70, 0, 0)); kr(man.arms[1], b, (-70, 0, 0))
    a2.look(a + d * .4, 40, 10); a2.mood(a + d * .6, "surprised"); a2.mood(a + d * .78, "happy"); man.mood(a + d * .7, "happy")
    a1.look(a + d * .5, 40, 10); a1.mood(a + d * .8, "happy")
    return "Every Time They Bullied Him, He Planted a Tree"


def umbrella(parent, col=(.15, .35, .85), z=1.55):
    e = empty((.13, -.02, 0), parent)
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.58, radius2=.02, depth=.24, location=(0, 0, z))
    o = bpy.context.object; smooth(o); assign(o, mat(col, .35)); o.parent = e
    m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = .01
    cyl((0, 0, z - .42), .012, .84, (.2, .2, .22), parent=e, verts=8)
    sphere((0, 0, z + .13), .025, (.2, .2, .22), parent=e, seg=8)
    e.scale = (0, 0, 0); return e

def car(col=(.75, .1, .1)):
    e = empty(OFF)
    cube((0, 0, .45), (1.05, .48, .26), col, parent=e, bevel=.1)
    cube((-.1, 0, .86), (.6, .44, .2), col, parent=e, bevel=.1)
    for wx in (-.08,):
        cube((wx + .22, 0, .88), (.25, .45, .14), (.35, .45, .55), parent=e, bevel=.04)
    for x in (-.65, .65):
        for y in (-.48, .48): cyl((x, y, .22), .22, .14, (.05, .05, .05), rot=(90, 0, 0), parent=e)
    for y in (-.3, .3): sphere((1.04, y, .5), (.04, .1, .07), (1, .95, .8), parent=e, emit=8)
    for y in (-.3, .3):
        l = bpy.data.lights.new("hl", "SPOT"); l.energy = 300; l.spot_size = math.radians(50); l.color = (1, .95, .8)
        lo = bpy.data.objects.new("hl", l); sc.collection.objects.link(lo); lo.parent = e
        lo.location = (1.1, y, .5); lo.rotation_euler = (0, math.radians(95), 0)
    return e

def rain(area=(0, 2, 6.5), size=(14, 10)):
    """Falling rain streaks (a particle system); the emitter is moved away when the rain should stop."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=.005, depth=.35, rotation=(0, math.radians(90), 0))
    st = bpy.context.object; bpy.ops.object.transform_apply(rotation=True); assign(st, mat((.75, .82, .95), .2, emit=1.2))
    st.location = OFF
    bpy.ops.mesh.primitive_plane_add(size=1, location=area); em = bpy.context.object; em.scale = (size[0], size[1], 1)
    ps = em.modifiers.new("rain", "PARTICLE_SYSTEM").particle_system; ps.seed = 3; pst = ps.settings
    pst.count = int(500 * DUR); pst.frame_start = -40; pst.frame_end = F(DUR); pst.lifetime = 40
    pst.normal_factor = 0; pst.object_align_factor = (0, 0, -9); pst.render_type = "OBJECT"; pst.instance_object = st
    pst.particle_size = 1; pst.use_rotations = True; pst.rotation_mode = "VEL"; em.show_instancer_for_render = False
    pst.use_emit_random = True
    return em

def street(night_windows=True):
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 10, 0)); g = bpy.context.object; assign(g, mat((.2, .32, .16), .9))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, .006)); r = bpy.context.object; r.scale = (60, 3.2, 1); assign(r, mat((.12, .12, .13), .12))
    for x in range(-28, 30, 3): cube((x, 0, .012), (.6, .05, .002), (.9, .85, .6), bevel=0)
    cube((0, 2.4, .06), (30, .8, .06), (.55, .55, .55), bevel=.01)
    # bus stop
    for x in (1.2, 2.8): cyl((x, 3.05, 1.1), .03, 2.2, (.25, .25, .28))
    cube((2.0, 3.05, 2.2), (1.0, .45, .04), (.3, .32, .35), bevel=.01)
    cube((2.0, 3.25, 1.2), (.9, .02, .8), (.7, .8, .85), bevel=.0)
    cube((2.0, 3.05, .45), (.7, .15, .04), (.4, .3, .2), bevel=.01)
    cyl((.6, 2.7, 1.1), .025, 2.2, (.25, .25, .28)); cube((.6, 2.68, 2.15), (.2, .02, .2), (.15, .5, .9), bevel=.02)
    for x in (-7, 6.5, 14):
        cyl((x, 2.1, 1.6), .05, 3.2, (.1, .1, .12)); sphere((x, 2.1, 3.25), (.16, .16, .2), (1, .85, .55), emit=6)
        l = bpy.data.lights.new("lp", "POINT"); l.energy = 120; l.color = (1, .8, .5); lo = bpy.data.objects.new("lp", l); sc.collection.objects.link(lo); lo.location = (x, 2.1, 3.0)
    for x, c in ((-9, (.85, .8, .7)), (-4.5, (.7, .78, .85)), (5, (.85, .75, .7)), (9.5, (.8, .85, .75))):
        house(x, 5.6, c)
        for wx in (-.45, .45): cube((x + wx, 5.6 - .72, .95), (.15, .01, .15), (1, .8, .45), bevel=0).data.materials[0] = mat((1, .8, .45), .5, emit=3)
    for x in (-12, 12, 16): tree(x, 8, 1.2)

def story_umbrella():
    global DOF
    DOF = 4.0; sc.cycles.samples = 16
    sky = world((.45, .5, .58), .8); lights(); SUN.data.energy = 1.2; SUN.data.color = (.8, .85, 1)
    street()
    rn = rain()
    bgc, bgs = sky.inputs[0], sky.inputs[1]
    man = Person(1.0, top=(.2, .3, .45), pants=(.18, .18, .2), hair=(.12, .08, .05))
    girl = Person(.62, top=(1, .8, .1), pants=(.25, .3, .55), hair=(.08, .05, .03), kid=True, pigtails=True)
    lady = Person(.92, top=(.55, .2, .35), pants=(.3, .3, .32), old=True, cap=(.55, .2, .35))
    wife = Person(.96, top=(.8, .35, .5), pants=(.25, .25, .35), hair=(.35, .2, .1))
    woman = Person(.98, top=(1, .8, .1), pants=(.2, .22, .35), hair=(.08, .05, .03))
    um = umbrella(man.root); ug = umbrella(girl.root); ul = umbrella(lady.root, z=1.5); uw = umbrella(woman.root)
    bag = cube(OFF, (.13, .1, .16), (.85, .7, .45), bevel=.02)
    mycar = car((.2, .45, .7)); hercar = car((.85, .85, .8))
    rack = empty(OFF)
    for i in range(14):
        a = i / 14 * 2 * math.pi
        cyl((math.cos(a) * .12, math.sin(a) * .12, .45), .012, .9, (.15, .35, .85), rot=(math.cos(a) * 8, math.sin(a) * 8, 0), parent=rack, verts=6)
    cyl((0, 0, .25), .2, .5, (.3, .3, .32), parent=rack)
    def hold(p, u, t, on=True):
        ks(u, t - .04, tuple(u.scale)); ks(u, t, 1 if on else 0)
        kr(p.arms[1], t, (-35, 0, 0) if on else (0, 0, 0))
    def drop(t, a, b): cut(rn, t, loc=(0, 2, 6.5) if a else OFF)

    # 0 — every time it rained, he gave his umbrella away
    a, b = shot(0); d = b - a
    cam(a, (-3.4, -1.6, 1.4), None, 34, loc2=(-.6, -1.4, 1.35), t2=b, follow=man)
    man.place(a, (-4.5, 2.6, .12), -90); hold(man, um, a); man.mood(a, "happy")
    man.walk(a, b, (-4.5, 2.6, .12), (.4, 2.6, .12)); kr(man.arms[1], a + .01, (-35, 0, 0))
    girl.place(a, (1.7, 2.75, .12), 10); girl.mood(a, "sad"); girl.lean(a, 6, .3, axis=0)
    # 1 — a girl at the bus stop… an old woman with bags
    a, b = shot(1); d = b - a
    cam(a, (1.5, .3, 1.05), (1.4, 2.7, .95), 38, focus=girl.root)
    man.place(a, (.85, 2.6, .12), -80); hold(man, um, a); kr(man.arms[1], a, (-35, 0, 0)); man.mood(a, "happy")
    girl.place(a, (1.7, 2.75, .12), -70); girl.mood(a, "sad")
    man.reach(a + d * .12, .7, side=1, ang=-60, bend=15); hold(man, um, a + d * .3, False); hold(girl, ug, a + d * .3); girl.mood(a + d * .32, "happy")
    girl.hide(a + d * .5); man.hide(a + d * .5)
    cam(a + d * .5, (-5.0, .4, 1.1), (-6.0, 2.6, .95), 36, focus=lady.root)
    lady.place(a + d * .5, (-6.2, 2.65, .12), 90); lady.mood(a + d * .5, "worried"); cut(bag, a + d * .5, loc=(-6.0, 2.4, .28))
    man.place(a + d * .5, (-4.6, 2.6, .12), -90); hold(man, um, a + d * .5); kr(man.arms[1], a + d * .5, (-35, 0, 0))
    man.walk(a + d * .5, a + d * .72, (-4.6, 2.6, .12), (-5.35, 2.55, .12)); man.reach(a + d * .74, .6, ang=-55)
    hold(man, um, a + d * .86, False); hold(lady, ul, a + d * .86); lady.mood(a + d * .88, "happy")
    # 2 — walks home soaking wet; buys a new one next day
    a, b = shot(2); d = b - a
    lady.hide(a); cut(bag, a, loc=OFF)
    cam(a, (-1.2, .2, 1.3), None, 34, loc2=(-3.4, .4, 1.25), t2=a + d * .55, follow=man)
    man.place(a, (-1.0, 2.55, .12), 90); man.mood(a, "happy"); man.walk(a, a + d * .55, (-1.0, 2.55, .12), (-5.0, 2.55, .12))
    for e in man.eyes: pass
    drop(a + d * .55, False, None)
    bgc.keyframe_insert("default_value", frame=F(a + d * .55) - 1); bgc.default_value = (.6, .78, 1, 1); bgc.keyframe_insert("default_value", frame=F(a + d * .55))
    SUN.data.keyframe_insert("energy", frame=F(a + d * .55) - 1); SUN.data.energy = 3.0; SUN.data.keyframe_insert("energy", frame=F(a + d * .55))
    cam(a + d * .55, (-4.5, .3, 1.2), (-4.5, 3.8, 1.0), 32, focus=man.root)
    man.place(a + d * .55, (-4.5, 3.4, .12), 0); man.mood(a + d * .55, "happy"); hold(man, um, a + d * .55); kr(man.arms[1], a + d * .55, (-35, 0, 0))
    ks(um, a + d * .55 + .3, 1.15); ks(um, a + d * .55 + .5, 1)
    # 3 — his wife called him crazy; fourteen umbrellas
    a, b = shot(3); d = b - a
    cam(a, (-4.1, 2.0, 1.15), (-4.4, 4.6, .9), 34, focus=wife.root)
    man.place(a, (-3.7, 4.1, .12), -150); hold(man, um, a, False); man.mood(a, "happy")
    wife.place(a, (-4.9, 4.55, 0), 160); wife.mood(a, "worried")
    for arm, sg in zip(wife.arms, (1, -1)): kr(arm, a, (0, sg * 40, 0))
    for i in range(6): wife.look(a + .3 + i * .35, 18 if i % 2 else -18, 0, .17)
    cut(rack, a, loc=(-4.45, 4.2, 0))
    man.lean(a + d * .5, 0, .2); kr(man.arms[0], a + d * .55, (0, -50, 0)); kr(man.arms[1], a + d * .55, (0, 50, 0))
    # 4 — one stormy night, his car broke down far from home
    a, b = shot(4); d = b - a
    wife.hide(a); cut(rack, a, loc=OFF); drop(a, True, None)
    bgc.keyframe_insert("default_value", frame=F(a) - 1); bgc.default_value = (.08, .1, .18, 1); bgc.keyframe_insert("default_value", frame=F(a))
    SUN.data.keyframe_insert("energy", frame=F(a) - 1); SUN.data.energy = .7; SUN.data.keyframe_insert("energy", frame=F(a))
    SUN.data.keyframe_insert("color", frame=F(a) - 1); SUN.data.color = (.6, .7, 1); SUN.data.keyframe_insert("color", frame=F(a))
    for t in (a + d * .35, a + d * .4, a + d * .9):  # lightning
        bgs.keyframe_insert("default_value", frame=F(t) - 1); bgs.default_value = 6; bgs.keyframe_insert("default_value", frame=F(t)); bgs.default_value = .8; bgs.keyframe_insert("default_value", frame=F(t) + 2)
    cam(a, (3.5, -3.6, 1.3), (1.5, -.6, .7), 30, focus=mycar)
    cut(mycar, a, loc=(-6, -.8, 0)); kl(mycar, a, (-6, -.8, 0)); kl(mycar, a + d * .45, (1.2, -.8, 0)); kl(mycar, a + d * .6, (1.6, -.8, 0))
    man.place(a, OFF, 0); man.place(a + d * .62, (2.0, -1.5, 0), -60); man.mood(a + d * .62, "worried")
    man.walk(a + d * .64, a + d * .9, (2.0, -1.5, 0), (2.9, -.8, 0)); man.look(a + d * .92, 0, -25)
    # 5 — no phone, no umbrella, just rain
    a, b = shot(5); d = b - a
    cam(a, (3.0, -3.8, .9), (3.0, -.7, 1.0), 40, loc2=(3.0, -3.1, .95), t2=b, focus=man.root)
    man.place(a, (3.0, -.75, 0), 0); man.mood(a, "sad")
    for arm, sg in zip(man.arms, (1, -1)): kr(arm, a, (-55, 0, sg * -35))
    man.blink(a + d * .5)
    # 6 — headlights; a young woman steps out
    a, b = shot(6); d = b - a
    cam(a, (5.6, -3.2, 1.1), (3.6, -.6, .9), 30, focus=man.root)
    man.place(a, (3.0, -.75, 0), 100); man.mood(a, "surprised")
    cut(hercar, a, loc=(12, .7, 0), rot=(0, 0, 180)); kl(hercar, a, (12, .7, 0)); kl(hercar, a + d * .45, (5.2, .7, 0))
    woman.place(a, OFF, 0); woman.place(a + d * .55, (4.4, -.3, 0), 110); hold(woman, uw, a + d * .55); kr(woman.arms[1], a + d * .55, (-35, 0, 0))
    woman.walk(a + d * .6, a + d * .95, (4.4, -.3, 0), (3.55, -.75, 0)); woman.mood(a + d * .55, "happy")
    # 7 — "you gave me this when I was nine"
    a, b = shot(7); d = b - a
    cam(a, (3.1, -2.9, 1.25), (3.27, -.73, 1.2), 38, focus=woman.root)
    man.place(a, (2.95, -.7, 0), 65); man.mood(a, "surprised")
    woman.place(a, (3.6, -.75, 0), -65); hold(woman, uw, a); kr(woman.arms[1], a, (-55, 0, 0)); woman.mood(a, "happy")
    t = a + .2
    while t < b - .3:  # she talks
        ks(woman.mouth_open, t, (1, 1, 1)); ks(woman.mouth_open, t + .12, (1, 1, .3)); t += .24
    man.mood(a + d * .8, "worried"); man.blink(a + d * .6)
    # 8 — his old blue umbrella
    a, b = shot(8); d = b - a
    cam(a, (3.25, -2.9, 1.25), (3.28, -.72, 1.35), 34, loc2=(3.25, -2.5, 1.25), t2=b, focus=man.root)
    man.mood(a, "sad"); man.look(a, 0, 15)
    # 9 — he walks home dry
    a, b = shot(9); d = b - a
    cam(a, (-1.9, -.5, 1.3), None, 34, loc2=(-4.2, -.3, 1.3), t2=b, follow=man)
    cut(hercar, a, loc=OFF); cut(mycar, a, loc=OFF)
    man.place(a, (-2.6, 2.45, .12), 90); man.mood(a, "happy")
    woman.place(a, (-2.6, 2.85, .12), 90); hold(woman, uw, a); kr(woman.arms[1], a, (-35, 0, 0)); woman.mood(a, "happy")
    man.walk(a, b, (-2.6, 2.45, .12), (-5.6, 2.45, .12)); woman.walk(a, b, (-2.6, 2.85, .12), (-5.6, 2.85, .12))
    kr(woman.arms[1], a + .02, (-35, 0, 0))
    return "He Gave His Umbrella to a Stranger Every Time It Rained"

# ------------------------------------------------------------------ home sets (story 004 upgrade: a real home + snow)
def snow(area=(0, -3, 6.5), size=(16, 14), rate=260):
    """Slow, drifting snowflakes (a particle system with no gravity and a little random drift)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.016)
    fl = bpy.context.object; assign(fl, mat((.95, .96, 1), .6, emit=.25)); fl.location = OFF
    bpy.ops.mesh.primitive_plane_add(size=1, location=area); em = bpy.context.object; em.scale = (size[0], size[1], 1)
    ps = em.modifiers.new("snow", "PARTICLE_SYSTEM").particle_system; ps.seed = 7; pst = ps.settings
    pst.count = int(rate * (DUR + 9)); pst.frame_start = -260; pst.frame_end = F(DUR); pst.lifetime = 260
    pst.normal_factor = 0; pst.object_align_factor = (0, 0, -.8); pst.effector_weights.gravity = 0
    pst.brownian_factor = .25; pst.render_type = "OBJECT"; pst.instance_object = fl
    pst.particle_size = 1; pst.size_random = .6; em.show_instancer_for_render = False; pst.use_emit_random = True
    return em

def glow_mat(col, strength):
    """A material of its own (not shared) whose glow can be animated."""
    m = bpy.data.materials.new("glow"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = strength; return m, b.inputs["Emission Strength"]

def porch_house():
    """A snowy house front with a porch, an opening door, a porch lamp that can flicker, a fence and gate."""
    H = {}
    bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 10, 0)); assign(bpy.context.object, mat((.86, .88, .95), .7))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -7.6, .006)); r = bpy.context.object; r.scale = (60, 2.6, 1); assign(r, mat((.2, .2, .23), .25))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -3.2, .008)); pth = bpy.context.object; pth.scale = (1.0, 4.4, 1); assign(pth, mat((.55, .55, .6), .5))
    wall = (.62, .42, .36)
    cube((0, 2.6, 1.55), (2.7, 2.1, 1.55), wall, bevel=.03)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.1, depth=1.7, location=(0, 2.6, 3.95), rotation=(0, 0, math.radians(45)))
    o = bpy.context.object; o.scale = (1.02, .78, 1); assign(o, mat((.95, .96, 1), .6))
    cube((1.5, 2.6, 4.2), (.25, .25, .7), (.45, .3, .25))                                   # chimney
    for wx in (-1.65, 1.65):
        cube((wx, .48, 1.6), (.45, .03, .5), (.35, .22, .15), bevel=.01)
        cube((wx, .45, 1.6), (.38, .02, .43), (1, .78, .42), bevel=0).data.materials[0] = mat((1, .78, .42), .5, emit=4)
        cube((wx, .43, 1.6), (.02, .01, .43), (.35, .22, .15), bevel=0); cube((wx, .43, 1.6), (.38, .01, .02), (.35, .22, .15), bevel=0)
    cube((0, .49, 1.15), (.5, .01, 1.05), (1, .8, .5), bevel=0).data.materials[0] = mat((.9, .6, .35), .5, emit=.5)  # doorway glow
    hinge = empty((-.46, .45, .2)); H["door"] = hinge
    cube((.46, 0, 1.0), (.46, .035, 1.0), (.55, .12, .12), parent=hinge, bevel=.02)
    sphere((.8, -.06, .95), .045, (.85, .7, .3), parent=hinge, rough=.2)
    for zz in (.55, 1.4): cube((.46, -.04, zz), (.32, .01, .3), (.45, .08, .08), parent=hinge, bevel=.02)
    wr = empty((.46, -.06, 1.55), hinge)                                                     # wreath
    bpy.ops.mesh.primitive_torus_add(major_radius=.17, minor_radius=.05, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; assign(t, mat((.1, .4, .15), .7)); t.parent = wr
    sphere((0, -.03, -.17), .04, (.85, .1, .1), parent=wr)
    cube((0, -.2, .1), (2.0, .72, .1), (.5, .38, .3))                                         # porch
    cube((0, -1.12, .05), (.7, .22, .05), (.5, .38, .3))                                      # step
    for x in (-1.85, 1.85): cyl((x, -.8, 1.4), .06, 2.5, (.92, .9, .88))
    cube((0, -.2, 2.68), (2.15, .85, .06), (.95, .96, 1))
    cube((.9, .44, 2.0), (.09, .04, .14), (.15, .15, .17))
    bm, H["bulb_e"] = glow_mat((1, .82, .5), 5)
    b = sphere((.9, .36, 1.85), (.075, .075, .09), (1, .82, .5)); assign(b, bm); H["bulb"] = b
    l = bpy.data.lights.new("porch", "POINT"); l.energy = 30; l.color = (1, .78, .45); l.shadow_soft_size = .15
    lo = bpy.data.objects.new("porch", l); sc.collection.objects.link(lo); lo.location = (.9, -.15, 1.9); H["lamp"] = l
    for x in (-1.65, 1.65):
        l = bpy.data.lights.new("win", "POINT"); l.energy = 40; l.color = (1, .75, .4)
        lo = bpy.data.objects.new("win", l); sc.collection.objects.link(lo); lo.location = (x, -.2, 1.6)
    for x in [v * .32 for v in range(-14, 15)]:                                               # picket fence with a gate
        if abs(x) < .6: continue
        cube((x, -5.4, .45), (.06, .03, .45), (.95, .94, .9), bevel=.01)
    for x0, x1 in ((-4.7, -.6), (.6, 4.7)): cube(((x0 + x1) / 2, -5.42, .55), ((x1 - x0) / 2, .02, .04), (.95, .94, .9), bevel=0)
    gate = empty((-.58, -5.4, 0)); H["gate"] = gate
    for gx in (.15, .45, .75, 1.0): cube((gx, 0, .4), (.05, .03, .4), (.95, .94, .9), parent=gate, bevel=.01)
    cube((.58, -.02, .5), (.55, .02, .04), (.95, .94, .9), parent=gate, bevel=0)
    for x, y, c in ((-7.5, 3.5, (.6, .65, .75)), (7.5, 3.5, (.75, .7, .55)), (-12.5, 5, (.7, .6, .6))):
        cube((x, y, 1.1), (1.6, 1.4, 1.1), c, bevel=.03)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.5, depth=1.2, location=(x, y, 2.8), rotation=(0, 0, math.radians(45)))
        o = bpy.context.object; o.scale = (1, .8, 1); assign(o, mat((.95, .96, 1), .6))
        for wx in (-.7, .7): cube((x + wx, y - 1.41, 1.2), (.28, .01, .3), (1, .8, .45), bevel=0).data.materials[0] = mat((1, .8, .45), .5, emit=3)
    for x, y, s_ in ((-4.6, 1.2, 1.1), (4.8, 1.6, 1.0), (-10, 9, 1.4), (11, 8, 1.3)):          # snowy pines
        cyl((x, y, .35 * s_), .12 * s_, .7 * s_, (.3, .2, .12))
        for i, (r_, z_) in enumerate(((1.0, .9), (.78, 1.6), (.52, 2.2))):
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r_ * s_, depth=1.0 * s_, location=(x, y, z_ * s_))
            o = bpy.context.object; smooth(o); assign(o, mat((.1, .3, .2), .8))
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r_ * s_ * .7, radius2=0, depth=.45 * s_, location=(x, y, (z_ + .3) * s_))
            o = bpy.context.object; smooth(o); assign(o, mat((.95, .96, 1), .7))
    return H

def dining_room(x0=40):
    """A cosy dining room: table for two, a small decorated tree, candle light, snowy window."""
    bpy.ops.mesh.primitive_plane_add(size=8, location=(x0, 0, .001)); assign(bpy.context.object, mat((.45, .28, .16), .45))
    cube((x0, 2.2, 1.6), (4, .05, 1.6), (.78, .62, .48), bevel=0)
    cube((x0 - 3, 0, 1.6), (.05, 4, 1.6), (.72, .56, .44), bevel=0)
    cube((x0 - .9, 2.14, 1.55), (.6, .02, .55), (.08, .1, .22), bevel=0).data.materials[0] = mat((.08, .12, .28), .5, emit=.6)
    for dz in (0,): cube((x0 - .9, 2.12, 1.55), (.62, .01, .03), (.95, .92, .85), bevel=0); cube((x0 - .9, 2.12, 1.55), (.03, .01, .57), (.95, .92, .85), bevel=0)
    cube((x0, 0, .74), (.95, .6, .03), (.95, .92, .86), bevel=.01)                            # table + cloth
    for dx in (-.85, .85):
        for dy in (-.5, .5): cube((x0 + dx, dy, .36), (.04, .04, .36), (.35, .2, .1), bevel=0)
    for dy, rz in ((-.95, 0), (.95, 180)):                                                    # chairs
        e = empty((x0, dy, 0)); e.rotation_euler = (0, 0, math.radians(rz))
        cube((0, 0, .44), (.28, .26, .03), (.45, .25, .12), parent=e)
        cube((0, -.25, .85), (.28, .03, .4), (.45, .25, .12), parent=e)
        for lx in (-.24, .24):
            for ly in (-.22, .22): cube((lx, ly, .22), (.025, .025, .22), (.4, .22, .1), parent=e, bevel=0)
    for dy in (-.38, .38):
        cyl((x0, dy, .78), .17, .015, (1, 1, 1), verts=24); cyl((x0, dy, .79), .1, .01, (.85, .82, .78), verts=24)
        cube((x0 + .24, dy, .775), (.012, .07, .004), (.8, .8, .82), bevel=0)
    cyl((x0, 0, .86), .03, .2, (.95, .93, .85)); sphere((x0, 0, .99), (.018, .018, .035), (1, .7, .3), emit=25)
    l = bpy.data.lights.new("candle", "POINT"); l.energy = 30; l.color = (1, .65, .3); l.shadow_soft_size = .05
    lo = bpy.data.objects.new("candle", l); sc.collection.objects.link(lo); lo.location = (x0, 0, 1.05)
    l = bpy.data.lights.new("room", "AREA"); l.energy = 120; l.size = 2.5; l.color = (1, .8, .6)
    lo = bpy.data.objects.new("room", l); sc.collection.objects.link(lo); lo.location = (x0 + .5, -.5, 3.0)
    tx, ty = x0 + 1.9, 1.5
    cyl((tx, ty, .15), .12, .3, (.6, .15, .1))
    for r_, z_ in ((.55, .6), (.42, 1.0), (.28, 1.35)):
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r_, depth=.6, location=(tx, ty, z_)); o = bpy.context.object; smooth(o); assign(o, mat((.1, .4, .18), .8))
    random.seed(5)
    for i in range(16):
        a = random.uniform(0, 6.28); z_ = random.uniform(.4, 1.45); r_ = .55 * (1.65 - z_) / 1.25 + .02
        sphere((tx + math.cos(a) * r_, ty + math.sin(a) * r_, z_), .03, random.choice(((1, .2, .2), (1, .85, .2), (.3, .6, 1))), emit=6, seg=8)
    sphere((tx, ty, 1.72), .07, (1, .85, .2), emit=8, seg=10)

def story_porch():
    global DOF
    global CLIP; CLIP = .7
    DOF = 5.6; sc.cycles.samples = 16;
    sky = world((.07, .09, .17), .9); lights(); SUN.data.energy = .8; SUN.data.color = (.6, .7, 1)
    H = porch_house(); dining_room(40); sn = snow()
    bulb_e, lamp, door, gate = H["bulb_e"], H["lamp"], H["door"], H["gate"]
    gran = Person(.9, top=(.62, .28, .42), pants=(.3, .26, .32), old=True, granny=True, shoes=(.3, .2, .15))
    son = Person(.95, top=(.15, .5, .35), pants=(.2, .2, .28), hair=(.2, .12, .06))
    man = Person(1.02, top=(.15, .5, .35), pants=(.2, .2, .28), hair=(.2, .12, .06), beard=True)
    n1 = Person(1.0, top=(.85, .45, .1), pants=(.2, .2, .3), hair=(.5, .3, .1))
    n2 = Person(.95, top=(.25, .35, .75), pants=(.25, .2, .2), hair=(.08, .05, .03), beard=True)
    nb = sphere(OFF, (.05, .05, .065), (1, .95, .8), emit=4)                                   # the new bulb, in his hand
    def light(t, on, flick=False):
        if flick:
            for i, v in enumerate((1, .1, .9, 0, .7, .05, .4, 0)):
                tt = t + i * .09
                bulb_e.default_value = 5 * v; bulb_e.keyframe_insert("default_value", frame=F(tt))
                lamp.energy = 30 * v; lamp.keyframe_insert("energy", frame=F(tt))
            return
        bulb_e.keyframe_insert("default_value", frame=F(t) - 1); lamp.keyframe_insert("energy", frame=F(t) - 1)
        bulb_e.default_value = 5 if on else 0; lamp.energy = 30 if on else 0
        bulb_e.keyframe_insert("default_value", frame=F(t)); lamp.keyframe_insert("energy", frame=F(t))
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .12, (1, 1, .3)); t += .24
        ks(p.mouth_open, t1, (0, 0, 0))
    def laugh(k, t0, t1):
        k.mood(t0, "happy"); t = t0
        while t < t1 - .3:
            kr(k.body, t, (0, 0, 0)); kr(k.body, t + .15, (12, 0, 0)); t += .3
        kr(k.body, t1, (0, 0, 0)); kr(k.arms[1], t0, (0, 0, 0)); kr(k.arms[1], t0 + .25, (-85, 0, 0)); kr(k.arms[1], t1, (-85, 0, 0))
    def door_to(t, ang, dur=.3):
        kr(door, t, [math.degrees(a) for a in door.rotation_euler]); kr(door, t + dur, (0, 0, ang))
    P = .2   # porch floor height

    # 0 — for ten years she left her porch light on
    a, b = shot(0); d = b - a
    cam(a, (1.7, -5.6, 1.55), (.2, -.1, 1.45), 32, loc2=(1.1, -3.9, 1.45), tgt2=(.2, -.1, 1.35), t2=b, focus=gran.root)
    light(a, True); gran.place(a, (.15, .05, P), 0); gran.mood(a, "neutral"); door_to(a, 95, .01)
    gran.look(a + d * .4, -20, 0, .4); gran.look(a + d * .7, 0, 0, .4); gran.blink(a + d * .55)
    # 1 — the neighbors laughed
    a, b = shot(1); d = b - a
    gran.hide(a); door_to(a, 0, .01)
    cam(a, (-2.6, -10.4, 1.3), (-.3, -6.6, 1.15), 34, focus=n1.root)
    n1.place(a, (-.8, -6.6, 0), 160); n2.place(a, (.25, -6.7, 0), -165)
    laugh(n1, a + .2, b); laugh(n2, a + .35, b)
    # 2 — her son left after a fight (years ago: a colder, bluer sky)
    a, b = shot(2); d = b - a
    n1.hide(a); n2.hide(a)
    cam(a, (2.0, -3.3, 1.3), (0, -.9, 1.0), 30, focus=son.root)
    son.place(a, (0, .25, P), 0); son.mood(a, "worried"); door_to(a, 95, .01)
    son.walk(a + .1, a + d * .32, (0, .25, P), (0, -.95, P)); son.walk(a + d * .32, a + d * .78, (0, -.95, P), (0, -4.2, 0))
    gran.place(a + d * .22, (.1, .3, P), 0); gran.mood(a + d * .22, "worried"); kr(gran.arms[1], a + d * .3, (-60, 0, 0)); kr(gran.arms[1], a + d * .6, (0, 0, 0))
    son.look(a + d * .5, 0, -10)
    gran.mood(a + d * .75, "sad"); gran.hide(a + d * .84); door_to(a + d * .84, 0, .12)
    ks(door, a + d * .84 + .12, 1); ks(door, a + d * .84 + .18, (1.0, 1.0, 1.03)); ks(door, a + d * .84 + .26, 1)
    son.hide(b - .01)
    # 3 — if he ever comes home, he'll know the door is open
    a, b = shot(3); d = b - a
    cam(a, (1.25, -2.0, 1.35), (.25, .0, 1.15), 40, loc2=(1.0, -1.6, 1.32), t2=b, focus=gran.root)
    gran.place(a, (.25, -.05, P), 15); gran.mood(a, "happy"); talk(gran, a + .2, b - .3)
    n1.place(a, (-.7, -1.7, 0), 200); n1.mood(a, "neutral")
    gran.look(a + d * .6, 0, -8, .4)
    # 4 — every Christmas, two plates; one stayed empty
    a, b = shot(4); d = b - a
    n1.hide(a)
    cam(a, (41.9, 1.75, 1.45), (40, -.45, .95), 34, loc2=(41.5, 1.4, 1.3), tgt2=(40, .1, .85), t2=b, focus=gran.root)
    gran.sit(a, (40, -.82, .02), 180); gran.mood(a, "neutral")
    for arm in gran.arms: kr(arm, a, (-55, 0, 0))
    gran.look(a + d * .45, 0, 12, .6); gran.mood(a + d * .55, "sad"); gran.blink(a + d * .8)
    # 5 — one snowy night the bulb flickered and went dark
    a, b = shot(5); d = b - a
    cam(a, (2.3, -2.3, 1.55), (.9, .36, 1.85), 36, loc2=(1.9, -1.6, 1.65), t2=b, focus=H["bulb"])
    gran.place(a, (-.5, -.2, P), -10); gran.mood(a, "neutral")
    light(a + d * .35, True, flick=True); light(a + d * .35 + .8, False)
    gran.look(a + d * .55, 0, -25, .3); gran.mood(a + d * .6, "surprised")
    # 6 — no spare bulb; she sat on the step and cried
    a, b = shot(6); d = b - a
    cam(a, (1.3, -3.3, .85), (0, -.8, .55), 34, loc2=(.9, -2.7, .8), t2=b, focus=gran.root)
    gran.sit(a, (0, -.72, -.17), 0); gran.mood(a, "sad"); gran.look(a, 0, 22, .01)
    for arm in gran.arms: kr(arm, a, (-40, 0, 0))
    t = a + .3
    while t < b - .3:
        kr(gran.body, t, (6, 0, 0)); kr(gran.body, t + .14, (12, 0, 0)); t += .28
    # 7 — footsteps in the snow; a man at the gate
    a, b = shot(7); d = b - a
    cam(a, (.85, -.1, 1.2), (-.1, -5.3, .95), 40, focus=man.root)
    gran.sit(a, (0, -.72, -.17), 0); gran.mood(a, "sad"); gran.look(a, 0, 22, .01)
    man.place(a, (-5.5, -6.6, 0), -90); man.walk(a, a + d * .55, (-5.5, -6.6, 0), (0, -6.0, 0)); man.turn(a + d * .55, a + d * .65, 0)
    kr(gate, a + d * .65, (0, 0, 0)); kr(gate, a + d * .8, (0, 0, -70))
    gran.look(a + d * .5, 0, 0, .5); gran.mood(a + d * .7, "surprised")
    # 8 — he held up a new light bulb
    a, b = shot(8); d = b - a
    cam(a, (2.0, -3.4, 1.3), (-.05, -1.45, 1.2), 34, loc2=(1.6, -2.8, 1.28), t2=b, focus=man.root)
    gran.place(a, (.05, -.55, P), 175); gran.mood(a, "surprised")
    man.place(a, (0, -1.65, 0), 0); man.mood(a, "sad")
    cut(nb, a, loc=OFF); nb.parent = man.hand
    cut(nb, a + .01, loc=(0, -.03, -.06)); kr(man.arms[1], a, (0, 0, 0)); kr(man.arms[1], a + .5, (-120, 0, 0))
    talk(man, a + d * .45, b - .2); man.mood(a + d * .6, "happy")
    gran.blink(a + d * .5); gran.mood(a + d * .9, "sad")
    # 9 — he fixes the light; they hug; the light is back
    a, b = shot(9); d = b - a
    cam(a, (1.9, -2.4, 1.6), (.65, .15, 1.6), 32, focus=man.root)
    gran.place(a, (-.55, -.45, P), -60); gran.mood(a, "happy")
    man.place(a, (.6, -.1, P), 180); man.reach(a + .1, .9, side=1, ang=-160, bend=0)
    cut(nb, a + .45, loc=OFF); light(a + .55, True)
    bs = (.075, .075, .09); ks(H["bulb"], a + .55, bs); ks(H["bulb"], a + .7, tuple(v * 1.5 for v in bs)); ks(H["bulb"], a + .9, bs)
    cam(a + d * .35, (1.6, -7.8, 1.6), (0, -.3, 1.3), 30, loc2=(2.6, -10.5, 2.0), tgt2=(0, 0, 1.6), t2=b, focus=gran.root)
    gran.place(a + d * .35, (-.12, -.35, P), -90); man.place(a + d * .35, (.2, -.35, P), 90)
    for p_ in (gran, man):
        p_.mood(a + d * .35, "happy")
        for arm, sg in zip(p_.arms, (1, -1)): kr(arm, a + d * .35, (-80, 0, sg * -25))
    return "She Left Her Porch Light On Every Night for 10 Years"

# ------------------------------------------------------------------ gym set (Underestimated U1; upgrade: real mirrors + lip-flap talking)
def mirror_mat():
    m = bpy.data.materials.new("mirror"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (.9, .92, .95, 1); b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = .04
    return m

def barbell(loc, length=2.0, plates=0, parent=None, rot=(0, 90, 0)):
    e = empty(loc, parent)
    cyl((0, 0, 0), .022, length, (.75, .75, .78), rot=rot, parent=e, verts=12)
    for sx in (-1, 1):
        cyl((sx * (length / 2 - .25), 0, 0), .04, .05, (.6, .6, .62), rot=rot, parent=e, verts=12)
        for k in range(plates):
            cyl((sx * (length / 2 - .32 - k * .06), 0, 0), .22 - k * .02, .05, (.08, .08, .09), rot=rot, parent=e, verts=24)
    return e

def gym():
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 2, 0)); assign(bpy.context.object, mat((.12, .12, .13), .8))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.6, .004)); o = bpy.context.object; o.scale = (6, 3.2, 1); assign(o, mat((.25, .22, .2), .7))
    cube((0, 4.2, 2.2), (8, .1, 2.2), (.72, .72, .74), bevel=0)
    cube((-6, 2, 2.2), (.1, 5, 2.2), (.68, .68, .7), bevel=0)
    m = cube((0, 4.08, 1.3), (5, .02, .9), (.9, .9, .9), bevel=0); assign(m, mirror_mat())
    cube((0, 4.06, 2.35), (8, .03, .12), (.95, .55, .05), bevel=0)
    text("IRON HOUSE", (0, 4.05, 3.0), .5, (.1, .1, .12)).rotation_euler = (math.radians(90), 0, 0)
    for x in (-.95, .15):                                                                       # Leo's rack
        cube((x, 2.6, 1.1), (.05, .05, 1.1), (.15, .15, .17), bevel=.005)
        cube((x, 2.52, 1.3), (.04, .06, .02), (.6, .6, .62), bevel=0)
    for x in (1.05, 2.15):                                                                      # the lifter's rack
        cube((x, 2.6, 1.1), (.05, .05, 1.1), (.15, .15, .17), bevel=.005)
    cube((1.6, 2.6, 2.2), (.6, .05, .05), (.15, .15, .17), bevel=.005)
    for i in range(7):                                                                          # dumbbell rack
        x = -4.6 + i * .42
        for sx in (-.12, .12): cyl((x + sx, 3.7, .75), .07, .06, (.08, .08, .09), rot=(0, 90, 0), verts=16)
        cyl((x, 3.7, .75), .015, .24, (.7, .7, .72), rot=(0, 90, 0), verts=8)
    cube((-3.3, 3.7, .6), (1.6, .2, .04), (.15, .15, .17), bevel=0)
    cube((3.6, 1.6, .25), (.7, .2, .05), (.12, .12, .14)); cube((3.6, 1.6, .12), (.06, .06, .12), (.2, .2, .22), bevel=0)
    cube((-6, -.2, 1.1), (.04, .55, 1.1), (.3, .3, .32), bevel=0)                              # door frame (left wall)
    for x, y in ((-2.5, 1), (2.5, 1), (0, -1.5), (-4, 2.5)):
        l = bpy.data.lights.new("gl", "AREA"); l.energy = 170; l.size = 1.6; l.color = (1, .97, .92)
        lo = bpy.data.objects.new("gl", l); sc.collection.objects.link(lo); lo.location = (x, y, 4.2)

def story_gym():
    global DOF
    DOF = 4.0; sc.cycles.samples = 16
    world((.55, .55, .58), .6); gym()
    leo = Person(.98, top=(.55, .55, .58), pants=(.18, .18, .2), hair=(.04, .035, .03), shoes=(.95, .95, .95))
    for x, z in ((-.1, .42), (.1, .41), (0, .44), (-.17, .37), (.17, .36)): sphere((x, -.02, z), .06, (.04, .035, .03), parent=leo.head)  # curls
    sphere((0, .17, .2), (.2, .08, .16), (.5, .5, .53), parent=leo.head)                      # hood
    lif = Person(1.0, top=(.1, .55, .9), pants=(.15, .15, .18), hair=(.85, .62, .25))
    ch = Person(1.12, top=(.85, .1, .12), pants=(.1, .1, .12), hair=(.12, .07, .04), beard=True)
    cyl((0, 0, ch.hip + .1), .215, .12, (.25, .15, .08), parent=ch.body)                       # lifting belt
    cube((0, -.21, ch.hip + .1), (.07, .02, .05), (.9, .75, .2), parent=ch.body, bevel=.01)
    med = cyl((0, -.17, ch.hip + .28), .065, .015, (1, .8, .2), rot=(90, 0, 0), parent=ch.body)
    for x in (-.06, .06): cyl((x, -.13, ch.hip + .45), .012, .32, (.85, .1, .12), rot=(0, x * 300, 0), parent=ch.body, verts=6)
    ebar = barbell((-.4, 2.47, 1.36), 1.5)                                                     # Leo's empty bar, on the rack
    hbar = barbell((1.6, 2.47, 1.36), 2.0, plates=3)                                          # the lifter's heavy bar
    plate = cyl(OFF, .24, .05, (.08, .08, .09), rot=(0, 90, 0), verts=24)
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    L0, LR = (-.45, 1.7, 0), 25
    # 1 — "want me to show you how the bar works?"
    a, b = shot(0); d = b - a; ln = LINES[0]
    cam(a, (2.0, -1.2, 1.4), (.15, 1.55, 1.05), 32, loc2=(1.6, -.6, 1.35), tgt2=(.15, 1.6, 1.05), t2=b, focus=leo.root)
    leo.place(a, L0, LR); leo.mood(a, "neutral")
    lif.place(a, (2.4, .4, 0), -60); lif.walk(a, a + .9, (2.4, .4, 0), (.75, 1.35, 0)); lif.turn(a + .9, a + 1.1, -55)
    lif.mood(a, "happy"); talk(lif, ln["start"], ln["end"])
    leo.reach(a + .2, 1.2, side=1, ang=-70, bend=0)
    leo.look(a + 1.1, 35, 0, .3)
    # 2 — "start light. everyone starts somewhere." (he loads a plate; Leo nods)
    a, b = shot(1); d = b - a; ln = LINES[1]
    cam(a, (1.75, -.1, 1.35), (.95, 1.65, 1.12), 38, loc2=(1.65, .1, 1.33), t2=b, focus=lif.root)
    lif.place(a, (1.05, 1.6, 0), -175); lif.mood(a, "happy")
    cut(plate, a, loc=(.95, 2.2, .24)); kl(plate, a + .3, (.95, 2.2, .24)); kl(plate, a + 1.0, (.98, 2.47, 1.36))
    cut(plate, a + 1.05, loc=OFF); lif.reach(a + .2, 1.0, side=1, ang=-50, bend=25)
    lif.turn(a + 1.1, a + 1.35, -30); talk(lif, ln["start"], ln["end"])
    leo.place(a, L0, LR); leo.look(a + d * .55, 20, 12, .2); leo.look(a + d * .65, 20, 0, .2)
    # 3 — the champion walks in: "Coach! Sorry I'm late."
    a, b = shot(2); d = b - a; ln = LINES[2]
    cam(a, (.4, -1.3, 1.45), (-2.2, .9, 1.15), 40, loc2=(.2, -.9, 1.42), tgt2=(-1.5, 1.3, 1.15), t2=b, focus=ch.root)
    leo.place(a, L0, LR - 60); lif.place(a, (.75, 1.35, 0), -55); lif.mood(a, "happy")
    ch.place(a, (-5.5, -.2, 0), 70); ch.walk(a, a + d * .6, (-5.5, -.2, 0), (-1.35, 1.3, 0)); ch.turn(a + d * .6, a + d * .7, 70)
    ch.mood(a, "happy"); talk(ch, ln["start"], ln["end"]); ch.reach(a + d * .72, .6, side=1, ang=-80, bend=0)
    leo.mood(a + d * .6, "happy"); leo.reach(a + d * .72, .6, side=0, ang=-80, bend=0)
    # 4 — close-up of the lifter. silence.
    a, b = shot(3); d = b - a
    rz = math.radians(-55); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (.75 + hx * 1.5, 1.35 + hy * 1.5, 1.18), (.75, 1.35, 1.1), 50, loc2=(.75 + hx * 1.25, 1.35 + hy * 1.25, 1.17), t2=b, focus=lif.root)
    lif.place(a, (.75, 1.35, 0), -55); lif.mood(a, "happy"); lif.mood(a + d * .3, "neutral", .5); lif.mood(a + d * .65, "worried", .4)
    lif.blink(a + d * .5); lif.look(a + d * .2, -25, 0, .5)
    # 5 — Leo hands the champion the empty bar: "Everyone starts somewhere."
    a, b = shot(4); d = b - a; ln = LINES[4]
    rz = math.radians(LR); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (-.45 + hx * 2.1, 1.7 + hy * 2.1, 1.3), (-.6, 1.7, 1.1), 36, loc2=(-.45 + hx * 1.8, 1.7 + hy * 1.8, 1.28), t2=b, focus=leo.root)
    leo.place(a, L0, LR); ch.place(a, (-1.45, 1.55, 0), 110); ch.mood(a, "happy"); lif.hide(a)
    cut(ebar, a, loc=OFF); sb = barbell((0, 0, 0), 1.5, parent=leo.hand); sb.location = (0, -.04, -.02)
    ks(sb, a - .1, 0); ks(sb, a, 1)
    leo.mood(a, "neutral"); talk(leo, ln["start"], ln["end"]); leo.mood(ln["end"], "happy")
    kr(leo.arms[1], a, (-45, 0, 0)); kr(leo.arms[1], a + .9, (-75, 0, 25))
    return "They Thought He Was a Beginner at the Gym"

# ------------------------------------------------------------------ airport set (Underestimated U2)
def airplane(loc, s=1.0, col=(.95, .95, .97), tail=(.1, .25, .6)):
    e = empty(loc); e.scale = (s, s, s)
    cyl((0, 0, 0), .9, 9.0, col, rot=(0, 90, 0), parent=e, verts=32)
    sphere((4.5, 0, 0), (1.3, .9, .9), col, parent=e)
    sphere((-4.5, 0, .15), (1.6, .75, .75), col, parent=e)
    cube((4.6, -.62, .35), (.45, .3, .2), (.1, .15, .25), parent=e, bevel=.08)               # cockpit window
    cube((.3, 0, -.35), (1.4, 5.5, .08), col, parent=e, bevel=.04, rot=(0, 0, -18))          # wings
    cube((-5.0, 0, 1.3), (.9, .08, 1.1), tail, parent=e, bevel=.04, rot=(0, -25, 0))          # tail fin
    cube((-5.1, 0, .4), (.5, 1.8, .05), col, parent=e, bevel=.03)
    for k in range(14):
        sphere((3.2 - k * .5, -.89, .25), (.09, .02, .12), (.15, .2, .3), parent=e)
    cyl((0, 0, -.25), .92, 9.0, tail, rot=(0, 90, 0), parent=e, verts=32).scale = (1, .3, 1.01)
    for y in (-2.2, 2.2): cyl((.6, y, -.85), .32, 1.4, (.75, .75, .78), rot=(0, 90, 0), parent=e)
    return e

def airport():
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 2, 0)); assign(bpy.context.object, mat((.82, .8, .76), .15))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(.2, 2.0, .004)); o = bpy.context.object; o.scale = (1.3, 5, 1); assign(o, mat((.15, .2, .45), .6))  # priority carpet
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 30, -.3)); assign(bpy.context.object, mat((.4, .4, .42), .7))          # tarmac outside
    for x in [i * 1.6 for i in range(-6, 7)]: cube((x, 5.0, 2.0), (.06, .12, 2.0), (.85, .86, .9), bevel=0)   # window wall mullions
    cube((0, 5.0, .15), (10, .15, .15), (.85, .86, .9), bevel=0); cube((0, 5.0, 4.0), (10, .15, .1), (.85, .86, .9), bevel=0)
    cube((0, 2, 4.4), (12, 8, .1), (.95, .95, .96), bevel=0)                                 # ceiling
    for x in (-4.5, 0, 4.5):
        l = bpy.data.lights.new("al", "AREA"); l.energy = 300; l.size = 2.5
        lo = bpy.data.objects.new("al", l); sc.collection.objects.link(lo); lo.location = (x, 1.5, 4.3)
    cube((1.8, 3.6, .55), (1.0, .35, .55), (.25, .3, .4), bevel=.03)                         # gate desk
    cube((1.8, 3.62, 2.3), (.75, .04, .3), (.1, .12, .2), bevel=.02)
    text("GATE 12", (1.8, 3.57, 2.3), .32, (1, .8, .2)).rotation_euler = (math.radians(90), 0, 0)
    sgn = text("PRIORITY", (.2, 3.0, 1.35), .16, (1, .85, .3)); sgn.rotation_euler = (math.radians(90), 0, 0)
    cube((.2, 3.02, 1.35), (.42, .02, .12), (.12, .15, .35), bevel=0)
    for x in (-.9, 1.3):                                                                       # queue posts + belts
        for y in (.0, 1.0, 2.0, 3.0):
            cyl((x, y, .45), .035, .9, (.75, .75, .8)); cyl((x, y, .02), .14, .04, (.3, .3, .32))
        cube((x, 1.5, .85), (.015, 1.5, .03), (.15, .2, .55) if x > 0 else (.55, .15, .15), bevel=0)
    for k in range(6):                                                                         # seats
        cube((-4.5 + k * .62, 3.9, .42), (.27, .27, .05), (.2, .25, .35)); cube((-4.5 + k * .62, 4.15, .7), (.27, .05, .3), (.2, .25, .35))
    cube((-3.0, 3.9, .2), (1.9, .25, .2), (.6, .6, .62), bevel=0)
    airplane((3.0, 11, 2.3), 1.0)
    cube((4.6, 7.5, 2.0), (.8, 2.5, .9), (.8, .8, .82), bevel=.05)                           # jet bridge

def captain_hat(parent=None, loc=(0, 0, 0)):
    e = empty(loc, parent)
    cyl((0, 0, .06), .2, .12, (.97, .97, .98), parent=e, r2=.23)
    cyl((0, 0, .0), .19, .05, (.08, .08, .12), parent=e)
    cube((0, -.19, .0), (.15, .08, .012), (.08, .08, .12), parent=e, bevel=.02, rot=(-12, 0, 0))
    sphere((0, -.2, .07), (.05, .015, .035), (1, .8, .2), parent=e)
    return e

def story_airport():
    global DOF
    DOF = 4.0; sc.cycles.samples = 16
    world((.65, .8, 1.0), 1.2); lights(); SUN.data.energy = 2.6
    airport()
    sam = Person(1.0, top=(.45, .3, .18), pants=(.28, .27, .3), hair=(.72, .72, .74), beard=True)
    cube((0, .19, sam.hip + .3), (.15, .08, .18), (.2, .35, .3), parent=sam.body)                 # backpack
    for x in (-.11, .11): cube((x, -.09, sam.hip + .35), (.02, .05, .17), (.2, .35, .3), parent=sam.body, bevel=0)
    cup = cyl((0, -.03, -.06), .05, .14, (.95, .93, .88), parent=sam.hand, r2=.06); cyl((0, -.03, .02), .061, .03, (.35, .2, .1), parent=sam.hand)
    suit = Person(1.02, top=(.12, .15, .28), pants=(.12, .15, .28), hair=(.3, .18, .08))
    cube((0, -.16, suit.hip + .35), (.03, .02, .14), (.7, .1, .1), parent=suit.body, bevel=0)   # tie
    tkt = cube((0, -.06, -.04), (.08, .005, .05), (1, .8, .2), parent=suit.hand, bevel=0)
    att = Person(.96, top=(.12, .15, .32), pants=(.12, .15, .32), hair=(.1, .06, .03), pigtails=False)
    sphere((0, .14, .28), .1, (.1, .06, .03), parent=att.head)                                   # bun
    cube((0, -.15, att.hip + .5), (.09, .03, .03), (.85, .15, .15), parent=att.body, bevel=.01)  # scarf
    hat_a = captain_hat(att.hand, (0, -.12, .0)); hat_a.scale = (0, 0, 0)
    hat_s = captain_hat(sam.head, (0, .0, .37)); hat_s.scale = (0, 0, 0)
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    S0, SR_ = (-.35, 1.4, 0), 35
    U0, UR = (.6, 1.75, 0), -70
    U3 = (1.75, 1.6, 0)
    # 1 — "Sir, I think economy is that line over there."
    a, b = shot(0); ln = LINES[0]
    cam(a, (2.3, -1.6, 1.45), (.1, 1.6, 1.1), 32, loc2=(1.9, -1.0, 1.42), t2=b, focus=sam.root)
    sam.place(a, S0, SR_ - 40); sam.mood(a, "neutral"); kr(sam.arms[1], a, (-55, 0, 0))
    suit.place(a, U0, UR); suit.mood(a, "happy"); talk(suit, ln["start"], ln["end"])
    suit.reach(a + .2, .7, side=1, ang=-70, bend=0); kr(suit.arms[0], a + 1.3, (0, -60, -30)); kr(suit.arms[0], b - .2, (0, -60, -30))
    sam.turn(a + .5, a + .9, SR_)
    # 2 — "This one's priority. You might lose your seat." (Sam sips his coffee)
    a, b = shot(1); ln = LINES[1]
    cam(a, (.15, -.7, 1.35), (.1, 1.55, 1.15), 36, loc2=(.12, -.45, 1.33), t2=b, focus=suit.root)
    sam.place(a, S0, SR_); suit.place(a, U0, UR); suit.mood(a, "happy"); talk(suit, ln["start"], ln["end"])
    kr(suit.arms[1], a, (0, 0, 0)); kr(suit.arms[1], a + .4, (-110, 0, 15)); kr(suit.arms[1], b, (-110, 0, 15))
    kr(sam.arms[1], a, (-55, 0, 0)); kr(sam.arms[1], a + d_(a, b) * .45, (-125, 0, -20)); kr(sam.arms[1], a + d_(a, b) * .7, (-125, 0, -20)); kr(sam.arms[1], a + d_(a, b) * .85, (-55, 0, 0))
    # 3 — the attendant: "Captain, the plane is ready for you."
    a, b = shot(2); ln = LINES[2]
    cam(a, (1.7, -.4, 1.4), (.15, 2.3, 1.1), 42, loc2=(1.5, -.1, 1.38), t2=b, focus=att.root)
    sam.place(a, S0, SR_); suit.place(a, U0, UR); suit.walk(a + .1, a + .6, U0, U3); suit.turn(a + .6, a + .8, -40); suit.mood(a, "neutral")
    att.place(a, (2.9, 3.1, 0), -120); att.walk(a, a + 1.0, (2.9, 3.1, 0), (0, 2.45, 0)); att.turn(a + 1.0, a + 1.2, -20)
    att.mood(a, "happy"); talk(att, ln["start"], ln["end"]); ks(hat_a, a, 1)
    kr(att.arms[1], a + 1.2, (0, 0, 0)); kr(att.arms[1], a + 1.5, (-45, 0, 25)); kr(att.arms[1], b, (-45, 0, 25))
    sam.turn(a + .9, a + 1.2, 20); kr(sam.arms[1], a, (-55, 0, 0))
    # 4 — close-up on the man in the suit. silence.
    a, b = shot(3)
    rz = math.radians(-40); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (U3[0] + hx * 1.5, U3[1] + hy * 1.5, 1.2), (U3[0], U3[1], 1.12), 50, loc2=(U3[0] + hx * 1.25, U3[1] + hy * 1.25, 1.19), t2=b, focus=suit.root)
    suit.place(a, U3, -40); suit.mood(a, "neutral"); suit.mood(a + .5, "worried", .5); suit.blink(a + 1.0)
    kr(suit.arms[1], a, (-110, 0, 15)); kr(suit.arms[1], a + 1.2, (-20, 0, 0)); suit.look(a + .3, 25, 5, .5)
    att.place(a, (0, 2.45, 0), -20); ks(hat_a, a, 1)
    # 5 — Sam puts on the hat: "Don't lose your seat."
    a, b = shot(4); ln = LINES[4]
    rz = math.radians(SR_); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (S0[0] + hx * 2.0, S0[1] + hy * 2.0, 1.3), (S0[0], S0[1], 1.15), 36, loc2=(S0[0] + hx * 1.7, S0[1] + hy * 1.7, 1.28), t2=b, focus=sam.root)
    sam.place(a, S0, SR_); att.place(a, (0, 2.45, 0), -20); suit.hide(a); ks(hat_a, a, 0)
    kr(sam.arms[0], a, (0, 0, 0)); kr(sam.arms[0], a + .35, (-160, 0, 20)); kr(sam.arms[0], a + .8, (0, 0, 0))
    ks(hat_s, a, 0); ks(hat_s, a + .45, 1.1); ks(hat_s, a + .6, 1)
    sam.mood(a, "neutral"); talk(sam, ln["start"], ln["end"]); sam.mood(ln["end"] - .1, "happy")
    return "They Thought He Was in the Wrong Line"

def d_(a, b): return b - a

# ------------------------------------------------------------------ sweeper story (Part 1) — shops, a broom, a coder's room, a time-lapse
def storefront(x, name, col, awning=(.85, .2, .2), y=4.6):
    cube((x, y + .6, 1.4), (1.4, .6, 1.4), col, bevel=.03)
    cube((x, y + .02, .9), (.95, .02, .55), (.65, .8, .9), bevel=0).data.materials[0] = mat((1, .9, .7), .3, emit=1.2)
    cube((x + 1.05, y - .01, .9), (.25, .03, .9), (.35, .22, .12), bevel=.01)
    for k in range(7):
        cube((x - 1.2 + k * .4, y - .35, 2.05), (.2, .4, .03), awning if k % 2 == 0 else (.95, .95, .95), bevel=0, rot=(-25, 0, 0))
    t = text(name, (x, y - .02, 2.55), .32, (1, 1, 1)); t.rotation_euler = (math.radians(90), 0, 0)
    cube((x, y, 2.55), (1.0, .015, .22), (.15, .15, .2), bevel=0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, (y + 3.2) / 2, .12)); o = bpy.context.object
    o.scale = (2.9, y - 3.2, 1); assign(o, mat((.6, .58, .55), .7))

def broom(parent, loc=(0, -.03, -.02)):
    e = empty(loc, parent)
    cyl((0, 0, -.15), .018, 1.3, (.55, .35, .15), parent=e, verts=8)
    cube((0, 0, -.82), (.16, .05, .08), (.85, .7, .3), parent=e, bevel=.02)
    return e

def study_room(x0=60):
    bpy.ops.mesh.primitive_plane_add(size=6, location=(x0, 0, .001)); assign(bpy.context.object, mat((.3, .22, .16), .6))
    cube((x0, 2.0, 1.5), (3, .05, 1.5), (.45, .5, .55), bevel=0); cube((x0 - 1.6, 0, 1.5), (.05, 3, 1.5), (.42, .47, .52), bevel=0)
    cube((x0 + 2.2, 0, 1.5), (.05, 3, 1.5), (.42, .47, .52), bevel=0); cube((x0, -2.6, 1.5), (3, .05, 1.5), (.42, .47, .52), bevel=0)
    cube((x0, 0, 3.0), (3, 3, .05), (.4, .4, .42), bevel=0)
    win_m, win_e = glow_mat((.1, .14, .3), 1.0)
    w = cube((x0 - .9, 1.94, 1.6), (.45, .02, .45), (.1, .1, .2), bevel=0); assign(w, win_m)
    cube((x0 - .9, 1.92, 1.6), (.47, .01, .02), (.9, .9, .9), bevel=0); cube((x0 - .9, 1.92, 1.6), (.02, .01, .47), (.9, .9, .9), bevel=0)
    cube((x0, 1.0, .72), (.75, .4, .03), (.45, .3, .18), bevel=.01)                                   # desk
    for dx in (-.7, .7):
        for dy in (.65, 1.35): cube((x0 + dx, dy, .36), (.03, .03, .36), (.35, .22, .12), bevel=0)
    cube((x0, 1.05, .76), (.28, .19, .012), (.2, .2, .22), bevel=.005)                                # laptop base
    lid = cube((x0, 1.24, .94), (.28, .012, .18), (.2, .2, .22), bevel=.005, rot=(-12, 0, 0))
    scr = cube((x0, 1.225, .94), (.25, .005, .155), (.4, .7, 1), bevel=0, rot=(-12, 0, 0)); assign(scr, mat((.45, .75, 1), .3, emit=3.5))
    l = bpy.data.lights.new("scr", "AREA"); l.energy = 70; l.size = .5; l.color = (.6, .8, 1)
    lo = bpy.data.objects.new("scr", l); sc.collection.objects.link(lo); lo.location = (x0, 1.0, .98); lo.rotation_euler = (math.radians(-80), 0, 0)
    l = bpy.data.lights.new("desk", "POINT"); l.energy = 45; l.color = (1, .7, .4)
    lo = bpy.data.objects.new("desk", l); sc.collection.objects.link(lo); lo.location = (x0 + .6, 1.1, 1.3)
    cyl((x0 + .6, 1.15, .9), .02, .35, (.2, .2, .2)); cyl((x0 + .6, 1.15, 1.1), .1, .1, (.9, .6, .2), r2=.04)
    e = empty((x0, -.05, 0)); cube((0, 0, .44), (.25, .24, .03), (.3, .3, .35), parent=e); cube((0, -.24, .8), (.25, .03, .35), (.3, .3, .35), parent=e)
    cups = []
    for k in range(10):
        c = cyl((x0 - .62 + (k % 5) * .1, .8 + (k // 5) * .12, .8), .035, .09, (.95, .93, .88), r2=.042); c.scale = (0, 0, 0); cups.append(c)
    return win_e, cups

def story_sweeper1():
    global DOF
    DOF = 4.0; sc.cycles.samples = 16
    sky = world((.6, .78, 1.0), 1.0); lights(); SUN.data.energy = 3.4; SUN.data.color = (1, .9, .75)
    street(night_windows=False)
    storefront(-1.3, "CORNER SHOP", (.9, .85, .7)); storefront(9.0, "BAKERY", (.95, .8, .75), awning=(.95, .6, .2))
    win_e, cups = study_room(60)
    sw = Person(1.0, top=(1, .5, .1), pants=(.25, .3, .45), hair=(.1, .07, .05), shoes=(.35, .3, .28))
    cube((0, -.155, sw.hip + .32), (.16, .01, .025), (.9, .9, .5), parent=sw.body, bevel=0)          # reflective stripe
    for x in (-.06, .06): sphere((x, -.1, -.39), (.03, .03, .02), (.9, .75, .65), parent=sw.legs[0 if x < 0 else 1])   # holes in his shoes
    br = broom(sw.hand)
    own = Person(1.05, top=(.95, .95, .95), pants=(.3, .3, .32), hair=(.55, .55, .55), beard=True)
    sui = Person(1.0, top=(.15, .15, .2), pants=(.15, .15, .2), hair=(.25, .15, .08))
    k1 = Person(.68, top=(.2, .7, .3), pants=(.2, .25, .5), hair=(.85, .6, .2), kid=True)
    k2 = Person(.65, top=(.8, .3, .6), pants=(.25, .2, .3), hair=(.1, .06, .03), kid=True, pigtails=True)
    gran = Person(.9, top=(.95, .82, .65), pants=(.4, .3, .3), old=True, granny=True)
    rich = Person(1.02, top=(.06, .06, .08), pants=(.06, .06, .08), hair=(.1, .07, .05))
    cube((0, -.16, rich.hip + .35), (.03, .02, .14), (.75, .6, .2), parent=rich.body, bevel=0)
    shades = empty((0, 0, 0), rich.head)
    for x in (-.075, .075): sphere((x, -.2, .225), (.068, .025, .05), (.02, .02, .03), parent=shades, rough=.1)
    cube((0, -.215, .235), (.04, .01, .008), (.02, .02, .03), parent=shades, bevel=0)
    bread = sphere(OFF, (.11, .06, .05), (.8, .5, .2)); 
    leaves = [sphere(( -.2 + random.uniform(-.25, .25), 2.25 + random.uniform(-.15, .15), .14), (.05, .04, .012),
                     random.choice(((.85, .45, .1), (.7, .3, .08), (.9, .65, .15))), seg=8) for _ in range(22)]
    blk = car((.05, .05, .06))
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    def sweep(t0, t1):
        t = t0
        while t < t1 - .3:
            kr(sw.arms[1], t, (-40, 0, -15)); kr(sw.arms[1], t + .3, (-40, 0, 20)); t += .6
            kr(sw.body, t - .6, (0, 0, -6)); kr(sw.body, t - .3, (0, 0, 6))
    def laugh(k, t0, t1):
        k.mood(t0, "happy"); t = t0
        while t < t1 - .3:
            kr(k.body, t, (0, 0, 0)); kr(k.body, t + .15, (12, 0, 0)); t += .3
        kr(k.body, t1, (0, 0, 0)); kr(k.arms[1], t0, (0, 0, 0)); kr(k.arms[1], t0 + .25, (-85, 0, 0)); kr(k.arms[1], t1, (-85, 0, 0))
    SP = (-.2, 2.45, .12)
    # 0 — every morning he swept the same street
    a, b = shot(0); d = b - a
    cam(a, (1.3, .2, .75), (-.2, 2.45, .95), 30, loc2=(.8, .9, .85), t2=b, focus=sw.root)
    sw.place(a, SP, 20); sw.mood(a, "neutral"); sweep(a, b); sw.blink(a + d * .6)
    own.place(a, (-1.3, 4.25, .12), 10); own.mood(a, "worried"); kr(own.arms[1], a + d * .5, (-80, 0, 0))
    # 1 — the shop owner yells; a man in a suit walks through the pile
    a, b = shot(1); d = b - a; ln = LINES[1]
    cam(a, (-2.2, -.2, 1.4), (-.75, 3.3, 1.0), 26, loc2=(-1.9, .2, 1.38), t2=b, focus=own.root)
    sw.place(a, SP, 20); sw.mood(a, "sad"); own.place(a, (-1.3, 4.25, .12), 160); own.mood(a, "worried")
    for br_ in own.brows: kr(br_, a, (0, 0, 0))
    talk(own, ln["start"], ln["start"] + d * .45)
    for i in range(4): kr(own.arms[1], a + .2 + i * .3, (-95 if i % 2 else -60, 0, 0))
    sui.place(a, (-4.5, 2.35, .12), 90); sui.walk(a + d * .4, b, (-4.5, 2.35, .12), (3.5, 2.35, .12)); sui.mood(a, "neutral")
    tp = a + d * .4 + (b - a - d * .4) * (4.3 / 8.0)
    random.seed(9)
    for lf in leaves:
        p0 = tuple(lf.location); kl(lf, tp, p0)
        kl(lf, tp + .5, (p0[0] + random.uniform(.4, 1.6), p0[1] + random.uniform(-.8, .8), .14 + random.uniform(.2, .5)))
        kl(lf, tp + 1.0, (p0[0] + random.uniform(1.0, 2.4), p0[1] + random.uniform(-1.2, 1.0), .135))
    # 2 — kids laugh at his torn shoes
    a, b = shot(2); d = b - a
    cam(a, (2.2, .4, .9), (.3, 2.45, .65), 34, loc2=(1.8, .8, .9), t2=b, focus=sw.root)
    sw.place(a, SP, 60); sw.mood(a, "sad"); sw.look(a + .4, 0, 28, .4); own.hide(a); sui.hide(a)
    k1.place(a, (1.0, 2.25, .12), -100); k2.place(a, (1.35, 2.65, .12), -110); laugh(k1, a + .2, b); laugh(k2, a + .4, b)
    # 3 — the old lady at the bakery gives him warm bread
    a, b = shot(3); d = b - a
    k1.hide(a); k2.hide(a)
    cam(a, (7.5, 1.0, 1.4), (8.8, 3.8, 1.1), 32, loc2=(7.7, 1.3, 1.37), t2=b, focus=gran.root)
    gran.place(a, (9.1, 4.05, .12), -150); gran.mood(a, "happy")
    sw.place(a, (8.45, 3.35, .12), 40); sw.mood(a, "neutral"); cut(br, a, s=0)
    bread.parent = None; cut(bread, a, loc=(9.0, 3.8, 1.0))
    kl(bread, a + d * .25, (9.0, 3.8, 1.0)); kl(bread, a + d * .45, (8.7, 3.55, 1.0))
    gran.reach(a + d * .1, d * .4, side=1, ang=-70, bend=10); sw.reach(a + d * .3, d * .35, side=1, ang=-60, bend=0)
    sw.mood(a + d * .5, "happy"); kl(bread, a + d * .65, (8.55, 3.45, .85))
    # 4 — at night, a tiny room; he writes code until sunrise
    a, b = shot(4); d = b - a
    cut(bread, a, loc=OFF)
    cam(a, (61.5, .9, 1.2), (60, .05, 1.0), 32, loc2=(61.2, .75, 1.17), t2=b, focus=sw.root)
    sw.sit(a, (60, -.05, .02), 180); sw.mood(a, "neutral")
    t = a
    while t < b - .2:
        kr(sw.arms[0], t, (-62, 0, 0)); kr(sw.arms[1], t, (-58, 0, 0)); kr(sw.arms[0], t + .1, (-58, 0, 0)); kr(sw.arms[1], t + .1, (-62, 0, 0)); t += .2
    sw.blink(a + d * .5); sw.look(a + d * .3, 0, 10, .3)
    # 5 — three years, every night (time-lapse: the window flips day/night, cups pile up)
    a, b = shot(5); d = b - a
    cam(a, (61.6, -1.6, 1.7), (60, 1.0, 1.05), 28, loc2=(61.3, -1.1, 1.55), t2=b, focus=sw.root)
    sw.sit(a, (60, -.05, .02), 180)
    n = 8
    for i in range(n):
        t = a + d * i / n
        win_e.default_value = 1.0; win_e.keyframe_insert("default_value", frame=F(t))
        win_e.default_value = 12.0 if i % 2 else 1.0; win_e.keyframe_insert("default_value", frame=F(t + d / n * .5))
    for i, c in enumerate(cups): ks(c, a + d * (i + .5) / len(cups) - .02, 0); ks(c, a + d * (i + .5) / len(cups), 1)
    t = a
    while t < b - .2:
        kr(sw.arms[0], t, (-62, 0, 0)); kr(sw.arms[1], t, (-58, 0, 0)); kr(sw.arms[0], t + .1, (-58, 0, 0)); kr(sw.arms[1], t + .1, (-62, 0, 0)); t += .2
    # 6 — one morning he didn't come; the broom leans on the lamp post
    a, b = shot(6); d = b - a
    sw.hide(a); bk = broom(None, (6.25, 2.2, 1.0)); bk.rotation_euler = (0, math.radians(12), 0); ks(bk, a - .05, 0); ks(bk, a, 1)
    cam(a, (.8, -.2, 1.3), (-1.3, 4.0, 1.1), 32, loc2=(.5, .3, 1.28), t2=b, focus=own.root)
    own.place(a, (-1.3, 4.25, .12), 0); own.mood(a, "neutral"); own.look(a + d * .2, -40, 0, .4); own.look(a + d * .55, 40, 0, .4); own.look(a + d * .85, 0, 0, .3)
    own.mood(a + d * .6, "worried")
    # 7 — a black car stops; a man in a perfect suit steps out
    a, b = shot(7); d = b - a
    cam(a, (1.8, .1, .35), (-.4, 2.0, 1.1), 26, loc2=(1.5, .3, .4), t2=b, focus=rich.root)
    cut(blk, a, loc=(-12, 1.2, 0)); kl(blk, a, (-12, 1.2, 0)); kl(blk, a + d * .45, (-1.2, 1.2, 0))
    rich.place(a, OFF); rich.place(a + d * .55, (-.55, 1.95, .12), 180 - 30); rich.mood(a + d * .55, "neutral")
    rich.walk(a + d * .6, a + d * .95, (-.55, 1.95, .12), (-.5, 2.85, .12)); own.place(a, (-1.3, 4.25, .12), 0)
    # 8 — the shop owner runs to shake his hand… and freezes
    a, b = shot(8); d = b - a
    cam(a, (1.1, 1.55, 1.45), (-.95, 3.7, 1.15), 40, focus=own.root)
    rich.place(a, (-.5, 2.85, .12), 160); own.place(a, (-1.3, 4.25, .12), -170); own.mood(a, "happy")
    own.walk(a + .1, a + d * .35, (-1.3, 4.25, .12), (-.85, 3.6, .12)); own.turn(a + d * .35, a + d * .45, -20)
    kr(own.arms[1], a + d * .45, (0, 0, 0)); kr(own.arms[1], a + d * .55, (-70, 0, 0)); kr(own.arms[1], b, (-70, 0, 0))
    ks(shades, a + d * .55, 1); ks(shades, a + d * .62, 0)
    kr(rich.arms[0], a + d * .5, (0, 0, 0)); kr(rich.arms[0], a + d * .58, (-150, 0, 20)); kr(rich.arms[0], a + d * .75, (0, 0, 0))
    own.mood(a + d * .65, "surprised"); own.blink(a + d * .85)
    # 9 — close on his face. Part two…
    a, b = shot(9); d = b - a
    rz = math.radians(160); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (-.5 + hx * 1.6, 2.85 + hy * 1.6, 1.25), (-.5, 2.85, 1.18), 42, loc2=(-.5 + hx * 1.2, 2.85 + hy * 1.2, 1.22), t2=b, focus=rich.root)
    rich.place(a, (-.5, 2.85, .12), 160); rich.mood(a, "neutral"); rich.mood(a + d * .6, "happy", .6)
    own.place(a, (-.85, 3.6, .12), -20); own.mood(a, "surprised")
    return "Everyone Treated the Street Sweeper Like Dirt, Part 1"

def story_sweeper2():
    global DOF
    DOF = 4.0; sc.cycles.samples = 14
    sky = world((.6, .78, 1.0), 1.0); lights(); SUN.data.energy = 3.4; SUN.data.color = (1, .9, .75)
    street(night_windows=False)
    storefront(-1.3, "CORNER SHOP", (.9, .85, .7)); storefront(9.0, "BAKERY", (.95, .8, .75), awning=(.95, .6, .2))
    own = Person(1.05, top=(.95, .95, .95), pants=(.3, .3, .32), hair=(.55, .55, .55), beard=True)
    k1 = Person(.68, top=(.2, .7, .3), pants=(.2, .25, .5), hair=(.85, .6, .2), kid=True, shoes=(.95, .95, .97))
    k2 = Person(.65, top=(.8, .3, .6), pants=(.25, .2, .3), hair=(.1, .06, .03), kid=True, pigtails=True, shoes=(.95, .2, .25))
    gran = Person(.9, top=(.95, .82, .65), pants=(.4, .3, .3), old=True, granny=True)
    rich = Person(1.02, top=(.06, .06, .08), pants=(.06, .06, .08), hair=(.1, .07, .05))
    cube((0, -.16, rich.hip + .35), (.03, .02, .14), (.75, .6, .2), parent=rich.body, bevel=0)
    blk = car((.05, .05, .06)); cut(blk, 0, loc=(-2.6, 1.2, 0))
    keyo = empty(OFF); cyl((0, 0, 0), .03, .008, (1, .8, .2), parent=keyo, verts=16, rot=(90, 0, 0)); cube((0, 0, -.06), (.008, .004, .04), (1, .8, .2), parent=keyo, bevel=0)
    tray = cube(OFF, (.2, .14, .01), (.75, .75, .78), bevel=.005)
    for x in (-.1, 0, .1): sphere((x, 0, .04), (.045, .035, .03), (.8, .5, .2), parent=tray)
    paper = empty((0, -.06, -.04), rich.hand); cube((0, 0, 0), (.08, .005, .11), (.97, .97, .95), parent=paper, bevel=0); ks(paper, 0, 0)
    br = broom(rich.hand); ks(br, 0, 0)
    for p_ in (own, k1, k2, gran): p_.mood(0, "neutral")
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    def bounce(k, t0, t1):
        t = t0
        while t < t1 - .3:
            kl(k.body, t, (0, 0, 0)); kl(k.body, t + .15, (0, 0, .12)); t += .3
        kl(k.body, t1, (0, 0, 0))
    def wave(p, t0, t1, side=1):
        kr(p.arms[side], t0, (0, 0, 0)); t = t0 + .2
        while t < t1 - .25:
            kr(p.arms[side], t, (-150, 0, 25)); kr(p.arms[side], t + .2, (-150, 0, -10)); t += .4
        kr(p.arms[side], t1, (0, 0, 0))
    R0 = (-.5, 2.85, .12)
    # 0 — the whole street knew that face (everyone stares)
    a, b = shot(0); d = b - a
    cam(a, (2.6, -.6, 1.1), (-.4, 3.0, 1.05), 28, loc2=(2.1, -.1, 1.15), t2=b, focus=rich.root)
    rich.place(a, R0, 160); rich.mood(a, "neutral")
    own.place(a, (-.95, 3.65, .12), -20); own.mood(a, "surprised")
    k1.place(a, (1.0, 2.3, .12), -100); k2.place(a, (1.35, 2.7, .12), -110); k1.mood(a, "surprised"); k2.mood(a, "surprised")
    k1.look(a + d * .3, -20, 0, .3); k2.look(a + d * .4, -25, 0, .3)
    # 1 — the shop owner starts to say sorry; he smiles and walks right past
    a, b = shot(1); d = b - a
    cam(a, (.9, 1.5, 1.4), (-.8, 3.3, 1.15), 36, loc2=(1.2, 1.2, 1.4), tgt2=(.4, 2.6, 1.1), t2=b, focus=own.root)
    own.place(a, (-.95, 3.65, .12), -20); own.mood(a, "worried"); talk(own, a + .2, a + d * .45)
    kr(own.arms[1], a + .2, (-60, 0, 0)); kr(own.arms[1], a + d * .5, (-20, 0, 0))
    rich.place(a, R0, 160); rich.mood(a + d * .4, "happy"); rich.walk(a + d * .55, b, R0, (2.2, 2.6, .12))
    k1.place(a, (1.0, 2.3, .12), -100); k2.place(a, (1.35, 2.7, .12), -110)
    # 2 — into the bakery; the old lady drops her tray
    a, b = shot(2); d = b - a
    own.hide(a); k1.hide(a); k2.hide(a)
    cam(a, (10.0, 1.5, 1.3), (8.8, 3.7, 1.0), 32, loc2=(9.85, 1.8, 1.28), t2=b, focus=gran.root)
    gran.place(a, (9.1, 4.05, .12), -40); gran.mood(a, "neutral")
    kr(gran.arms[1], a, (-70, 0, 0)); kr(gran.arms[0], a, (-70, 0, 0))
    rich.place(a, (7.2, 2.9, .12), 60); rich.walk(a, a + d * .45, (7.2, 2.9, .12), (8.45, 3.35, .12)); rich.turn(a + d * .45, a + d * .5, 137)
    T0 = (8.95, 3.72, .98)
    cut(tray, a, loc=T0); kl(tray, a + d * .55, T0); kl(tray, a + d * .75, (8.9, 3.55, .14)); kr(tray, a + d * .55, (0, 0, 0)); kr(tray, a + d * .75, (25, 10, 30))
    kr(gran.arms[1], a + d * .52, (-70, 0, 0)); kr(gran.arms[1], a + d * .6, (-20, 0, 0)); kr(gran.arms[0], a + d * .52, (-70, 0, 0)); kr(gran.arms[0], a + d * .6, (-20, 0, 0))
    gran.mood(a + d * .5, "surprised")
    # 3 — he puts a set of keys in her hand
    a, b = shot(3); d = b - a
    cam(a, (9.95, 1.9, 1.25), (8.8, 3.75, 1.0), 38, loc2=(9.95, 1.95, 1.25), t2=b, focus=gran.root)
    gran.place(a, (9.1, 4.05, .12), -40); gran.mood(a, "surprised"); cut(tray, a, loc=(8.9, 3.55, .14))
    rich.place(a, (8.45, 3.35, .12), 137); rich.mood(a, "happy")
    rich.reach(a + .2, d * .5, side=1, ang=-70, bend=10); gran.reach(a + d * .3, d * .6, side=1, ang=-55, bend=15)
    cut(keyo, a, loc=(8.62, 3.48, .95)); kl(keyo, a + d * .35, (8.62, 3.48, .95)); kl(keyo, a + d * .55, (8.85, 3.72, .92))
    gran.mood(a + d * .6, "happy", .5); gran.blink(a + d * .8)
    # 4 — he turns to the shop owner; everyone waits
    a, b = shot(4); d = b - a
    cut(keyo, a, loc=OFF); gran.hide(a)
    cam(a, (1.6, .6, 1.2), (-.7, 3.4, 1.1), 30, loc2=(1.3, .9, 1.2), t2=b, focus=own.root)
    own.place(a, (-.95, 3.65, .12), -20); own.mood(a, "worried")
    rich.place(a, (.3, 2.75, .12), 120); rich.mood(a, "neutral")
    k1.place(a, (1.5, 2.2, .12), -140); k2.place(a, (1.8, 2.6, .12), -150); k1.mood(a, "worried"); k2.mood(a, "worried")
    own.blink(a + d * .6)
    # 5 — he cuts his rent in half (hands him a paper)
    a, b = shot(5); d = b - a
    rz = math.radians(-20); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (-.95 + hx * 1.5, 3.65 + hy * 1.5, 1.3), (-.95, 3.65, 1.15), 40, loc2=(-.95 + hx * 1.25, 3.65 + hy * 1.25, 1.28), t2=b, focus=own.root)
    own.place(a, (-.95, 3.65, .12), -20); own.mood(a, "worried"); rich.place(a, (-.45, 3.05, .12), 140)
    ks(paper, a - .05, 0); ks(paper, a, 1); rich.reach(a + .1, d * .6, side=1, ang=-70, bend=0)
    own.reach(a + d * .3, d * .6, side=1, ang=-60, bend=20); own.mood(a + d * .5, "surprised", .4); own.blink(a + d * .8)
    ks(paper, b - .05, 1); ks(paper, b, 0)
    # 6 — the kids get new school shoes
    a, b = shot(6); d = b - a
    own.hide(a); rich.hide(a)
    cam(a, (1.2, .9, .45), (1.15, 2.45, .3), 34, loc2=(1.2, 1.1, .5), tgt2=(1.15, 2.45, .45), t2=b, focus=k1.root)
    k1.place(a, (.95, 2.4, .12), -10); k2.place(a, (1.4, 2.5, .12), 10); k1.mood(a, "happy"); k2.mood(a, "happy")
    bounce(k1, a + .2, b); bounce(k2, a + .35, b)
    # 7 — every sunrise he still comes out with his broom
    a, b = shot(7); d = b - a
    k1.hide(a); k2.hide(a)
    SUN.data.color = (1, .9, .75); SUN.data.keyframe_insert("color", frame=F(a) - 1); SUN.data.energy = 3.4; SUN.data.keyframe_insert("energy", frame=F(a) - 1)
    SUN.data.color = (1, .55, .3); SUN.data.keyframe_insert("color", frame=F(a)); SUN.data.energy = 2.2; SUN.data.keyframe_insert("energy", frame=F(a))
    sky.inputs[0].default_value = (.6, .78, 1.0, 1); sky.inputs[0].keyframe_insert("default_value", frame=F(a) - 1)
    sky.inputs[0].default_value = (1.0, .62, .42, 1); sky.inputs[0].keyframe_insert("default_value", frame=F(a))
    cam(a, (1.3, .2, .75), (-.2, 2.45, .95), 30, loc2=(.8, .9, .85), t2=b, focus=rich.root)
    rich.place(a, (-.2, 2.45, .12), 20); rich.mood(a, "happy"); ks(br, a - .05, 0); ks(br, a, 1)
    t = a
    while t < b - .3:
        kr(rich.arms[1], t, (-40, 0, -15)); kr(rich.arms[1], t + .3, (-40, 0, 20)); t += .6
    # 8 — and this time everyone says good morning (waves)
    a, b = shot(8); d = b - a
    cam(a, (.9, -1.0, 1.45), (1.0, 3.0, 1.0), 30, loc2=(.9, -.7, 1.42), t2=b, focus=rich.root)
    rich.place(a, (.4, 2.45, .12), 0); rich.mood(a, "happy"); wave(rich, a + d * .5, b, 0)
    own.place(a, (-1.0, 3.9, .12), -10); own.mood(a, "happy"); wave(own, a + .2, b)
    gran.place(a, (2.6, 3.5, .12), -20); gran.mood(a, "happy"); wave(gran, a + .3, b)
    k1.place(a, (1.4, 2.0, .12), -30); k2.place(a, (1.85, 2.35, .12), -35); k1.mood(a, "happy"); k2.mood(a, "happy")
    wave(k1, a + .1, b); wave(k2, a + .4, b)
    # 9 — close on his smile
    a, b = shot(9); d = b - a
    rz = math.radians(10); hx, hy = math.sin(rz), -math.cos(rz)
    cam(a, (.4 + hx * 1.6, 2.45 + hy * 1.6, 1.28), (.4, 2.45, 1.2), 40, loc2=(.4 + hx * 1.25, 2.45 + hy * 1.25, 1.26), t2=b, focus=rich.root)
    own.hide(a); gran.hide(a); k1.hide(a); k2.hide(a)
    rich.place(a, (.4, 2.45, .12), 10); rich.mood(a, "happy"); rich.blink(a + d * .5); wave(rich, a + d * .3, b, 1)
    return "The Street Sweeper Came Back, Part 2"

# ------------------------------------------------------------------ restaurant set (Underestimated U3)
def restaurant():
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 2, 0)); assign(bpy.context.object, mat((.32, .2, .12), .35))   # wood floor
    bpy.ops.mesh.primitive_plane_add(size=1, location=(.3, 1.5, .004)); o = bpy.context.object; o.scale = (1.4, 3, 1); assign(o, mat((.5, .08, .1), .7))  # red runner
    cube((0, 4.2, 2.2), (8, .1, 2.2), (.55, .2, .15), bevel=0)                                 # back wall (deep red)
    cube((-4.5, 2, 2.2), (.1, 5, 2.2), (.85, .78, .62), bevel=0)                               # left wall
    cube((0, 4.08, 1.0), (8, .03, 1.0), (.25, .14, .08), bevel=0)                              # wood panelling
    text("MAX'S", (0, 4.05, 3.1), .55, (1, .82, .35)).rotation_euler = (math.radians(90), 0, 0)
    cube((-4.42, .2, 1.15), (.06, .65, 1.15), (.2, .12, .06), bevel=0)                         # front door (left wall)
    cube((-4.38, .2, 1.15), (.02, .5, 1.0), (.75, .85, .95), bevel=0).data.materials[0] = mat((.75, .85, 1), .1, emit=1.2)
    cube((2.6, 4.1, 1.1), (.55, .06, 1.1), (.85, .85, .82), bevel=0)                           # kitchen door
    cube((2.6, 4.06, 1.6), (.18, .02, .18), (1, .9, .6), bevel=0).data.materials[0] = mat((1, .9, .6), .2, emit=2)
    cube((.45, 1.45, .55), (.28, .2, .55), (.22, .12, .06), bevel=.02)                         # host stand
    for i, (x, y) in enumerate(((-2.4, 2.6), (-1.0, 3.2), (1.4, 3.0), (3.4, 2.2), (-2.8, 1.0))):  # tables
        cyl((x, y, .74), .5, .03, (.97, .95, .9), verts=32); cyl((x, y, .37), .05, .74, (.2, .12, .06), verts=12)
        cyl((x, y, .8), .025, .12, (.95, .93, .85), verts=8); sphere((x, y, .88), (.015, .015, .03), (1, .7, .3), emit=25)
        for k in range(3): cyl((x + .25 * math.cos(k * 2.1), y + .25 * math.sin(k * 2.1), .77), .09, .01, (1, 1, 1), verts=16)
    for x in (-2.5, 0, 2.5):                                                                   # warm pendant lamps
        cyl((x, 2.0, 3.6), .005, 1.2, (.1, .1, .1), verts=6); sphere((x, 2.0, 3.0), (.18, .18, .12), (1, .8, .45), emit=6)
        l = bpy.data.lights.new("rl", "AREA"); l.energy = 160; l.size = 1.8; l.color = (1, .82, .6)
        lo = bpy.data.objects.new("rl", l); sc.collection.objects.link(lo); lo.location = (x, 1.6, 3.9)
    l = bpy.data.lights.new("fill", "AREA"); l.energy = 140; l.size = 3; l.color = (1, .9, .8)
    lo = bpy.data.objects.new("fill", l); sc.collection.objects.link(lo); lo.location = (0, -2.5, 2.6); lo.rotation_euler = (math.radians(70), 0, 0)

def story_restaurant():
    global DOF
    DOF = 4.0; sc.cycles.samples = 14
    world((.3, .22, .18), .5); restaurant()
    mx = Person(.98, top=(.92, .92, .88), pants=(.2, .25, .4), hair=(.3, .17, .08), shoes=(.6, .35, .2))
    for x, z, c in ((-.08, .05, (.2, .5, .9)), (.1, -.08, (.95, .3, .2)), (.02, .15, (1, .8, .1)), (-.12, -.15, (.3, .75, .3))):
        sphere((x, -.205, mx.hip + .3 + z), (.035, .01, .03), c, parent=mx.body)                 # paint stains
    for x, z in ((-.12, .43), (.1, .44), (0, .46), (.18, .4)): sphere((x, .0, z), .075, (.3, .17, .08), parent=mx.head)   # messy hair
    cube((.1, .2, mx.hip - .02), (.1, .015, .12), (.95, .95, .95), parent=mx.body, bevel=.01)    # apron in back pocket
    wt = Person(1.0, top=(.08, .08, .1), pants=(.08, .08, .1), hair=(.08, .06, .05), shoes=(.05, .05, .05))
    cube((0, -.21, wt.hip + .5), (.05, .01, .02), (.95, .95, .95), parent=wt.body)               # bow tie
    sphere((0, -.212, wt.hip + .5), .02, (.7, .05, .08), parent=wt.body)
    book = cube((0, -.06, -.02), (.11, .03, .15), (.45, .08, .1), parent=wt.hand, bevel=.01)
    ch = Person(1.06, top=(.97, .97, .97), pants=(.15, .15, .18), hair=(.15, .1, .06), beard=True)
    cyl((0, 0, .5), .2, .32, (1, 1, 1), parent=ch.head, verts=20); sphere((0, 0, .7), (.24, .24, .12), (1, 1, 1), parent=ch.head)  # chef hat
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    M0, MR = (-.55, 1.3, 0), 65
    W0, WR = (.55, 1.05, 0), -65
    def front(p0, rz, dist, z, lens, tz=1.1, dist2=None):
        r = math.radians(rz); hx, hy = math.sin(r), -math.cos(r)
        a_ = (p0[0] + hx * dist, p0[1] + hy * dist, z); b_ = (p0[0], p0[1], tz)
        d2 = dist2 or dist * .88
        return a_, b_, (p0[0] + hx * d2, p0[1] + hy * d2, z - .02)
    # 1 — wide: the waiter steps in front of Max. "Sorry, deliveries go round the back door."
    a, b = shot(0); d = b - a; ln = LINES[0]
    cam(a, (-.1, -2.2, 1.45), (-.05, 1.3, 1.0), 32, loc2=(-.1, -1.8, 1.42), t2=b, focus=wt.root)
    mx.place(a, (-3.3, .5, 0), 70); mx.walk(a, a + d * .45, (-3.3, .5, 0), M0); mx.turn(a + d * .45, a + d * .55, MR)
    mx.mood(a, "happy")
    wt.place(a, (.9, 1.6, 0), -40); wt.walk(a + d * .2, a + d * .55, (.9, 1.6, 0), W0); wt.turn(a + d * .55, a + d * .65, WR)
    wt.mood(a, "neutral"); talk(wt, ln["start"], ln["end"]); wt.reach(a + d * .7, .8, side=0, ang=-70, bend=10)
    # 2 — medium on the waiter: he holds up the reservation book.
    a, b = shot(1); d = b - a; ln = LINES[1]
    c1, t1_, c2 = front(W0, WR, 1.7, 1.38, 40, 1.12)
    cam(a, c1, t1_, 40, loc2=c2, t2=b, focus=wt.root)
    mx.place(a, M0, MR); wt.place(a, W0, WR); wt.mood(a, "neutral")
    wt.reach(a + .15, 1.0, side=1, ang=-85, bend=30); talk(wt, ln["start"], ln["end"])
    mx.mood(a, "neutral")
    # 3 — the head chef rushes out of the kitchen, arms open. "Boss! The critic wants to meet you."
    a, b = shot(2); d = b - a; ln = LINES[2]
    cam(a, (-1.9, -1.1, 1.45), (.9, 2.6, 1.15), 30, loc2=(-1.7, -.8, 1.42), tgt2=(-.6, 1.9, 1.12), t2=b, focus=ch.root)
    mx.place(a, M0, MR); wt.place(a, W0, WR); wt.mood(a, "neutral")
    ch.place(a, (2.6, 3.8, 0), -150); ch.walk(a, a + d * .55, (2.6, 3.8, 0), (-1.05, 2.05, 0), run=True); ch.turn(a + d * .55, a + d * .65, -170)
    ch.mood(a, "happy"); talk(ch, ln["start"], ln["end"])
    ch.reach(a + d * .5, .5, side=0, ang=-60, bend=0); ch.reach(a + d * .5, .5, side=1, ang=-60, bend=0)
    mx.look(a + d * .4, 30, 0, .3); mx.mood(a + d * .6, "happy")
    # 4 — close-up: the waiter closes the book. Silence.
    a, b = shot(3); d = b - a
    c1, t1_, c2 = front(W0, WR, 1.25, 1.22, 50, 1.16, 1.05)
    cam(a, c1, t1_, 50, loc2=c2, t2=b, focus=wt.root)
    mx.place(a, M0, MR); ch.place(a, (-1.05, 2.05, 0), -170); wt.place(a, W0, WR)
    wt.mood(a, "neutral"); wt.mood(a + d * .35, "worried", .4); wt.blink(a + d * .6); wt.look(a + d * .25, -20, -8, .5)
    kr(wt.arms[1], a, (-85, 0, 0)); kr(wt.arms[1], a + d * .5, (-20, 0, 0))
    # 5 — Max walks past toward the kitchen: "Back door it is."
    a, b = shot(4); d = b - a; ln = LINES[4]
    cam(a, (.15, -.45, 1.3), (-.55, 1.3, 1.08), 36, loc2=(.1, -.3, 1.28), tgt2=(.1, 1.9, 1.05), t2=b, focus=mx.root)
    wt.place(a, W0, WR); ch.place(a, (-1.05, 2.05, 0), -170); ch.mood(a, "happy")
    mx.place(a, M0, 30); mx.mood(a, "happy"); talk(mx, ln["start"], ln["end"])
    kr(mx.root, ln["end"] - .3, (0, 0, 30)); mx.walk(ln["end"] - .05, b, M0, (.9, 2.6, 0))
    return "They Thought He Was the Delivery Guy"

# ------------------------------------------------------------------ car showroom (Underestimated U4)
def showroom():
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 2, 0)); assign(bpy.context.object, mat((.55, .56, .6), .08))   # glossy floor
    cube((0, 4.4, 2.3), (8, .1, 2.3), (.8, .82, .86), bevel=0)
    cube((-4.6, 2, 2.3), (.1, 5, 2.3), (.72, .75, .8), bevel=0)
    for x in (-3.2, -.8, 1.6):                                                                 # tall windows on the back wall
        cube((x, 4.28, 1.9), (.9, .02, 1.5), (.7, .85, 1), bevel=0).data.materials[0] = mat((.75, .88, 1), .1, emit=.9)
    text("PRIME MOTORS", (-.8, 4.25, 3.75), .42, (.1, .2, .45)).rotation_euler = (math.radians(90), 0, 0)
    cube((3.3, 3.5, 1.2), (1.1, .9, 1.2), (.8, .9, .95), bevel=.02).data.materials[0] = mat((.75, .88, .95), .05)  # glass office
    cube((3.3, 2.58, 1.05), (.35, .02, 1.05), (.25, .3, .35), bevel=0)                           # office door
    text("MANAGER", (3.3, 2.56, 2.25), .14, (.1, .1, .12)).rotation_euler = (math.radians(90), 0, 0)
    for loc, col, rz in (((.7, 2.2, .06), (.85, .06, .06), 200), ((-2.9, 2.9, .06), (.95, .95, .97), 160), ((-2.6, .4, .06), (.1, .15, .3), 200)):
        cyl((loc[0], loc[1], .03), 1.45, .06, (.15, .15, .17), verts=48)                         # turntable
        c = car(col); c.location = loc; c.rotation_euler = (0, 0, math.radians(rz))
    for x, y in ((-2.5, 1.0), (1.0, 1.2), (-1, 3)):
        l = bpy.data.lights.new("sl", "AREA"); l.energy = 110; l.size = 2.2; l.color = (1, .98, .95)
        lo = bpy.data.objects.new("sl", l); sc.collection.objects.link(lo); lo.location = (x, y, 4.4)
    l = bpy.data.lights.new("fill", "AREA"); l.energy = 90; l.size = 3; l.color = (1, .97, .92)
    lo = bpy.data.objects.new("fill", l); sc.collection.objects.link(lo); lo.location = (0, -2.5, 2.6); lo.rotation_euler = (math.radians(70), 0, 0)

def story_showroom():
    global DOF
    DOF = 4.0; sc.cycles.samples = 14
    world((.85, .88, .92), .35); showroom()
    raj = Person(.97, top=(.9, .88, .82), pants=(.9, .88, .82), hair=(.45, .43, .42), shoes=(.45, .3, .18), beard=True)
    cyl((0, 0, raj.hip - .12), .2, .3, (.97, .96, .92), parent=raj.body, verts=20)                # long kurta hem
    bag = empty((0, -.03, -.06), raj.arms[0]); cube((0, 0, -.12), (.1, .04, .13), (.75, .6, .4), parent=bag, bevel=.01)  # cloth bag
    sm = Person(1.0, top=(.12, .2, .45), pants=(.12, .2, .45), hair=(.2, .12, .06), shoes=(.05, .05, .05))
    cube((0, -.21, sm.hip + .42), (.025, .01, .1), (.85, .1, .1), parent=sm.body, bevel=0)          # tie
    cloth = empty((0, -.05, -.03), sm.hand); cube((0, 0, 0), (.07, .03, .06), (1, .85, .2), parent=cloth, bevel=.01)
    mg = Person(1.04, top=(.4, .4, .43), pants=(.3, .3, .33), hair=(.5, .5, .5))
    folder = empty((0, -.05, -.05), mg.hand); cube((0, 0, 0), (.1, .015, .13), (.1, .35, .6), parent=folder, bevel=.005)
    keyo = empty(OFF); cyl((0, 0, 0), .025, .01, (.9, .9, .92), parent=keyo, verts=12, rot=(90, 0, 0)); cube((0, 0, -.05), (.012, .008, .035), (.1, .1, .1), parent=keyo, bevel=.003)
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    R0, RR = (-.75, 1.05, 0), 65
    S0, SR = (.3, .85, 0), -65
    M1 = (-1.15, 1.85, 0)
    def front(p0, rz, dist, z, tz, dist2=None):
        r = math.radians(rz); hx, hy = math.sin(r), -math.cos(r)
        d2 = dist2 or dist * .88
        return (p0[0] + hx * dist, p0[1] + hy * dist, z), (p0[0], p0[1], tz), (p0[0] + hx * d2, p0[1] + hy * d2, z - .02)
    # 1 — wide, low by the red car: the salesman steps between Raj and the car
    a, b = shot(0); d = b - a; ln = LINES[0]
    cam(a, (.2, -2.3, .75), (-.1, 1.3, .9), 28, loc2=(.15, -1.9, .78), t2=b, focus=sm.root)
    raj.place(a, (-2.8, .3, 0), 70); raj.walk(a, a + d * .4, (-2.8, .3, 0), R0); raj.turn(a + d * .4, a + d * .5, RR); raj.mood(a, "happy")
    sm.place(a, (1.4, 1.2, 0), -80); sm.walk(a + d * .15, a + d * .5, (1.4, 1.2, 0), S0); sm.turn(a + d * .5, a + d * .6, SR)
    sm.mood(a, "neutral"); talk(sm, ln["start"], ln["end"]); sm.reach(a + d * .65, .7, side=0, ang=-60, bend=0)
    # 2 — medium on the salesman, polishing the car door
    a, b = shot(1); d = b - a; ln = LINES[1]
    c1, t1_, c2 = front(S0, SR, 1.7, 1.38, 1.12)
    cam(a, c1, t1_, 40, loc2=c2, t2=b, focus=sm.root)
    raj.place(a, R0, RR); raj.mood(a, "happy"); sm.place(a, S0, SR); sm.mood(a, "neutral"); talk(sm, ln["start"], ln["end"])
    t = a + .1
    while t < b - .3:
        kr(sm.arms[1], t, (-55, 0, -20)); kr(sm.arms[1], t + .25, (-55, 0, 15)); t += .5
    # 3 — the manager runs out of the glass office with a folder
    a, b = shot(2); d = b - a; ln = LINES[2]
    cam(a, (-1.4, -1.5, 1.5), (2.6, 2.8, 1.15), 28, loc2=(-1.3, -1.2, 1.47), tgt2=(-1.0, 1.7, 1.12), t2=b, focus=mg.root)
    raj.place(a, R0, RR); sm.place(a, S0, SR); sm.mood(a, "neutral")
    mg.place(a, (3.3, 2.3, 0), 140); mg.walk(a, a + d * .6, (3.3, 2.3, 0), M1, run=True); mg.turn(a + d * .6, a + d * .7, 35)
    mg.mood(a, "happy"); talk(mg, ln["start"], ln["end"]); kr(mg.arms[1], a, (-70, 0, 0))
    raj.look(a + d * .5, 35, 0, .3)
    # 4 — close-up: the salesman's cloth stops. Silence.
    a, b = shot(3); d = b - a
    c1, t1_, c2 = front(S0, SR, 1.25, 1.22, 1.16, 1.05)
    cam(a, c1, t1_, 50, loc2=c2, t2=b, focus=sm.root)
    raj.place(a, R0, RR); mg.place(a, M1, 35); sm.place(a, S0, SR)
    sm.mood(a, "neutral"); sm.mood(a + d * .35, "worried", .4); sm.blink(a + d * .6); sm.look(a + d * .25, 20, -6, .5)
    kr(sm.arms[1], a, (-55, 0, 0)); kr(sm.arms[1], a + d * .6, (-20, 0, 0))
    # 5 — Raj takes the keys: "Only for buyers."
    a, b = shot(4); d = b - a; ln = LINES[4]
    cam(a, (-.45, -.85, 1.3), (-.75, 1.05, 1.12), 36, loc2=(-.47, -.7, 1.28), t2=b, focus=raj.root)
    sm.place(a, S0, SR); mg.place(a, M1, 35); mg.mood(a, "happy")
    raj.place(a, R0, 25); raj.mood(a, "happy"); talk(raj, ln["start"], ln["end"])
    mg.reach(a, .5, side=1, ang=-60, bend=0); raj.reach(a + .1, .7, side=1, ang=-55, bend=10)
    cut(keyo, a, loc=(-.95, 1.5, 1.0)); kl(keyo, a + .2, (-.95, 1.5, 1.0)); kl(keyo, a + .7, (-.72, 1.32, 1.02))
    return "They Thought He Couldn't Afford a Car"

def chess_table(x, y, pieces=True):
    cyl((x, y, .36), .07, .72, (.6, .6, .62), verts=16)
    cyl((x, y, .03), .22, .06, (.6, .6, .62), verts=20)
    cube((x, y, .72), (.34, .34, .025), (.68, .68, .7), bevel=.01)
    for i in range(8):
        for j in range(8):
            cube((x - .175 + i * .05, y - .175 + j * .05, .748), (.025, .025, .003), (.95, .92, .85) if (i + j) % 2 else (.15, .12, .1), bevel=0)
    for sx, sy in ((x, y + .5), (x, y - .5)):
        cyl((sx, sy, .22), .16, .44, (.6, .6, .62), verts=16)
    ps = []
    if pieces:
        random.seed(11)
        spots = [(i, j) for i in range(8) for j in (0, 1, 6, 7)]
        random.shuffle(spots)
        for k, (i, j) in enumerate(spots[:18]):
            col = (.95, .93, .88) if j < 4 else (.08, .07, .07)
            e = empty((x - .175 + i * .05, y - .175 + j * .05, .75))
            h = .05 if k % 4 else .075
            cyl((0, 0, h / 2), .014, h, col, parent=e, verts=10, r2=.009)
            sphere((0, 0, h + .008), .015, col, parent=e, seg=10)
            ps.append(e)
    return ps

def story_chess():
    global DOF
    DOF = 4.5; sc.cycles.samples = 14
    sky = world((.55, .75, 1.0), 1.0); lights(); park(clear=True)
    T = (2.1, 1.6)
    pcs = chess_table(*T)
    chess_table(-1.6, 3.6); chess_table(4.9, 4.4)
    for px in (3.6, 5.4):
        cyl((px, 5.6, .8), .04, 1.6, (.15, .15, .17))
    cube((4.5, 5.6, 1.5), (1.0, .03, .25), (.12, .25, .55), bevel=0)
    text("PARK CHESS OPEN", (4.5, 5.56, 1.5), .2, (1, 1, 1)).rotation_euler = (math.radians(90), 0, 0)
    chen = Person(.95, top=(.25, .3, .38), pants=(.3, .3, .32), old=True, cap=(.2, .22, .25))
    kyle = Person(1.0, top=(.9, .45, .1), pants=(.15, .2, .35), hair=(.25, .15, .07), shoes=(.95, .95, .95))
    sphere((0, .17, .2), (.2, .08, .16), (.85, .4, .08), parent=kyle.head)                   # hood
    org = Person(.98, top=(.1, .55, .55), pants=(.2, .2, .25), hair=(.15, .08, .04), pigtails=False)
    for x, z in ((-.16, .12), (.16, .12), (0, .3)): sphere((x, .06, z), .1, (.15, .08, .04), parent=org.head)  # long hair
    clip = empty((0, -.05, -.05), org.hand); cube((0, 0, 0), (.09, .012, .12), (.55, .4, .25), parent=clip, bevel=.005)
    cube((0, -.016, .01), (.07, .003, .09), (1, 1, 1), parent=clip, bevel=0)
    cube((0, -.155, org.hip + .3), (.04, .01, .055), (1, 1, 1), parent=org.body, bevel=.005)   # badge
    k1 = Person(.7, top=(.9, .2, .25), pants=(.2, .25, .5), hair=(.1, .06, .03), kid=True)
    k2 = Person(.66, top=(.95, .8, .15), pants=(.4, .25, .6), hair=(.08, .05, .03), kid=True, pigtails=True)
    bg = [Person(.95, top=(.5, .3, .25), pants=(.3, .3, .3), old=True), Person(1.0, top=(.3, .5, .3), pants=(.2, .2, .25))]
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    def front(p0, rz, dist, z, tz, dist2=None):
        r = math.radians(rz); hx, hy = math.sin(r), -math.cos(r)
        d2 = dist2 or dist * .88
        return (p0[0] + hx * dist, p0[1] + hy * dist, z), (p0[0], p0[1], tz), (p0[0] + hx * d2, p0[1] + hy * d2, z - .02)
    seatz = .44 - chen.hip * .95 * .78 + .04
    C0 = (T[0], T[1] + .5, seatz)
    K0, KR = (T[0] - .7, T[1] - .05, 0), 80
    O1, OR = (T[0] + .75, T[1] - .2, 0), -75
    def setbg(t):
        bg[0].sit(t, (-1.6, 4.1, seatz), 180); bg[1].sit(t, (-1.6, 3.1, .44 - bg[1].hip * .78 + .04), 0)
        bg[0].mood(t, "neutral"); bg[1].mood(t, "happy")
    def setchen(t, m="neutral"):
        chen.sit(t, C0, 180 + 180); chen.mood(t, m); chen.look(t, 0, 18, .01)
    # 1 — wide: Kyle walks up to the old man at the chess table
    a, b = shot(0); d = b - a; ln = LINES[0]
    cam(a, (1.75, -2.2, 1.25), (1.9, 1.6, .85), 30, loc2=(1.75, -1.8, 1.2), t2=b, focus=kyle.root)
    setbg(a); setchen(a)
    kyle.place(a, (-.9, .2, 0), 70); kyle.walk(a, a + d * .4, (-.9, .2, 0), K0); kyle.turn(a + d * .4, a + d * .5, KR)
    kyle.mood(a, "neutral"); talk(kyle, ln["start"], ln["end"])
    chen.look(ln["start"], -45, 5, .4)
    for p in (org, k1, k2): p.hide(a)
    # 2 — medium on Kyle, pointing away
    a, b = shot(1); d = b - a; ln = LINES[1]
    c1, t1_, c2 = front(K0, KR, 1.7, 1.35, 1.12)
    cam(a, c1, t1_, 40, loc2=c2, t2=b, focus=kyle.root)
    setbg(a); setchen(a); chen.look(a, -45, 5, .01)
    kyle.place(a, K0, KR); kyle.mood(a, "happy"); talk(kyle, ln["start"], ln["end"])
    kyle.reach(a + d * .2, d * .6, side=0, ang=-80, bend=0)
    # 3 — the organizer and two kids run over
    a, b = shot(2); d = b - a; ln = LINES[2]
    cam(a, (.6, -1.8, 1.45), (4.0, 2.6, 1.0), 28, loc2=(.7, -1.5, 1.42), tgt2=(2.6, 1.7, .95), t2=b, focus=org.root)
    setbg(a); setchen(a, "happy"); kyle.place(a, K0, KR); kyle.mood(a, "neutral")
    org.place(a, (5.5, 3.4, 0), 220); org.walk(a, a + d * .55, (5.5, 3.4, 0), O1, run=True); org.turn(a + d * .55, a + d * .65, OR)
    org.mood(a, "happy"); talk(org, ln["start"], ln["end"]); kr(org.arms[1], a, (-60, 0, 0))
    k1.place(a, (5.9, 3.0, 0), 220); k1.walk(a + .3, a + d * .65, (5.9, 3.0, 0), (O1[0] + .45, O1[1] + .45, 0), run=True); k1.mood(a, "happy")
    k2.place(a, (6.2, 3.7, 0), 220); k2.walk(a + .5, a + d * .75, (6.2, 3.7, 0), (O1[0] + .55, O1[1] - .3, 0), run=True); k2.mood(a, "happy")
    k1.turn(a + d * .65, a + d * .75, -100); k2.turn(a + d * .75, a + d * .85, -70)
    k2.wave(a + d * .8, b, side=1)
    chen.look(a + d * .3, 40, 5, .4); kyle.look(a + d * .35, -40, 0, .3)
    # 4 — close-up: Kyle, silent
    a, b = shot(3); d = b - a
    c1, t1_, c2 = front(K0, KR, 1.25, 1.22, 1.16, 1.05)
    cam(a, c1, t1_, 50, loc2=c2, t2=b, focus=kyle.root)
    setbg(a); setchen(a, "happy"); org.place(a, O1, OR); org.mood(a, "happy")
    k1.place(a, (O1[0] + .45, O1[1] + .45, 0), -100); k2.place(a, (O1[0] + .55, O1[1] - .3, 0), -70)
    kyle.place(a, K0, KR); kyle.mood(a, "neutral"); kyle.mood(a + d * .35, "worried", .4); kyle.blink(a + d * .6)
    kyle.look(a + d * .2, 25, -8, .5)
    # 5 — Chen moves a piece toward Kyle: "Real players."
    a, b = shot(4); d = b - a; ln = LINES[4]
    cam(a, (T[0] + .1, T[1] - 1.05, 1.32), (T[0], C0[1], 1.12), 38, loc2=(T[0] + .08, T[1] - .9, 1.3), t2=b, focus=chen.root)
    setbg(a); setchen(a, "happy"); org.place(a, O1, OR); org.mood(a, "happy")
    k1.place(a, (O1[0] + .45, O1[1] + .45, 0), -100); k2.place(a, (O1[0] + .55, O1[1] - .3, 0), -70)
    kyle.place(a, K0, KR); kyle.mood(a, "worried")
    chen.look(a, -30, 10, .01); talk(chen, ln["start"], ln["end"])
    chen.reach(a + .1, 1.0, side=1, ang=-55, bend=12)
    pc = pcs[0]; p0 = tuple(pc.location)
    kl(pc, a, p0); kl(pc, a + .35, p0); kl(pc, a + .5, (p0[0], p0[1], p0[2] + .05)); kl(pc, a + .7, (T[0] - .1, T[1] - .1, .8)); kl(pc, a + .8, (T[0] - .1, T[1] - .1, .75))
    return "They Thought the Old Man Couldn't Play Chess"

def embers(area=(0, 8, 14), size=(40, 30), rate=180, col=(1, .45, .1), fall=-1.6, emitv=6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.03)
    fl = bpy.context.object; assign(fl, mat(col, .6, emit=emitv)); fl.location = OFF
    bpy.ops.mesh.primitive_plane_add(size=1, location=area); em = bpy.context.object; em.scale = (size[0], size[1], 1)
    ps = em.modifiers.new("emb", "PARTICLE_SYSTEM").particle_system; ps.seed = 9; pst = ps.settings
    pst.count = int(rate * (DUR + 9)); pst.frame_start = -270; pst.frame_end = F(DUR); pst.lifetime = 270
    pst.normal_factor = 0; pst.object_align_factor = (0, 0, fall); pst.effector_weights.gravity = 0
    pst.brownian_factor = .6; pst.render_type = "OBJECT"; pst.instance_object = fl
    pst.particle_size = 1; pst.size_random = .7; em.show_instancer_for_render = False; pst.use_emit_random = True
    return em

def bow(parent, loc=(0, 0, 0), R=.55, col=(1, .78, .2)):
    e = empty(loc, parent)
    pts = [(0, .4 - R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in range(-60, 61, 15)]
    for p, q in zip(pts, pts[1:]):
        m = [(p[i] + q[i]) / 2 for i in range(3)]; dy, dz = q[1] - p[1], q[2] - p[2]
        L = math.hypot(dy, dz); ang = -math.degrees(math.atan2(dy, dz))
        cyl(m, .022, L + .01, col, rot=(ang, 0, 0), parent=e, verts=10).data.materials[0] = mat(col, .25, emit=.6)
    cyl((0, pts[0][1], 0), .004, pts[-1][2] - pts[0][2], (1, 1, .9), parent=e, verts=6)
    return e

def temple_city():
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 40, 0)); assign(bpy.context.object, mat((.2, .09, .06), .95))
    stone = (.62, .45, .32)
    for i, (w, h) in enumerate(((2.4, .5), (1.9, .5), (1.4, .5), (.95, .45))):
        z = sum(hh for _, hh in ((2.4, .5), (1.9, .5), (1.4, .5), (.95, .45))[:i]) * 2
        cube((0, 3, z + h), (w, w, h), stone, bevel=.03)
    cyl((0, 3, 4.1), .55, 1.6, (.95, .7, .2), r2=.02, verts=8).data.materials[0] = mat((1, .75, .25), .3, emit=.4)
    random.seed(21)
    for k in range(26):
        x = random.choice([-1, 1]) * random.uniform(3.2, 12); y = random.uniform(-2, 9)
        h = random.uniform(.6, 1.6); w = random.uniform(.5, .9)
        cube((x, y, h), (w, w, h), (stone[0] * random.uniform(.8, 1.05), stone[1] * random.uniform(.8, 1.05), stone[2]), bevel=.03)
        if k % 3 == 0: sphere((x, y, 2 * h), w * .9, (.85, .6, .25), seg=16)
        for wx in (-.3, .3):
            cube((x + wx, y - w - .005, h * 1.1), (.08, .01, .14), (1, .6, .2), bevel=0).data.materials[0] = mat((1, .55, .2), .5, emit=2.5)
    for k in range(14):
        x = (k - 6.5) * 7 + random.uniform(-2, 2); y = random.uniform(17, 22); r = random.uniform(5, 8); hgt = random.uniform(6, 10)
        cyl((x, y, hgt / 2), r, hgt, (.16, .07, .06), r2=.4, verts=9).rotation_euler.z = random.uniform(0, 1)
    for k in range(10):
        x = (k - 4.5) * 12; cyl((x, 45, 9), 11, 18, (.13, .05, .05), r2=.6, verts=9)

def titan_make():
    tt = Person(11, top=(.09, .07, .07), pants=(.08, .06, .06), hair=(.06, .05, .05), shoes=(.06, .05, .05), skin=(.11, .08, .07))
    for e in tt.eyes: sphere((0, -.01, 0), (.06, .045, .07), (1, .55, .1), parent=e, emit=12)
    for x in (-.14, .14):
        c = cyl((x, 0, .4), .06, .32, (.05, .04, .04), r2=.005, parent=tt.head, verts=10); c.rotation_euler = (0, math.radians(-35 if x < 0 else 35), 0)
    random.seed(5)
    for i in range(40):
        a = random.uniform(0, 2 * math.pi); zf = random.uniform(-.9, .9); r = math.sqrt(1 - zf * zf)
        p = (.2 * r * math.cos(a), .15 * r * math.sin(a), tt.hip + .22 + .27 * zf)
        sphere(p, (random.uniform(.015, .035), random.uniform(.01, .02), random.uniform(.03, .06)), (1, .4, .05), parent=tt.body, emit=7, seg=8)
    for arm in tt.arms + tt.legs:
        for i in range(6): sphere((random.uniform(-.05, .05), -.05, -random.uniform(.05, .35)), (.02, .012, .04), (1, .4, .05), parent=arm, emit=7, seg=8)
    return tt

def canyon(x0=60):
    bpy.ops.mesh.primitive_plane_add(size=30, location=(x0, 2, .001)); assign(bpy.context.object, mat((.12, .11, .14), .95))
    for sx in (-1, 1):
        for j in range(5):
            cube((x0 + sx * (2.6 + random.uniform(0, .6)), j * 2.5 - 1, 3), (1.2, 1.4, 3 + random.uniform(0, 1.5)), (.17, .16, .2), bevel=.08,
                 rot=(0, 0, random.uniform(-10, 10)))
    for k in range(9):
        sphere((x0 + random.uniform(-1.8, 1.8), random.uniform(-.5, 4), .12), (random.uniform(.15, .35), random.uniform(.15, .3), random.uniform(.1, .2)), (.2, .19, .23), seg=10)
    cube((x0, .05, .18), (.35, .3, .18), (.22, .21, .25), bevel=.06)

def story_epic():
    global DOF
    DOF = None; sc.cycles.samples = 14
    sky = world((.55, .13, .05), 1.0); lights(); SUN.data.color = (1, .55, .35); SUN.data.energy = 2.4
    temple_city(); canyon()
    emb = embers()
    G = Person(1.0, top=(.95, .55, .1), pants=(.98, .78, .25), hair=(.04, .03, .07), shoes=(.85, .65, .2), skin=(.22, .42, .92))
    cyl((0, 0, .33), .205, .05, (1, .8, .25), parent=G.head, verts=24).data.materials[0] = mat((1, .8, .25), .3, emit=.5)
    cyl((0, 0, G.hip + .02), .21, .07, (1, .8, .25), parent=G.body, verts=24)
    sphere((0, .18, .12), (.11, .07, .22), (.04, .03, .07), parent=G.head)
    mark = cube((0, -.192, .275), (.008, .004, .03), (1, .85, .3), parent=G.head, bevel=0); mark.data.materials[0] = mat((1, .85, .35), .3, emit=4)
    gb = bow(G.arms[0], (0, -.02, -.42))
    irises, swirls = [], []
    for e in G.eyes:
        ir = empty((0, -.036, 0), e); sphere((0, 0, 0), (.034, .012, .038), (.1, .55, 1), parent=ir, emit=2.5); ks(ir, 0, 0); irises.append(ir)
        sw = empty((0, -.05, 0), e); swirls.append(sw)
        for k in range(6):
            a = k * math.pi / 3; sphere((.022 * math.cos(a), 0, .022 * math.sin(a)), .0045, (1, 1, 1), parent=sw, emit=12, seg=8)
        ks(sw, 0, 0)
    tt = titan_make()
    TT = (0, 27, 0)
    arrow = empty(OFF); cyl((0, 0, 0), .025, .9, (1, .95, .7), rot=(90, 0, 0), parent=arrow, verts=8).data.materials[0] = mat((1, .9, .55), .3, emit=15)
    sphere((0, .45, 0), (.09, .9, .09), (1, .55, .15), parent=arrow, emit=8)
    flash = sphere(OFF, 1.0, (1, .85, .5), emit=25); ks(flash, 0, 0)
    aura = empty(OFF)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=.035, location=(0, 0, 0)); tor = bpy.context.object
    tor.rotation_euler = (math.radians(90), 0, 0); tor.parent = aura; assign(tor, mat((1, .8, .3), .3, emit=10))
    bpy.ops.mesh.primitive_torus_add(major_radius=.85, minor_radius=.02, location=(0, 0, 0)); t2 = bpy.context.object
    t2.rotation_euler = (math.radians(90), 0, 0); t2.parent = aura; assign(t2, mat((.2, 1, .8), .3, emit=10))
    for k in range(12):
        a = k * 2 * math.pi / 12
        arm = empty((0, 0, 0), aura); arm.rotation_euler = (0, a, 0)
        cyl((0, 0, .85), .03, .9, (.4, 1, .85), parent=arm, verts=8).data.materials[0] = mat((.4, 1, .85), .3, emit=7)
        sphere((0, 0, 1.35), .05, (1, .9, .5), parent=arm, emit=12, seg=10)
    random.seed(8)
    for k in range(40):
        sphere((random.uniform(-2.2, 2.2), .1, random.uniform(-1.5, 2.5)), .015, (1, 1, 1), parent=aura, emit=10, seg=6)
    moon = bpy.data.lights.new("moon", "AREA"); moon.energy = 0; moon.size = 3; moon.color = (.45, .6, 1)
    mo = bpy.data.objects.new("moon", moon); sc.collection.objects.link(mo); mo.location = (60.5, -1.6, 4); mo.rotation_euler = (math.radians(35), 0, 0); mo.visible_camera = False
    face = bpy.data.lights.new("face", "POINT"); face.energy = 0; face.color = (.4, .95, 1); face.shadow_soft_size = .2
    fo = bpy.data.objects.new("face", face); sc.collection.objects.link(fo); fo.location = (60, -.5, 1.25); fo.visible_camera = False
    bg = sky.inputs[0]
    def skyk(t, col, st, sun_e, sun_c, hold=True):
        if hold:
            fr = F(t) - 1
            bg.keyframe_insert("default_value", frame=fr); sky.inputs[1].keyframe_insert("default_value", frame=fr)
            SUN.data.keyframe_insert("energy", frame=fr); SUN.data.keyframe_insert("color", frame=fr)
        bg.default_value = (*col, 1); bg.keyframe_insert("default_value", frame=F(t))
        sky.inputs[1].default_value = st; sky.inputs[1].keyframe_insert("default_value", frame=F(t))
        SUN.data.energy = sun_e; SUN.data.keyframe_insert("energy", frame=F(t)); SUN.data.color = sun_c; SUN.data.keyframe_insert("color", frame=F(t))
    def ek(light, t, e): light.energy = e; light.keyframe_insert("energy", frame=F(t))
    def ek0(light, t, e): ek(light, t - 1 / FPS, light.energy); ek(light, t, e)
    red = ((.55, .13, .05), 1.0, 2.4, (1, .55, .35))
    def titan_up(t): tt.place(t, (TT[0], TT[1], -1.5), 0); tt.mood(t, "neutral")
    # 1 — the sky burns, the titan rises
    a, b = shot(0); d = b - a
    skyk(a, *red, hold=False)
    cam(a, (0, -15, 3.2), (0, 14, 7), 26, loc2=(0, -12.5, 3.0), t2=b)
    tt.place(a, (TT[0], TT[1], -17), 0); kl(tt.root, a + d * .1, (TT[0], TT[1], -17)); kl(tt.root, a + d * .75, (TT[0], TT[1], -1.5)); tt.mood(a, "neutral")
    G.place(a, (0, 3, 3.8), 180)
    # 2 — the guardian on the temple roof
    a, b = shot(1); d = b - a
    cam(a, (1.1, .2, 4.4), (0, 3, 4.9), 30, loc2=(1.0, -.2, 5.2), tgt2=(0, 20, 9), t2=b)
    titan_up(a); G.place(a, (0, 3, 3.8), 180)
    kr(G.arms[1], a, (0, 0, 0)); kr(G.arms[1], a + d * .5, (0, 0, -15))
    # 3 — the titan strikes, the guardian leaps
    a, b = shot(2); d = b - a
    cam(a, (10, -5, 10), (0, 18, 8), 24, loc2=(9, -4, 10.5), t2=b)
    titan_up(a); kr(tt.arms[1], a, (0, 0, 0)); kr(tt.arms[1], a + d * .3, (-160, 0, 0)); kr(tt.arms[1], a + d * .6, (-35, 0, 0))
    kr(tt.body, a, (0, 0, 0)); kr(tt.body, a + d * .6, (-14, 0, 0))
    G.place(a, (0, 3, 3.8), 180); kl(G.root, a + d * .35, (0, 3, 3.8)); kl(G.root, a + d * .55, (0, 7, 7.5)); kl(G.root, a + d * .75, (0, 11, 9.5))
    kr(G.body, a + d * .35, (0, 0, 0)); kr(G.body, a + d * .6, (-40, 0, 0))
    hit = a + d * .6
    random.seed(3)
    for k in range(14):
        r = cube(OFF, (.4, .35, .3), (.2, .1, .08), bevel=.05)
        p0 = (random.uniform(-3, 3), 20.5 + random.uniform(-1, 1), 1)
        cut(r, hit, loc=p0); kl(r, hit + .9, (p0[0] * 3, p0[1] + random.uniform(-6, 2), random.uniform(5, 11)))
        cut(r, b, loc=OFF)
    cut(flash, hit, loc=(0, 20.5, 2)); ks(flash, hit, 0); ks(flash, hit + .15, 3); ks(flash, hit + .6, 0); cut(flash, b, loc=OFF)
    # 4 — he fell: the canyon
    a, b = shot(3); d = b - a
    skyk(a, (.04, .04, .09), .6, .0, (.6, .7, 1)); ek0(moon, a, 260); emb.location = (60, 2, 8)
    cam(a, (60.2, -2.4, 1.0), (60, 0, .8), 38, loc2=(60.15, -1.9, 1.0), t2=b)
    hide = (0, 300, 0)
    G.sit(a, (60, .05, .36 - G.hip * .78 + .04), 0); G.mood(a, "sad"); G.look(a, 0, 28, .01); G.look(b - .9, 0, 8, .8)
    for e in G.eyes: ks(e, a, (1, 1, .3))
    # 5 — his eyes open: galaxies
    a, b = shot(4); d = b - a
    G.sit(a, (60, .05, .36 - G.hip * .78 + .04), 0); G.look(a, 0, 0, .01); G.mood(a, "neutral")
    hz_ = .36 - G.hip * .78 + .04 + 1.13
    cam(a, (60, -.82, hz_ + .02), (60, 0, hz_), 50, loc2=(60, -.66, hz_ + .01), t2=b)
    for e in G.eyes: ks(e, a, (1, 1, .08)); ks(e, a + d * .3, (1, 1, .08)); ks(e, a + d * .3 + .15, (1, 1, 1.15))
    for ir in irises: ks(ir, a + d * .3, 0); ks(ir, a + d * .3 + .2, 1.1); ks(ir, b, 1.0)
    for sw in swirls:
        ks(sw, a + d * .3, 0); ks(sw, a + d * .3 + .3, 1); kr(sw, a + d * .3, (0, 0, 0)); kr(sw, b + 5, (0, 900, 0))
    ek0(face, a, 0); ek(face, a + d * .3, 0); ek(face, a + d * .3 + .3, 3); ek(face, b, 1.5)
    # 6 — the stars answer: cosmic form
    a, b = shot(5); d = b - a
    skyk(a, (.02, .12, .1), .9, 0, (.6, .7, 1))
    ek0(face, a, 0)
    G.place(a, (60, .3, 0), 0); G.mood(a, "neutral"); kl(G.root, a + d * .5, (60, .3, .6))
    for e in G.eyes: ks(e, a, (1, 1, 1))
    for ir in irises: ks(ir, a, 1)
    kr(G.arms[1], a, (0, 0, 0)); kr(G.arms[1], a + d * .5, (0, 0, -40))
    cut(aura, a, loc=(60, .55, 1.5)); kl(aura, a + d * .5, (60, .55, 2.1)); ks(aura, a, 0); ks(aura, a + d * .45, 1.15); ks(aura, b, 1.0)
    kr(aura, a, (0, 0, 0)); kr(aura, b, (0, 40, 0))
    cam(a, (60, -3.4, .4), (60, 0, 1.2), 26, loc2=(60, -3.0, .5), tgt2=(60, 0, 2.3), t2=b)
    # 7 — one arrow
    a, b = shot(6); d = b - a
    skyk(a, *red); ek0(moon, a, 0); emb.location = (0, 8, 14); cut(aura, a, loc=OFF)
    titan_up(a); kr(tt.arms[1], a, (-35, 0, 0)); kr(tt.body, a, (-14, 0, 0))
    gp0, gp1 = (2, 6, 8.5), (1.2, 12, 10.5)
    G.place(a, gp0, 180); kl(G.root, b, gp1); kr(G.body, a, (-25, 0, 0))
    kr(G.arms[0], a, (-90, 0, 0)); kr(G.arms[1], a, (-90, 0, 0)); kr(G.arms[1], a + d * .4, (-90, 0, 0)); kr(G.arms[1], a + d * .5, (-60, 0, 0))
    cam(a, (5.5, 2.5, 9.5), (1, 14, 9), 28, loc2=(4.8, 6.5, 10.5), tgt2=(0, 24, 6.5), t2=b)
    rel = a + d * .48; chest = (0, 26.4, 5.8)
    cut(arrow, a, loc=OFF); cut(arrow, rel - .05, loc=(gp0[0] + (gp1[0] - gp0[0]) * .48, gp0[1] + (gp1[1] - gp0[1]) * .48 + .7, gp0[2] + (gp1[2] - gp0[2]) * .48 + .9))
    kl(arrow, rel + .6, chest); cut(arrow, rel + .65, loc=OFF)
    cut(flash, rel + .6, loc=chest); ks(flash, rel + .6, 0); ks(flash, rel + .8, 4); ks(flash, b, 2.5)
    # 8 — dawn: the titan crumbles
    a, b = shot(7); d = b - a
    skyk(a, (.95, .55, .35), 1.0, 2.6, (1, .75, .5)); skyk(b, (.7, .78, .95), 1.1, 3.2, (1, .92, .8), hold=False)
    emb.location = OFF; cut(flash, a, loc=chest); ks(flash, a, 2.5); ks(flash, a + .6, 0)
    tt.hide(a)
    random.seed(13)
    for k in range(110):
        c = cube(OFF, (.25, .25, .25), (1, .5, .15) if k % 3 else (.12, .09, .08), bevel=0)
        if k % 3: c.data.materials[0] = mat((1, .6, .2), .5, emit=5)
        p0 = (random.uniform(-3, 3), 27 + random.uniform(-1.5, 1.5), random.uniform(2, 15))
        cut(c, a, loc=p0); kl(c, b, (p0[0] + random.uniform(-2, 2), p0[1] + random.uniform(-2, 2), p0[2] - random.uniform(6, 12)))
        ks(c, a + d * .4, .25); ks(c, b - .3, 0)
    G.place(a, (0, 4, 6.5), 0); G.mood(a, "happy"); kl(G.root, b, (0, 4, 6.9))
    kr(G.arms[0], a, (0, 0, 0))
    cam(a, (0, -9, 4.5), (0, 6, 6.8), 32, loc2=(0, -13, 4.2), tgt2=(0, 8, 7.5), t2=b)
    return "The Boy Who Stopped a Titan"


def hospital():
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 2, 0)); assign(bpy.context.object, mat((.5, .52, .55), .12))
    cube((0, 4.4, 2.3), (8, .1, 2.3), (.62, .72, .72), bevel=0)
    cube((-4.6, 2, 2.3), (.1, 5, 2.3), (.58, .68, .7), bevel=0)
    cube((0, 4.28, .5), (8, .03, .5), (.35, .6, .62), bevel=0)
    text("CITY HOSPITAL", (-1.2, 4.25, 3.6), .4, (.1, .35, .55)).rotation_euler = (math.radians(90), 0, 0)
    cube((-1.2, 4.27, 3.0), (.12, .01, .35), (.85, .1, .1), bevel=0); cube((-1.2, 4.26, 3.0), (.35, .01, .12), (.85, .1, .1), bevel=0)
    for dx in (-.42, .42):
        cube((3.3 + dx, 2.58, 1.1), (.4, .03, 1.1), (.75, .8, .85), bevel=.01)
        cube((3.3 + dx, 2.55, 1.4), (.15, .01, .15), (.7, .85, 1), bevel=0).data.materials[0] = mat((.75, .88, 1), .1, emit=1.2)
    cube((3.3, 2.6, 2.35), (.85, .04, .15), (.1, .1, .1), bevel=0)
    text("SURGERY", (3.3, 2.555, 2.35), .16, (1, .2, .15)).rotation_euler = (math.radians(90), 0, 0)
    cube((3.3, 3.5, 2.3), (.9, .9, .05), (.8, .85, .85), bevel=0)
    cube((1.25, 1.55, .55), (.75, .3, .55), (.9, .92, .95), bevel=.02); cube((1.25, 1.55, 1.12), (.8, .34, .03), (.35, .6, .62), bevel=.01)
    cube((1.0, 1.6, 1.25), (.18, .12, .12), (.15, .15, .18), bevel=.01)
    for k in range(5):
        x = -3.6 + k * .62; cube((x, 3.6, .45), (.26, .24, .04), (.25, .5, .7), bevel=.02); cube((x, 3.82, .72), (.26, .03, .26), (.25, .5, .7), bevel=.02)
        cyl((x, 3.6, .22), .03, .44, (.6, .6, .62), verts=8)
    cyl((-4.1, 1.0, .25), .22, .5, (.85, .85, .82), verts=16); sphere((-4.1, 1.0, .8), .4, (.2, .55, .2), seg=16, rough=.8)
    for x, y in ((-2.5, 1.0), (1.0, 1.2), (-1, 3)):
        l = bpy.data.lights.new("hl", "AREA"); l.energy = 55; l.size = 2.2; l.color = (.95, .98, 1)
        lo = bpy.data.objects.new("hl", l); sc.collection.objects.link(lo); lo.location = (x, y, 4.4)
        cube((x, y, 4.55), (.6, .3, .02), (1, 1, 1), bevel=0).data.materials[0] = mat((1, 1, 1), .2, emit=1.5)
    l = bpy.data.lights.new("fill", "AREA"); l.energy = 40; l.size = 3; l.color = (1, .98, .95)
    lo = bpy.data.objects.new("fill", l); sc.collection.objects.link(lo); lo.location = (0, -2.5, 2.6); lo.rotation_euler = (math.radians(70), 0, 0)

def story_hospital():
    global DOF
    DOF = 4.0; sc.cycles.samples = 14
    world((.85, .9, .92), .2); hospital()
    raj = Person(.98, top=(.35, .38, .42), pants=(.2, .25, .4), hair=(.1, .07, .05), shoes=(.9, .9, .9))
    sphere((0, .17, .2), (.2, .08, .16), (.3, .33, .37), parent=raj.head)                       # hood
    bagp = empty((0, .2, raj.hip + .35), raj.body); cube((0, 0, 0), (.15, .07, .2), (.15, .15, .18), parent=bagp, bevel=.03)  # backpack
    sm = Person(.96, top=(.55, .8, .9), pants=(.55, .8, .9), hair=(.12, .07, .04), shoes=(.95, .95, .95), pigtails=False)
    for x, z in ((-.16, .12), (.16, .12), (0, .3)): sphere((x, .06, z), .1, (.12, .07, .04), parent=sm.head)
    cloth = empty((0, -.05, -.03), sm.hand); cube((0, 0, 0), (.06, .015, .09), (.95, .95, .95), parent=cloth, bevel=.005)
    mg = Person(1.04, top=(.25, .55, .5), pants=(.25, .55, .5), hair=(.5, .5, .5), shoes=(.9, .9, .9))
    cyl((0, 0, .36), .2, .08, (.25, .55, .5), parent=mg.head, verts=20)                         # surgical cap
    cube((0, -.205, mg.hip + .5), (.04, .01, .05), (1, 1, 1), parent=mg.body, bevel=.005)
    folder = empty((0, -.05, -.05), mg.hand); cube((0, 0, 0), (.1, .015, .13), (.2, .45, .7), parent=folder, bevel=.005)
    def talk(p, t0, t1):
        t = t0
        while t < t1 - .2:
            ks(p.mouth_open, t, (1, 1, 1)); ks(p.mouth_open, t + .11, (1, 1, .25)); t += .22
        ks(p.mouth_open, t1, (0, 0, 0))
    def front(p0, rz, dist, z, tz, dist2=None):
        r = math.radians(rz); hx, hy = math.sin(r), -math.cos(r)
        d2 = dist2 or dist * .88
        return (p0[0] + hx * dist, p0[1] + hy * dist, z), (p0[0], p0[1], tz), (p0[0] + hx * d2, p0[1] + hy * d2, z - .02)
    R0, RR = (-.75, 1.05, 0), 65
    S0, SR = (.3, .85, 0), -65
    SEAT = (-2.36, 3.5, .49 - raj.hip * .98 + .04)
    MD = (3.3, 2.3, 0)
    cup = empty(OFF); cyl((0, 0, .05), .04, .1, (.95, .95, .92), parent=cup, verts=14); cyl((0, 0, .1), .041, .01, (.35, .2, .1), parent=cup, verts=14)
    def base(t, raj_at=None):
        sm.place(t, S0, SR); sm.mood(t, "neutral")
    # 0 — wide: Rao walks in
    a, b = shot(0); d = b - a
    cam(a, (.2, -2.6, 1.5), (-.6, 1.6, 1.0), 26, loc2=(.15, -2.2, 1.45), t2=b, focus=raj.root)
    base(a); mg.hide(a)
    raj.place(a, (-3.6, -.6, 0), 60); raj.walk(a + .2, a + d * .75, (-3.6, -.6, 0), R0); raj.turn(a + d * .75, a + d * .85, RR); raj.mood(a, "neutral")
    # 1 — receptionist: visiting hours
    a, b = shot(1); d = b - a; ln = LINES[1]
    c1, t1_, c2 = front(S0, SR, 1.7, 1.38, 1.12); cam(a, c1, t1_, 40, loc2=c2, t2=b, focus=sm.root)
    base(a); raj.place(a, R0, RR); raj.mood(a, "neutral"); talk(sm, ln["start"], ln["end"])
    # 2 — Rao: old hoodie, he nods
    a, b = shot(2); d = b - a
    c1, t1_, c2 = front(R0, RR, 1.5, 1.32, 1.12); cam(a, c1, t1_, 40, loc2=c2, t2=b, focus=raj.root)
    base(a); raj.place(a, R0, RR); raj.mood(a, "neutral")
    raj.look(a + d * .55, 0, 14, .25); raj.look(a + d * .7, 0, -2, .25); raj.look(a + d * .82, 0, 12, .2); raj.look(a + d * .92, 0, 0, .2)
    # 3 — she points to the waiting room
    a, b = shot(3); d = b - a; ln = LINES[3]
    c1, t1_, c2 = front(S0, SR, 1.9, 1.4, 1.1); cam(a, c1, t1_, 34, loc2=c2, t2=b, focus=sm.root)
    base(a); raj.place(a, R0, RR); talk(sm, ln["start"], ln["end"])
    kr(sm.arms[1], a + .3, (0, 0, 0)); kr(sm.arms[1], a + .8, (-80, 0, 35)); kr(sm.arms[1], b - .3, (-80, 0, 35)); kr(sm.arms[1], b, (0, 0, 0))
    raj.look(a + d * .5, 45, 0, .4)
    # 4 — he sits and waits (wide); people pass
    a, b = shot(4); d = b - a
    cam(a, (-1.2, -1.6, 1.25), (-2.3, 3.4, .8), 30, loc2=(-1.3, -.9, 1.15), t2=b, focus=raj.root)
    base(a); raj.sit(a, SEAT, 0); raj.mood(a, "neutral"); raj.look(a, 0, 10, .01)
    raj.look(a + d * .4, -30, 5, .5); raj.look(a + d * .8, 0, 10, .5)
    mg.place(a, (-4.0, 1.6, 0), -90); mg.walk(a + .2, b, (-4.0, 1.6, 0), (1.5, 2.0, 0)); mg.mood(a, "neutral")
    # 5 — the chief surgeon runs out of SURGERY
    a, b = shot(5); d = b - a; ln = LINES[5]
    cam(a, (.6, -1.4, 1.5), None, 28, loc2=(.2, -1.0, 1.45), t2=b, follow=mg)
    base(a); raj.sit(a, SEAT, 0); raj.mood(a, "neutral")
    MG1 = (-1.75, 2.75, 0)
    mg.place(a, MD, 160); mg.walk(a, a + d * .6, MD, MG1, run=True); mg.turn(a + d * .6, a + d * .7, 150)
    mg.mood(a, "happy"); talk(mg, ln["start"], ln["end"]); kr(mg.arms[1], a, (-70, 0, 0))
    sm.look(a + d * .3, 50, 0, .3)
    # 6 — silent close-up: the receptionist
    a, b = shot(6); d = b - a
    c1, t1_, c2 = front(S0, SR, 1.25, 1.22, 1.16, 1.05); cam(a, c1, t1_, 50, loc2=c2, t2=b, focus=sm.root)
    base(a); sm.look(a, 50, 0, .01); raj.sit(a, SEAT, 0); mg.place(a, MG1, 150)
    sm.mood(a + d * .3, "worried", .4); sm.blink(a + d * .6); sm.look(a + d * .2, 25, -8, .6)
    kr(sm.arms[1], a, (-40, 0, 0)); kr(sm.arms[1], a + d * .5, (0, 0, 0))
    # 7 — Rao stands: "Just over there."
    a, b = shot(7); d = b - a; ln = LINES[7]
    RS = (SEAT[0], SEAT[1] - .25, 0)
    cam(a, (-2.0, 1.4, 1.3), (-2.3, 3.3, 1.15), 36, loc2=(-2.0, 1.6, 1.28), t2=b, focus=raj.root)
    base(a); mg.place(a, MG1, 150); mg.mood(a, "happy")
    raj.place(a, RS, -15); raj.mood(a, "happy"); talk(raj, ln["start"], ln["end"])
    kr(raj.arms[1], a, (0, 0, 0)); kr(raj.arms[1], a + .4, (-85, 0, 25)); kr(raj.arms[1], b, (-85, 0, 25))
    # 8 — three hours later: the doors open, he walks out
    a, b = shot(8); d = b - a
    cam(a, (1.6, -.6, 1.35), (3.2, 2.4, 1.1), 30, loc2=(1.7, -.3, 1.3), t2=b, focus=raj.root)
    base(a); sm.mood(a, "worried"); mg.hide(a)
    cut(bagp, a, loc=OFF)
    capr = empty((0, 0, .36), raj.head); cyl((0, 0, 0), .2, .08, (.25, .55, .5), parent=capr, verts=20); ks(capr, 0, 0); ks(capr, a - .05, 0); ks(capr, a, 1)
    raj.place(a, (3.3, 2.5, 0), 200); raj.walk(a + .5, b, (3.3, 2.5, 0), (1.8, .6, 0)); raj.mood(a, "neutral"); raj.mood(a + d * .6, "happy")
    # 9 — receptionist: thank you, sorry (with a coffee)
    a, b = shot(9); d = b - a; ln = LINES[9]
    RE = (.8, .2, 0)
    c1, t1_, c2 = front(S0, SR, 1.7, 1.38, 1.12); cam(a, c1, t1_, 38, loc2=c2, t2=b, focus=sm.root)
    sm.place(a, S0, SR); sm.mood(a, "happy"); talk(sm, ln["start"], ln["end"])
    raj.place(a, R0, RR); raj.mood(a, "happy")
    cut(cup, a, loc=(0, 0, 0)); cup.parent = sm.hand
    sm.reach(a + .2, 1.2, side=1, ang=-60, bend=0)
    # 10 — he smiles: "Visiting hours start at noon."
    a, b = shot(10); d = b - a; ln = LINES[10]
    c1, t1_, c2 = front(R0, RR, 1.4, 1.3, 1.14); cam(a, c1, t1_, 40, loc2=c2, t2=b, focus=raj.root)
    sm.place(a, S0, SR); sm.mood(a, "happy"); raj.place(a, R0, RR); raj.mood(a, "happy"); talk(raj, ln["start"], ln["end"])
    raj.look(ln["end"] + .2, 20, 0, .3)
    return "They Thought He Was Just a Visitor"

STORIES = {"sandwich": story_sandwich, "trees": story_trees, "umbrella": story_umbrella, "porch": story_porch, "gym": story_gym, "airport": story_airport, "sweeper1": story_sweeper1, "restaurant": story_restaurant, "sweeper2": story_sweeper2, "showroom": story_showroom, "chess": story_chess, "epic": story_epic, "hospital": story_hospital}
STORIES[STORY]()
if os.environ.get("DBG"): exec(open(os.environ["DBG"]).read()); sys.exit(0)
sc.frame_start, sc.frame_end = 1, F(DUR)
sc.render.image_settings.file_format = "PNG"
if STILL >= 0:
    sc.frame_set(F(STILL)); sc.render.filepath = os.path.join(OUT, f"still_{STILL:05.1f}.png")
    bpy.ops.render.render(write_still=True)
else:
    sc.frame_step = STEP; sc.render.use_overwrite = False; sc.render.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
