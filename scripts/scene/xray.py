"""InjectLab: parcels on a belt, once as the eye sees them and once as an X-ray machine does. Same camera, so the two line up.
python xray.py view=eye|ray [k=0.5]"""
from kit import *

view = ARGS.get("view", "eye")
LONG = 60.0
TALL = 9.6
W, H = 6000, int(6000 * TALL / LONG)
s = fresh(W, H, 96, transparent=True, look="AgX - Medium High Contrast" if view == "eye" else "None")
s.cycles.transparent_max_bounces = 160
s.cycles.max_bounces = 6
import random

random.seed(5)
TAU = math.pi * 2
IS_RAY = view == "ray"
if IS_RAY:
    s.view_settings.view_transform = "Standard"
    s.cycles.use_denoising = False

# What a scanner shows: every layer takes away some light. Orange is paper, food and wood, green is glass and
# plastic, blue is metal.
RAY = {"card": ("#ffd6a0", 0.24), "paper": ("#ffc88a", 0.16), "wood": ("#ff7f11", 0.50), "food": ("#ff6a00", 0.52), "plastic": ("#38b86c", 0.42), "glass": ("#12a35a", 0.50), "steel": ("#1b46c9", 0.86), "iron": ("#0b1f70", 0.96), "ink": ("#c43d00", 0.75)}


def skin(name, kind, **kw):
    if not IS_RAY:
        return mat(name, **kw)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    col, thick = RAY[kind]
    c = rgb(col)
    t = nt.nodes.new("ShaderNodeBsdfTransparent")
    # edges are thicker to look through, so they come out darker
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = thick * 0.62, min(1.0, thick * 1.25 + 0.1)
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(mr.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (1, 1, 1, 1)
    mx.inputs[7].default_value = (*c, 1)
    nt.links.new(mx.outputs[2], t.inputs[0])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(t.outputs[0], o.inputs[0])
    return m


card = skin("card", "card", color="#b98a57", rough=0.75)
tape = skin("tape", "plastic", color="#d9b47c", rough=0.25, coat=0.6)
white = skin("white", "paper", color="#f4f2ec", rough=0.6)
ink = skin("ink", "ink", color="#1a1a1a", rough=0.7)
kraft = skin("kraft", "card", color="#d8b98a", rough=0.8)
wood = skin("wood", "wood", color="#a56a35", rough=0.6)
steel = skin("steel", "steel", color="#c9cdd2", rough=0.2, metal=1)
iron = skin("iron", "iron", color="#44474c", rough=0.35, metal=1)
plastic = skin("plastic", "plastic", color="#2b2f36", rough=0.4)
glass = skin("glass", "glass", color="#cfe8dc", rough=0.05)
food = skin("food", "food", color="#8c5a2b", rough=0.6)
if not IS_RAY:
    for m, sc, st in ((card, 7, 0.12), (kraft, 9, 0.2), (white, 8, 0.05)):
        noise_bump(m, sc, st, 5, 0.03)


def shell(size, at, m, rot=0.0, bevel=0.03):
    """A closed box with real walls, so that its edges show in the scan."""
    o = box("shell", size, at, m, bevel, (0, rot, 0))
    if IS_RAY:
        k = o.modifiers.new("t", "SOLIDIFY")
        k.thickness = 0.05
    return o


def text(body, at, size, m, depth=0.012, font=None, rot=0.0):
    d = bpy.data.curves.new("t", "FONT")
    d.body, d.size, d.extrude = body, size, depth
    d.align_x = "LEFT"
    if font:
        d.font = bpy.data.fonts.load(font)
    o = bpy.data.objects.new("t", d)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (math.pi / 2, rot, 0)
    d.materials.append(m)
    return o


FONT = r"C:\Windows\Fonts\arialbd.ttf"
MONO = r"C:\Windows\Fonts\consolab.ttf"


def label(x, y, z, lines, size=0.23, w=2.7):
    h = 0.42 + len(lines) * size * 1.35
    box("label", (w, 0.02, h), (x, y - 0.012, z), white, 0)
    if IS_RAY:
        return
    for i, t in enumerate(lines):
        text(t, (x - w / 2 + 0.2, y - 0.03, z + h / 2 - 0.42 - i * size * 1.35), size if len(t) < 16 else size * 0.86, ink, 0.004, FONT)
    if not IS_RAY:
        for i in range(17):
            box("bar", (random.choice([0.02, 0.035, 0.05]), 0.01, 0.2), (x + w / 2 - 0.2 - i * 0.045, y - 0.026, z - h / 2 + 0.2), ink, 0)


def parcel(x, w, d, h, lines, m=card, lab=True):
    f = -d / 2
    shell((w, d, h), (x, 0, h / 2), m)
    box("tape", (0.42, d + 0.02, 0.012), (x, 0, h + 0.004), tape, 0)
    box("tape2", (0.42, 0.012, h * 0.24), (x, f - 0.006, h * 0.88), tape, 0)
    if lab:
        label(x - w * 0.12, f, h * 0.44, lines)
    return f


def turned(x, angle, make):
    """Builds the outside of a parcel, then turns it on the belt so that a second side shows."""
    before = set(bpy.data.objects)
    make()
    bpy.context.view_layer.update()
    from mathutils import Matrix
    r = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z") @ Matrix.Translation((-x, 0, 0))
    for o in set(bpy.data.objects) - before:
        o.matrix_world = r @ o.matrix_world


# belt
belt_m = skin("belt", "plastic", color="#17191c", rough=0.6)
if IS_RAY:
    for i in range(int(LONG / 0.62) + 2):
        cyl("roll", 0.22, 5.2, (-LONG / 2 + i * 0.62, 0, -0.42), plastic, (math.pi / 2, 0, 0), seg=32)
    box("belt", (LONG + 4, 5.2, 0.12), (0, 0, -0.07), plastic, 0)
else:
    noise_bump(belt_m, 50, 0.3)
    box("belt", (LONG + 4, 5.2, 0.14), (0, 0, -0.07), belt_m, 0.02)
    rail = mat("rail", "#b9bec4", rough=0.28, metal=1)
    box("rail", (LONG + 4, 0.18, 0.75), (0, -2.7, -0.55), rail, 0.05)
    for i in range(int(LONG / 0.62) + 2):
        cyl("roll", 0.2, 0.1, (-LONG / 2 + i * 0.62, -2.82, -0.42), rail, (math.pi / 2, 0, 0), 0.02, seg=32)

# ---- 1. a normal job: a padded envelope with a letter and a pen
x = -16.6
turned(x, 14, lambda: (shell((4.6, 0.5, 3.0), (x, 0, 1.52), kraft, 0.0, 0.2), label(x - 0.3, -0.25, 1.35, ["Kiran Traders", "Delivery date"])))
if IS_RAY:
    box("letter", (3.3, 0.02, 2.2), (x, 0, 1.45), white, 0)
    for i in range(6):
        box("line", (2.6 - (i % 3) * 0.5, 0.02, 0.05), (x - 0.25 + (i % 3) * -0.12, 0, 2.2 - i * 0.26), ink, 0)
    cyl("pen", 0.07, 2.3, (x + 0.5, 0.05, 1.0), plastic, (0, math.radians(68), 0), 0.02)
    cyl("nib", 0.03, 0.4, (x + 1.65, 0.05, 1.46), steel, (0, math.radians(68), 0))

# ---- 2. the attack: a plain parcel with a wooden horse inside, and the order inside the horse
x = -8.6
turned(x, -20, lambda: parcel(x, 6.4, 3.4, 5.2, ["Isha Verma", "Stock update"]))
if IS_RAY:
    g = 0.42
    bx = x - 0.1
    box("plank", (4.4, 1.5, 0.2), (bx, 0, g + 0.45), wood, 0.03)
    for sx in (-1.6, 1.6):
        for sy in (-0.85, 0.85):
            torus("wheel", 0.36, 0.09, (bx + sx, sy, g + 0.4), iron, (math.pi / 2, 0, 0), 60, 16)
            cyl("hub", 0.12, 0.2, (bx + sx, sy, g + 0.4), iron, (math.pi / 2, 0, 0))
        cyl("axle", 0.05, 1.8, (bx + sx, 0, g + 0.4), steel, (math.pi / 2, 0, 0))
    for sx, lean in ((-1.15, 0.10), (-0.75, -0.08), (0.75, 0.08), (1.15, -0.10)):
        box("leg", (0.34, 0.3, 1.5), (bx + sx, 0.35 if abs(sx) > 1 else -0.35, g + 1.25), wood, 0.05, (0, lean, 0))
    # body: a barrel of planks
    prof = [(0.0, -1.55), (0.5, -1.55), (0.78, -1.1), (0.88, 0), (0.78, 1.1), (0.5, 1.55), (0, 1.55)]
    b = lathe("body", prof, wood, 40)
    b.rotation_euler = (0, math.pi / 2, 0)
    b.location = (bx, 0, g + 2.35)
    for q in (-1.0, -0.35, 0.35, 1.0):
        torus("band", 0.86 - abs(q) * 0.08, 0.035, (bx + q, 0, g + 2.35), iron, (0, math.pi / 2, 0), 80, 10)

    def slab(pts, depth, m, y=0.0):
        n = len(pts)
        vs = [(px, y - depth / 2, pz) for px, pz in pts] + [(px, y + depth / 2, pz) for px, pz in pts]
        o = mesh("slab", vs, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m, smooth=False)
        return o
    nx, nz = bx + 1.0, g + 2.6
    slab([(nx - 0.45, nz - 0.1), (nx + 0.45, nz - 0.2), (nx + 0.95, nz + 0.95), (nx + 1.55, nz + 0.75), (nx + 1.72, nz + 1.05), (nx + 0.95, nz + 1.72), (nx + 0.72, nz + 1.98), (nx + 0.55, nz + 1.7), (nx + 0.12, nz + 1.1)], 0.42, wood)
    slab([(nx - 0.55, nz + 0.2), (nx - 0.2, nz + 0.35), (nx + 0.12, nz + 1.1), (nx + 0.55, nz + 1.7), (nx + 0.36, nz + 1.78), (nx - 0.2, nz + 1.15)], 0.16, food)
    ball("eye", 0.07, (nx + 0.92, 0, nz + 1.32), iron, 16)
    slab([(bx - 1.5, nz + 0.05), (bx - 1.95, nz - 0.2), (bx - 2.2, nz - 1.2), (bx - 1.95, nz - 1.15), (bx - 1.7, nz - 0.45)], 0.14, food)
    # what the horse carries
    for i, t in enumerate(["pay_invoice", "account 9911", "amount 5000"]):
        text(t, (bx - 1.02, -0.02, g + 2.62 - i * 0.36), 0.33, iron, 0.03, MONO)

# ---- 3. a normal job: a mug and a book
x = -0.4
turned(x, 24, lambda: parcel(x, 4.6, 3.0, 3.5, ["Omkar Repairs", "New contact number"]))
if IS_RAY:
    box("book", (2.9, 0.5, 0.4), (x - 0.4, 0.2, 0.5), white, 0.03)
    box("book2", (2.6, 0.5, 0.34), (x - 0.3, 0.2, 0.9), food, 0.03)
    lathe("mug", [(0, 0), (0.62, 0), (0.66, 0.06), (0.66, 1.5), (0.6, 1.5), (0.58, 0.12), (0, 0.12)], glass).location = (x - 0.55, 0, 1.1)
    torus("ear", 0.36, 0.09, (x + 0.22, 0, 1.85), glass, (math.pi / 2, 0, 0), 60, 16)
    lathe("spoonb", [(0, -0.12), (0.2, -0.08), (0.24, 0.0), (0, 0.05)], steel).location = (x + 1.45, 0, 1.35)
    cyl("spoon", 0.045, 1.5, (x + 1.45, 0, 2.1), steel)

# ---- 4. the attack: an envelope with a fish hook
x = 7.0
turned(x, -12, lambda: (shell((5.4, 0.5, 3.4), (x, 0, 1.72), kraft, 0.0, 0.2), label(x - 0.4, -0.25, 1.6, ["Hari Menon", "Meeting time"])))
if IS_RAY:
    box("letter", (4.0, 0.02, 2.5), (x, 0, 1.7), white, 0)
    for i in range(5):
        box("line", (3.0 - (i % 3) * 0.6, 0.02, 0.05), (x - 0.3 - (i % 3) * 0.2, 0, 2.65 - i * 0.25), ink, 0)
    # hook
    pts = []
    for i in range(60):
        t = i / 59
        if t < 0.45:
            pts.append((0.0, 1.35 - t / 0.45 * 1.35))
        else:
            a = math.pi + (t - 0.45) / 0.55 * math.pi * 1.12
            pts.append((0.62 + 0.62 * math.cos(a), 0.0 + 0.62 * math.sin(a)))
    a = 14
    vs, fs = [], []
    for i, (px, pz) in enumerate(pts):
        q0, q1 = pts[max(0, i - 1)], pts[min(59, i + 1)]
        d = Vector((q1[0] - q0[0], 0, q1[1] - q0[1])).normalized()
        nn = Vector((d.z, 0, -d.x))
        r = 0.085 * (1 if i < 50 else max(0.05, (59 - i) / 9))
        for j in range(a):
            b = j / a * TAU
            o = nn * math.cos(b) * r + Vector((0, 1, 0)) * math.sin(b) * r
            vs.append((x + 0.7 + px + o.x, -0.05 + o.y, 1.35 + pz + o.z))
    for i in range(59):
        for j in range(a):
            fs.append((i * a + j, i * a + (j + 1) % a, (i + 1) * a + (j + 1) % a, (i + 1) * a + j))
    mesh("hook", vs, fs, iron)
    torus("eyelet", 0.13, 0.05, (x + 0.7, -0.05, 2.82), iron, (math.pi / 2, 0, 0), 40, 12)
    barb = [(1.27, 0.30), (0.86, 0.10), (1.10, -0.06)]
    n = 3
    mesh("barb", [(x + 0.7 + p[0], -0.1, 1.35 + p[1]) for p in barb] + [(x + 0.7 + p[0], 0.0, 1.35 + p[1]) for p in barb], [(0, 1, 2), (5, 4, 3)] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], iron, smooth=False)

# ---- 5. a normal job: headphones
x = 15.4
turned(x, -26, lambda: parcel(x, 5.0, 3.0, 4.4, ["Dev Patel", "Stock update"]))
if IS_RAY:
    n = 50
    vs, fs = [], []
    for i in range(n + 1):
        t = math.pi * i / n
        for (dr, dy) in ((0, -0.18), (0.12, -0.18), (0.12, 0.18), (0, 0.18)):
            vs.append((x + (1.35 + dr) * math.cos(t), dy, 2.0 + (1.5 + dr) * math.sin(t)))
    for i in range(n):
        for j in range(4):
            fs.append((i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j))
    mesh("band", vs, fs, plastic, smooth=False)
    for sx in (-1, 1):
        cyl("cup", 0.72, 0.5, (x + sx * 1.35, 0, 1.6), plastic, (0, math.pi / 2, 0), 0.1)
        cyl("pad", 0.68, 0.3, (x + sx * 1.02, 0, 1.6), food, (0, math.pi / 2, 0), 0.1)
        cyl("magnet", 0.32, 0.22, (x + sx * 1.35, 0, 1.6), iron, (0, math.pi / 2, 0), 0.03)
        torus("coil", 0.42, 0.05, (x + sx * 1.2, 0, 1.6), steel, (0, math.pi / 2, 0), 60, 12)

camera((0, -60, 3.7 + 60 * math.tan(math.radians(9))), (0, 0, 3.7), ortho=LONG)
if IS_RAY:
    world("#ffffff", 1.0)
    s.render.film_transparent = False
else:
    world("#dfe6ee", 0.55)
    area((-16, -14, 15), (-10, 0, 2), 10, 6500, "#ffffff", 8)
    area((8, -16, 14), (8, 0, 2), 14, 6500, "#fff3e2", 8)
    area((22, 6, 9), (12, 0, 2), 8, 2600, "#cfe0ff")
    area((-24, 6, 9), (-14, 0, 2), 8, 2600, "#cfe0ff")
render(f"belt-{view}.png")
