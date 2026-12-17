"""3D Short: "Surprise Eggs! Count the Baby Chicks 1 to 5" — rendered with Blender.

Run:  blender -b -P tools/chicks3d.py -- OUT_DIR [ENGINE] [RES_PCT] [FRAME] [STEP]
  ENGINE: CYCLES. FRAME>0 renders a single still for testing; 0 renders the animation every STEP frames.
All models, materials and motion are built procedurally here (fully original).
"""
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/chicks"
ENGINE = argv[1] if len(argv) > 1 else "CYCLES"
RES = int(argv[2]) if len(argv) > 2 else 100
STILL = int(argv[3]) if len(argv) > 3 and argv[3] != "0" else None
STEP = int(argv[4]) if len(argv) > 4 else 1
os.makedirs(OUT, exist_ok=True)

FPS = 30
N = 5
INTRO, PER, OUTRO = 3.0, 3.2, 3.5
END = int((INTRO + N * PER + OUTRO) * FPS)
EGG_COLS = [(1.0, .45, .55), (.35, .7, 1.0), (.55, .9, .45), (1.0, .75, .25), (.75, .5, 1.0)]
NUM_COLS = [(1, .2, .3), (.1, .5, 1), (.1, .75, .3), (1, .55, 0), (.6, .3, 1)]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, END
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = RES
sc.render.engine = ENGINE
if ENGINE == "CYCLES":
    sc.cycles.device = "CPU"
    sc.cycles.samples = 28
    sc.cycles.adaptive_threshold = .05
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transparent_max_bounces = 2
    sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0

# ------------------------------------------------------------------ materials
def mat(name, col, rough=.45, emit=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m

def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)

def smooth(o, lvl=2):
    mod = o.modifiers.new("s", "SUBSURF"); mod.levels = lvl; mod.render_levels = lvl
    for p in o.data.polygons:
        p.use_smooth = True

def sphere(name, loc, scale, m, parent=None, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    for p in o.data.polygons:
        p.use_smooth = True
    assign(o, m)
    if parent:
        o.parent = parent
    return o

# ------------------------------------------------------------------ world, ground, light
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (.18, .55, 1.0, 1); bg.inputs["Strength"].default_value = .85

bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
ground = bpy.context.object; assign(ground, mat("grass", (.18, .62, .12), .8))
# soft rolling hills behind
for i, (x, y, s) in enumerate([(-6, 14, 7), (5, 16, 8), (0, 22, 10), (12, 20, 7), (-13, 19, 8)]):
    sphere(f"hill{i}", (x, y, -s * .55), (s, s * .7, s), mat(f"h{i}", (.12 + .04 * i, .55, .15), .9))
# clouds
for i, (x, z) in enumerate([(-5, 9), (4, 11), (0, 14), (7, 8.5)]):
    for j, (dx, dz, r) in enumerate([(0, 0, 1), (1.1, .3, 1.2), (2.2, 0, .9)]):
        sphere(f"cl{i}{j}", (x + dx, 25, z + dz), (r, r * .8, r), mat("cloud", (1, 1, 1), 1, emit=.6))
# flowers
import random
random.seed(3)
for i in range(26):
    x, y = random.uniform(-6, 6), random.uniform(-1.5, 8)
    if abs(x) < 4.3 and -1.0 < y < 2.2:
        continue
    c = random.choice([(1, .4, .6), (1, .9, .2), (.6, .5, 1), (1, 1, 1)])
    for k in range(5):
        a = k * 2 * math.pi / 5
        sphere(f"pet{i}{k}", (x + .13 * math.cos(a), y + .13 * math.sin(a), .06), (.1, .1, .04), mat(f"pc{i}", c, .6), seg=10)
    sphere(f"fc{i}", (x, y, .08), (.07, .07, .05), mat("fcen", (1, .7, .1)), seg=10)

sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.6; sun.angle = math.radians(12)
so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
fill = bpy.data.lights.new("fill", "AREA"); fill.energy = 250; fill.size = 8
fo = bpy.data.objects.new("fill", fill); sc.collection.objects.link(fo)
fo.location = (0, -9, 6); fo.rotation_euler = (math.radians(60), 0, 0)

# camera
cam = bpy.data.cameras.new("cam"); cam.lens = 30
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 26
cam.shift_y = .14
tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt); tgt.location = (0, .6, 1.3)
tc = co.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"

# ------------------------------------------------------------------ helpers for animation
def key_scale(o, f, s):
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s
    o.keyframe_insert("scale", frame=f)

def key_loc(o, f, loc):
    o.location = loc; o.keyframe_insert("location", frame=f)

def key_rot(o, f, rot):
    o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)

def pop_in(o, f0, s=1.0):
    key_scale(o, 1, 0.0); key_scale(o, f0, 0.0)
    key_scale(o, f0 + 6, s * 1.25); key_scale(o, f0 + 10, s * .9); key_scale(o, f0 + 14, s)

def text_obj(body, loc, size, col, name):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object; t.name = name
    t.data.body = body; t.data.size = size; t.data.extrude = .12; t.data.bevel_depth = .03
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    try:
        t.data.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf")
    except Exception:
        pass
    t.rotation_euler = (math.radians(90), 0, 0)
    assign(t, mat(name + "m", col, .3, emit=.25))
    return t

# ------------------------------------------------------------------ chick + egg
YELLOW, ORANGE, BLACK, WHITE = mat("y", (1, .82, .15), .55), mat("o", (1, .45, .05), .4), mat("k", (.02, .02, .02), .15), mat("w", (1, 1, 1), .2)
CHEEK = mat("ch", (1, .45, .5), .6)

def make_chick(name, loc):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.location = loc
    body = sphere(name + "b", (0, 0, .62), (.62, .58, .6), YELLOW, root)
    head = sphere(name + "h", (0, -.05, 1.3), (.45, .43, .43), YELLOW, root)
    sphere(name + "tuft", (0, 0, 1.75), (.08, .08, .16), YELLOW, root, seg=12)
    sphere(name + "tuft2", (.08, 0, 1.73), (.06, .06, .12), YELLOW, root, seg=12)
    bpy.ops.mesh.primitive_cone_add(radius1=.12, depth=.26, location=(0, -.5, 1.24), rotation=(math.radians(90), 0, 0))
    beak = bpy.context.object; assign(beak, ORANGE); beak.parent = root
    for sx in (-1, 1):
        sphere(name + f"e{sx}", (sx * .17, -.37, 1.38), (.11, .07, .14), BLACK, root, seg=16)
        sphere(name + f"eh{sx}", (sx * .17 + .04, -.44, 1.45), (.035, .02, .04), WHITE, root, seg=8)
        sphere(name + f"c{sx}", (sx * .28, -.33, 1.2), (.08, .03, .05), CHEEK, root, seg=10)
        w = sphere(name + f"w{sx}", (sx * .6, 0, .7), (.12, .3, .38), YELLOW, root)
        w.rotation_euler = (0, sx * math.radians(25), 0)
        sphere(name + f"f{sx}", (sx * .22, -.2, .04), (.14, .22, .05), ORANGE, root, seg=12)
    return root, head

def make_egg(name, loc, col, r=.5, cut=.6):
    """Real egg shape split into a bottom shell and a top cap (top pivots at the crack)."""
    import bmesh
    m = mat(name + "m", col, .25)
    Hh = 2.6 * r; cz = cut * Hh
    parts = []
    for keep_bottom in (True, False):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=r)
        for v in bm.verts:
            zn = v.co.z / r; k = 1 - .16 * zn
            v.co.x *= k; v.co.y *= k; v.co.z = v.co.z * 1.3 + r * 1.3
        # zig-zag crack line
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, cz), plane_no=(0, 0, 1),
                               clear_outer=keep_bottom, clear_inner=not keep_bottom)
        for v in bm.verts:
            if abs(v.co.z - cz) < 1e-4:
                ang = math.atan2(v.co.y, v.co.x)
                v.co.z += .07 * (1 if int((ang + math.pi) / (2 * math.pi) * 16) % 2 else -1)
            if not keep_bottom:
                v.co.z -= cz
        me = bpy.data.meshes.new(name + ("bot" if keep_bottom else "top")); bm.to_mesh(me); bm.free()
        for pl in me.polygons:
            pl.use_smooth = True
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o)
        o.location = (loc[0], loc[1], 0 if keep_bottom else cz)
        sol = o.modifiers.new("t", "SOLIDIFY"); sol.thickness = .03
        assign(o, m); parts.append(o)
    return parts[0], parts[1]

POS = [(-1.45, 1.1), (0.0, 1.1), (1.45, 1.1), (-.75, -.35), (.75, -.35)]
FALL = 0.35
numbers = []
for i in range(N):
    f0 = int((INTRO + i * PER) * FPS)
    x, y = POS[i]
    bot, top = make_egg(f"egg{i}", (x, y), EGG_COLS[i])
    # eggs drop in during intro, staggered
    fd = 5 + i * 6
    for o in (bot, top):
        z0 = o.location.z
        key_loc(o, 1, (o.location.x, o.location.y, z0 + 9)); key_loc(o, fd, (o.location.x, o.location.y, z0 + 9))
        key_loc(o, fd + 12, (o.location.x, o.location.y, z0)); key_loc(o, fd + 16, (o.location.x, o.location.y, z0 + .25))
        key_loc(o, fd + 20, (o.location.x, o.location.y, z0))
    # wobble before hatch
    for k, a in enumerate([0, 12, -12, 14, -14, 0]):
        for o in (bot, top):
            key_rot(o, f0 + k * 5, (0, math.radians(a), 0))
    # top shell flies off and spins away
    tz = top.location.z
    key_loc(top, f0 + 30, (x, y, tz)); key_loc(top, f0 + 48, (x + (1.5 if x >= 0 else -1.5), y, tz + 3.5))
    key_rot(top, f0 + 30, (0, 0, 0)); key_rot(top, f0 + 48, (math.radians(200), math.radians(90), 0))
    key_scale(top, f0 + 44, (.62, .62, .55)); key_scale(top, f0 + 52, 0.0)
    # bottom shell sinks and shrinks away after hatch
    key_scale(bot, f0 + 60, (.72, .72, .7)); key_scale(bot, f0 + 72, (.72 * .6, .72 * .6, .3))
    # chick pops up
    chick, head = make_chick(f"chick{i}", (x, y, 0))
    s = .62
    pop_in(chick, f0 + 30, s)
    # happy hops for the rest of the video
    for f in range(f0 + 48, END, 18):
        key_loc(chick, f, (x, y, 0)); key_loc(chick, f + 7, (x, y, .45)); key_loc(chick, f + 14, (x, y, 0))
    for f in range(f0 + 48, END, 24):
        key_rot(chick, f, (0, 0, math.radians(-10))); key_rot(chick, f + 12, (0, 0, math.radians(10)))
    # floating 3D number above
    num = text_obj(str(i + 1), (0, 2.2, 3.55), 2.2, NUM_COLS[i], f"num{i}")
    key_scale(num, 1, 0); key_scale(num, f0 + 30, 0); key_scale(num, f0 + 36, 1.3); key_scale(num, f0 + 42, 1.0)
    key_scale(num, f0 + int(PER * FPS) - 4, 1.0); key_scale(num, f0 + int(PER * FPS) + 2, 0)
    for f in range(f0 + 30, f0 + int(PER * FPS), 20):
        key_rot(num, f, (math.radians(90), 0, math.radians(-12))); key_rot(num, f + 10, (math.radians(90), 0, math.radians(12)))

# title + outro text
title = text_obj("Surprise\nEggs!", (0, 2.2, 3.6), .95, (1, .25, .55), "title")
key_scale(title, 1, 0); key_scale(title, 6, 1.2); key_scale(title, 12, 1); key_scale(title, int(INTRO * FPS) - 4, 1)
key_scale(title, int(INTRO * FPS) + 2, 0)
yay_f = int((INTRO + N * PER) * FPS)
yay = text_obj("YAY!\n5 Chicks!", (0, 2.2, 3.6), .9, (1, .25, .55), "yay")
key_scale(yay, 1, 0); key_scale(yay, yay_f, 0); key_scale(yay, yay_f + 6, 1.25); key_scale(yay, yay_f + 12, 1)
for f in range(yay_f + 12, END, 16):
    key_loc(yay, f, (0, 2.2, 3.6)); key_loc(yay, f + 8, (0, 2.2, 3.8))

# gentle camera push-in
key_loc(co, 1, (0, -5.9, 1.9)); key_loc(co, END, (0, -5.3, 1.75))

for a in bpy.data.actions:
    for fc in a.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.easing = "AUTO"

sc.render.image_settings.file_format = "PNG"
if STILL:
    sc.frame_set(STILL)
    sc.render.filepath = os.path.join(OUT, f"still_{STILL:04d}.png")
    bpy.ops.render.render(write_still=True)
else:
    sc.frame_step = STEP
    sc.render.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
print("END_FRAME", END)
