# Cast v2: fur, expressive faces (blinking lids, brows, smile/frown, open mouth), glossy eyes with
# coloured irises, and a livelier walk. exec'd by tiko3d.py right after the v1 classes; it upgrades them in place
# and keeps the same API, so every episode script works unchanged.
import bmesh as _bm

def fur(obj, length, count=1400, children=12, rough=.04, clump=.15):
    """Short particle-hair fur on a body part, using the part's own material."""
    m = obj.modifiers.new("fur", "PARTICLE_SYSTEM"); ps = m.particle_system; s = ps.settings
    s.type = "HAIR"; s.use_advanced_hair = True; s.hair_length = length; s.count = count
    s.emit_from = "FACE"; s.use_emit_random = True; s.use_even_distribution = True
    s.child_type = "INTERPOLATED"; s.rendered_child_count = children; s.child_percent = 2
    s.roughness_2 = rough; s.roughness_2_size = .6; s.roughness_endpoint = rough * .6
    s.clump_factor = clump; s.child_length = 1.0
    s.root_radius = 1.0; s.tip_radius = 0.0; s.radius_scale = .004 if length < .06 else .006
    s.render_type = "PATH"; s.display_step = 3; s.render_step = 3
    s.material = 1
    ps.seed = sum(map(ord, obj.name)) % 1000
    return ps

def _arc(parent, loc, w, col):
    """A dark U-shaped lip line (smile when y-scale is +1, frown when -1, flat near 0)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=w, minor_radius=w * .09, major_segments=36, minor_segments=8, location=(0, 0, 0))
    o = bpy.context.object
    bm = _bm.new(); bm.from_mesh(o.data)
    _bm.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -w * .45], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat(col, .4)); o.parent = parent; o.location = (loc[0], loc[1], loc[2] + w * .45); o.rotation_euler = (math.radians(90), 0, 0)
    return o

def _is_desc(o, root):
    p = o.parent
    while p is not None:
        if p == root: return True
        p = p.parent
    return False

# ---------------- eyes with iris, lids and brows
def eyes(self, h, x, y, z, r, iris=BLK, lid=None):
    self.pupils = []; self.lids = []; self.brows = []
    ic = getattr(self, "IRIS", (.35, .2, .1))
    for sx in (-1, 1):
        sphere((sx * x, y, z), (r, r * .72, r * 1.18), WHT, h, seg=32, rough=.06)
        p = empty((sx * x, y - r * .5, z), h)
        sphere((0, 0, 0), (r * .66, r * .32, r * .76), ic, p, seg=24, rough=.08)                 # coloured iris
        sphere((0, -r * .06, 0), (r * .38, r * .3, r * .46), BLK, p, seg=20, rough=.05)            # pupil
        sphere((r * .24, -r * .34, r * .3), (r * .18, r * .08, r * .2), WHT, p, seg=10, emit=2.5)   # big highlight
        sphere((-r * .2, -r * .32, -r * .28), (r * .08, r * .05, r * .09), WHT, p, seg=8, emit=2.0)  # small highlight
        self.pupils.append(p)
        lid_o = sphere((sx * x, y - r * .02, z), (r * 1.08, r * .82, r * 1.25), getattr(self, "LIDC", (.5, .3, .15)), h, seg=24); lid_o["nofur"] = 1
        self.lids.append((lid_o, Vector((sx * x, y - r * .02, z)), r))
        bp = empty((sx * x, y - r * .45, z + r * 1.3), h); bp["sx"] = sx; bp["r"] = r
        b = sphere((0, 0, 0), (r * .85, r * .22, r * .2), getattr(self, "BROWC", (.2, .1, .05)), bp, seg=14)
        b.rotation_euler = (0, math.radians(sx * -8), 0)
        self.brows.append(bp)

def _lid(self, t, openness):
    """openness 1 = fully open (lid tucked above the eye), 0 = closed."""
    for o, c, r in self.lids:
        sz = max(.08, 1 - openness)
        kl(o, t, (c.x, c.y, c.z + r * 1.25 * (1 - sz)))
        ks(o, t, (r * 1.08, r * .82, r * 1.25 * sz))

def blink(self, t):
    log = sorted(getattr(self, "_facelog", [(0, self.LIDREST)]))
    if any(abs(t - ft) < .35 for ft, _ in log): return
    lr = self.LIDREST
    for ft, l in log:
        if ft <= t: lr = l
    if lr > .6: return
    rest = 1 - lr
    _lid(self, t - .01, rest); _lid(self, t + .06, 0); _lid(self, t + .16, rest)

def auto_blink(self, t0, t1, seed=0):
    rnd = random.Random(seed); t = t0 + rnd.uniform(.8, 2.5)
    while t < t1:
        self._blinks = getattr(self, "_blinks", []) + [t]; t += rnd.uniform(2.6, 4.8)

FACES = {  # brow lift (r units), brow tilt (deg, + = inner end up = sad), smile (+1 smile, -1 frown), lid rest closed-ness, mouth open
    "neutral": (0, 0, .55, None, 0), "happy": (.25, 0, 1.0, None, 0), "laugh": (.3, 0, 1.0, .45, .8),
    "sad": (.1, 22, -.8, .35, 0), "angry": (-.25, -24, -.7, .3, 0), "shock": (.6, 6, .1, 0, 1.0),
    "smirk": (.15, -12, .8, .45, 0), "scared": (.45, 18, -.6, 0, .5), "determined": (-.15, -14, .35, .25, 0),
}
def face(self, t, kind="neutral"):
    lift, tilt, smile, lidrest, mo = FACES[kind]
    lr = self.LIDREST if lidrest is None else max(lidrest, 0 if kind in ("shock", "scared") else self.LIDREST * .6)
    self._lidrest_now = lr; self._facelog = getattr(self, "_facelog", []) + [(t, lr)]
    for bp in self.brows:
        r = bp["r"]; base = bp.get("z0")
        if base is None: bp["z0"] = base = bp.location.z
        kl(bp, t, (bp.location.x, bp.location.y, base + lift * r * 1.6))
        kr(bp, t, (0, -bp["sx"] * tilt, 0))
    if hasattr(self, "arc"):
        w = self.arc_w; ks(self.arc, t, (1, smile if abs(smile) > .12 else .12, 1))
    if hasattr(self, "mo"):
        w, d, z = self.mo_s; ks(self.mo, t, (w, d, z * (.15 + 2.8 * mo)))
    _lid(self, t, 1 - lr)
    sp = 1.0 if kind != "shock" else .75
    for p in self.pupils: ks(p, t, (sp, 1, sp))

def mouth(self, h, loc, w):
    self.arc = _arc(h, (loc[0], loc[1], loc[2] + w * .25), w * 1.05, (.18, .05, .04)); self.arc_w = w
    self.mo = sphere((loc[0], loc[1] + w * .25, loc[2]), (w * .85, w * .38, w * .45), (.12, .02, .03), h, seg=16, rough=.5)
    sphere((0, -.35, -.55), (.5, .45, .3), (.85, .3, .35), self.mo, seg=12)   # tongue, inside the mouth
    self.mo_s = (w * .85, w * .38, w * .45)

def talk(self, t0, t1):
    w, d, z = self.mo_s; k = t0; i = 0; rnd = random.Random(int(t0 * 10))
    while k < t1 - .1:
        ks(self.mo, k, (w * (1 if i % 2 else .9), d, z * (rnd.uniform(1.6, 3.0) if i % 2 else .3))); k += .11 + .05 * rnd.random(); i += 1
    ks(self.mo, t1, (w, d, z * .15))

def walk(self, t, x1, y1, dur, rz=None, bounce=.08, steps_per_s=4, z1=None):
    p = Vector(self.root.location); n = max(1, int(dur * steps_per_s)); z1 = p.z if z1 is None else z1
    if rz is None and (abs(x1 - p.x) + abs(y1 - p.y)) > .05:
        rz = math.degrees(math.atan2(x1 - p.x, -(y1 - p.y)))
        kr(self.root, t - .2, tuple(math.degrees(v) for v in self.root.rotation_euler))
    kr(self.rig, t - .05, (0, 0, 0))
    for i in range(n + 1):
        a = i / n; ts = t + dur * a
        self.at(ts, p.x + (x1 - p.x) * a, p.y + (y1 - p.y) * a, p.z + (z1 - p.z) * a + (bounce if i % 2 else 0), rz)
        kr(self.rig, ts, (4, 5 if i % 2 else -5, 0) if i < n else (0, 0, 0))                  # body sway + slight forward lean
        for j, L in enumerate(self.legs):
            fwd = (i + j) % 2
            kr(L, ts, (32 if fwd else -26, 0, 0))
            r0 = L.get("rest") or tuple(L.location); L["rest"] = r0
            kl(L, ts, (r0[0], r0[1], r0[2] + (.06 if fwd and i < n else 0)))
        for j, A in enumerate(self.arms):
            kr(A, ts, (-38 if (i + j) % 2 else 38, 0, A["side"] * 12))
    for L in self.legs: kr(L, t + dur + .12, (0, 0, 0))
    for A in self.arms: kr(A, t + dur + .12, (0, 0, A["side"] * 10))
    return t + dur

def _finish_blinks():
    """Called from finish(): bake the queued blinks (skipping ones that fall inside a deliberate eye change)."""
    for ch in list(TOONS):
        for t in getattr(ch, "_blinks", []): blink(ch, t)

def vis(self, t, on):
    """Show/hide a character by keyframing hide_render (never scale a furry character to 0: its hair blows up)."""
    parts = [o for o in bpy.data.objects if o.type == "MESH" and _is_desc(o, self.root)]
    if not getattr(self, "_vis_init", False):
        self._vis_init = True
        for o in parts: o.hide_render = False; o.keyframe_insert("hide_render", frame=0)
    for o in parts: o.hide_render = not on; o.keyframe_insert("hide_render", frame=F(t))
    for o in parts: o.hide_render = False

TOONS = []
_orig_toon_init = Toon.__init__
def _toon_init(self, loc, s):
    _orig_toon_init(self, loc, s); TOONS.append(self)
Toon.__init__ = _toon_init
for _n, _f in (("eyes", eyes), ("blink", blink), ("auto_blink", auto_blink), ("face", face), ("mouth", mouth), ("talk", talk), ("walk", walk), ("vis", vis)):
    setattr(Toon, _n, _f)

# mark which parts grow fur (value = length multiplier), by colour, after each class builds its parts
def _mark_fur(self, cols, mult=1.0):
    for o in bpy.data.objects:
        if o.type == "MESH" and _is_desc(o, self.root) and o.data.materials:
            c = tuple(round(v, 3) for v in o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
            for cc, m in cols:
                if all(abs(c[i] - cc[i]) < .002 for i in range(3)) and max(o.dimensions) > .12 and not o.get("nofur"):
                    o["fur_ok"] = m * mult

def _upgrade(cls, furcols, fur_len, iris, lid, brow, lidrest=0.0):
    base = cls.__init__
    def init(self, *a, **k):
        if not hasattr(self, "IRIS"):
            self.IRIS, self.LIDC, self.BROWC, self.LIDREST = iris, lid, brow, lidrest
        base(self, *a, **k)
        _mark_fur(self, furcols)
        for o in bpy.data.objects:
            if o.get("fur_ok") and _is_desc(o, self.root) and not o.modifiers.get("fur"):
                onhead = _is_desc(o, self.head)
                fur(o, fur_len * o["fur_ok"] * (.45 if onhead else 1), count=900 if max(o.dimensions) < .5 else 1800)
        self.face(0, "neutral"); self.auto_blink(0, 700, seed=len(TOONS) * 7)
    cls.__init__ = init

_upgrade(Tiko, [(Tiko.BODY, 1.0), (Tiko.FACE, .5)], .022, (.42, .22, .08), Tiko.BODY, (.2, .1, .04))
_upgrade(Bo, [(Bo.FUR, 1.0), (Bo.TAN, .55)], .04, (.38, .22, .1), Bo.FUR, (.22, .12, .05))
_upgrade(Grumble, [(Grumble.FUR, 1.0), (Grumble.TAN, .55)], .065, (.75, .45, .05), Grumble.FUR, (.06, .03, .01), lidrest=.25)
_upgrade(Snap, [(Snap.ORA, 1.0), (Snap.CRM, .7)], .028, (.15, .7, .2), Snap.ORA, (.45, .18, .03), lidrest=.35)

