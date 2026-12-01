"""Bộ dựng schematic KiCad 10 tối giản cho Booth-Core-S3.

- Đọc symbol từ thư viện gốc của KiCad (làm phẳng `extends`) và nhúng vào lib_symbols.
- Đặt linh kiện; mỗi chân có net được nối bằng một đoạn dây ngắn tới nhãn net
  (hoặc symbol nguồn với các rail +12V/+5V/+3V3/GND).
- Ghi lại bảng chân→net mong muốn để đối chiếu với netlist do kicad-cli xuất ra.
"""
import math
import os
import re
import uuid as _uuid

KICAD = r"C:\Program Files\KiCad\10.0"
SYM_DIR = os.path.join(KICAD, "share", "kicad", "symbols")
FP_DIR = os.path.join(KICAD, "share", "kicad", "footprints")
GRID = 1.27
STUB = 2.54

POWER_NETS = {"+12V": "power:+12V", "+5V": "power:+5V", "+3V3": "power:+3V3", "GND": "power:GND"}
DOWN_POWER = {"GND"}  # symbol vẽ hướng xuống


# ---------------------------------------------------------------- s-expression
class Q(str):
    """Chuỗi cần đặt trong dấu nháy."""


def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
    stack, cur = [], []
    for m in tok.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif t[0] == '"':
            cur.append(Q(bytes(t[1:-1], "utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")))
        else:
            cur.append(t)
    return cur[0]


def _esc(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def dump(node, ind=0):
    if isinstance(node, Q):
        return _esc(node)
    if not isinstance(node, list):
        return str(node)
    simple = all(not isinstance(x, list) for x in node)
    if simple:
        return "(" + " ".join(dump(x) for x in node) + ")"
    pad = "\t" * (ind + 1)
    parts = [dump(node[0])]
    out = "(" + parts[0]
    for x in node[1:]:
        if isinstance(x, list):
            out += "\n" + pad + dump(x, ind + 1)
        else:
            out += " " + dump(x)
    return out + "\n" + "\t" * ind + ")"


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def first(node, key):
    r = find(node, key)
    return r[0] if r else None


def num(v):
    v = round(v, 4)
    return str(int(v)) if v == int(v) else f"{v:g}"


def snap(v):
    return round(round(v / GRID) * GRID, 4)


def uid():
    return Q(str(_uuid.uuid4()))


# ---------------------------------------------------------------- thư viện symbol
_libs = {}


def _load_lib(lib):
    if lib not in _libs:
        path = os.path.join(SYM_DIR, lib + ".kicad_sym")
        local = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), lib + ".kicad_sym")
        if os.path.exists(local):
            path = local
        with open(path, encoding="utf-8") as f:
            tree = parse(f.read())
        _libs[lib] = {s[1]: s for s in find(tree, "symbol")}
    return _libs[lib]


def _flatten(lib, name):
    syms = _load_lib(lib)
    s = syms[name]
    ext = first(s, "extends")
    if not ext:
        return [x for x in s]
    parent = _flatten(lib, ext[1])
    child_props = {p[1]: p for p in find(s, "property")}
    out = [parent[0], Q(name)]
    for x in parent[2:]:
        if isinstance(x, list) and x[0] == "property":
            out.append(child_props.pop(x[1], x))
        elif isinstance(x, list) and x[0] == "symbol":
            sub = list(x)
            sub[1] = Q(re.sub("^" + re.escape(ext[1]) + "_", name + "_", x[1]))
            out.append(sub)
        else:
            out.append(x)
    # thuộc tính chỉ có ở child (vd. ki_fp_filters)
    idx = max(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "property")
    for p in child_props.values():
        idx += 1
        out.insert(idx, p)
    return out


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    s = _flatten(lib, name)
    s = list(s)
    s[1] = Q(lib_id)
    return s


def symbol_pins(sym, unit=1):
    pins = {}
    name = sym[1].split(":")[-1]
    for sub in find(sym, "symbol"):
        m = re.match(re.escape(name) + r"_(\d+)_(\d+)$", sub[1])
        if not m:
            continue
        u, b = int(m.group(1)), int(m.group(2))
        if u not in (0, unit) or b not in (0, 1):
            continue
        for p in find(sub, "pin"):
            at = first(p, "at")
            number = first(p, "number")[1]
            pname = first(p, "name")[1]
            pins[number] = dict(x=float(at[1]), y=float(at[2]), a=float(at[3]) if len(at) > 3 else 0.0,
                                type=p[1], name=pname)
    return pins


def footprint_exists(fp):
    if not fp:
        return True
    lib, name = fp.split(":")
    return os.path.exists(os.path.join(FP_DIR, lib + ".pretty", name + ".kicad_mod"))


# ---------------------------------------------------------------- schematic
def _prop(name, value, x, y, hide=False, ang=0, size=1.27, justify=None):
    eff = ["effects", ["font", ["size", num(size), num(size)]]]
    if justify:
        eff.append(["justify"] + justify.split())
    if hide:
        eff.append(["hide", "yes"])
    return ["property", Q(name), Q(value), ["at", num(x), num(y), num(ang)], eff]


class Schematic:
    def __init__(self, project, root_uuid, paper="A3"):
        self.project = project
        self.root = root_uuid
        self.paper = paper
        self.lib = {}
        self.items = []
        self.expected = {}  # (ref, pin) -> net
        self.refs = set()
        self.pwr_n = 0
        self.missing_fp = []

    # -- tiện ích
    def _lib(self, lib_id):
        if lib_id not in self.lib:
            self.lib[lib_id] = lib_symbol(lib_id)
        return self.lib[lib_id]

    @staticmethod
    def _xf(X, Y, rot, mirror, px, py):
        if mirror == "y":
            px = -px
        r = math.radians(rot)
        rx = px * math.cos(r) - py * math.sin(r)
        ry = px * math.sin(r) + py * math.cos(r)
        return X + rx, Y - ry

    def _place_raw(self, lib_id, ref, value, x, y, rot=0, fields=None, hide_ref=False, hide_val=False,
                   unit=1, mirror=None, in_bom=True, tpos=None, on_board=None):
        sym = self._lib(lib_id)
        props = {p[1]: p for p in find(sym, "property")}
        node = ["symbol", ["lib_id", Q(lib_id)], ["at", num(x), num(y), num(rot)]]
        if mirror:
            node.append(["mirror", mirror])
        node += [["unit", str(unit)], ["exclude_from_sim", "no"], ["in_bom", "yes" if in_bom else "no"],
                 ["on_board", "yes" if (in_bom if on_board is None else on_board) else "no"], ["dnp", "no"],
                 ["uuid", uid()]]
        fields = dict(fields or {})
        fp = fields.pop("Footprint", None)
        if fp is None:
            fp = props["Footprint"][2] if "Footprint" in props else ""
        if not footprint_exists(fp):
            self.missing_fp.append((ref, fp))
        # vị trí chữ: đặt cạnh thân symbol, tránh dây
        pins = symbol_pins(sym, unit)
        pts = [self._xf(x, y, rot, mirror, p["x"], p["y"]) for p in pins.values()]
        rj = vj = "left"
        if ref.startswith("#PWR"):
            up = (lib_id != "power:GND") == (rot == 0)
            rp, vp, vj = (x, y), (x, y - 3.3 if up else y + 4.6), None
        elif ref.startswith("#FLG"):
            rp, vp, vj = (x, y), (x, y - 3.3), None
        elif tpos is not None:
            rp, vp = (x + tpos[0], y + tpos[1]), (x + tpos[0], y + tpos[1] + 2.54)
        elif len(pts) <= 2 and len({round(p[0], 2) for p in pts}) == 1:  # dọc
            rp, vp = (x + 2.54, y - 1.27), (x + 2.54, y + 1.27)
        elif len(pts) <= 2:  # ngang
            rp, vp, rj, vj = (x, y - 3.3), (x, y + 4.4), None, None
        else:  # IC / transistor / connector: dùng vị trí trong thư viện
            rp = self._xf(x, y, rot, mirror, float(first(props["Reference"], "at")[1]),
                          float(first(props["Reference"], "at")[2]))
            vp = self._xf(x, y, rot, mirror, float(first(props["Value"], "at")[1]),
                          float(first(props["Value"], "at")[2]))
            j = first(first(props["Reference"], "effects"), "justify")
            rj = vj = (" ".join(j[1:]) if j else None) if rot == 0 else "left"
        ta = (-rot) % 360 if rot in (90, 270) else 0  # bù góc xoay để chữ luôn nằm ngang, không lộn ngược
        node.append(_prop("Reference", ref, *rp, hide=hide_ref, justify=rj, ang=ta))
        node.append(_prop("Value", value, *vp, hide=hide_val, justify=vj, ang=ta))
        node.append(_prop("Footprint", fp, x, y, hide=True))
        node.append(_prop("Datasheet", props["Datasheet"][2] if "Datasheet" in props else "~", x, y, hide=True))
        node.append(_prop("Description", props["Description"][2] if "Description" in props else "", x, y, hide=True))
        for k, v in fields.items():
            node.append(_prop(k, v, x, y, hide=True))
        for pn in sorted(symbol_pins(sym, unit)):
            node.append(["pin", Q(pn), ["uuid", uid()]])
        node.append(["instances", ["project", Q(self.project),
                                   ["path", Q("/" + self.root), ["reference", Q(ref)], ["unit", str(unit)]]]])
        self.items.append(node)
        return sym

    def wire(self, x1, y1, x2, y2):
        self.items.append(["wire", ["pts", ["xy", num(x1), num(y1)], ["xy", num(x2), num(y2)]],
                           ["stroke", ["width", "0"], ["type", "default"]], ["uuid", uid()]])

    def label(self, net, x, y, ang):
        ang = 180 if ang == 180 else 0  # nhãn luôn nằm ngang cho dễ đọc
        just = "right bottom" if ang == 180 else "left bottom"
        self.items.append(["label", Q(net), ["at", num(x), num(y), num(ang)],
                           ["effects", ["font", ["size", "1.27", "1.27"]], ["justify"] + just.split()],
                           ["uuid", uid()]])

    def power(self, net, x, y, ang=90):
        """ang: hướng dây đi ra tới điểm này; symbol được xoay để không đè lên dây."""
        self.pwr_n += 1
        lib_id = POWER_NETS[net]
        if net in DOWN_POWER:
            rot = 180 if ang == 90 else 0
        else:
            rot = 180 if ang == 270 else 0
        return self._place_raw(lib_id, f"#PWR{self.pwr_n:03d}", net, x, y, rot, hide_ref=True, in_bom=False)

    def pwr_flag(self, net, x, y):
        """PWR_FLAG nối vào net bằng nhãn/power symbol tại cùng điểm."""
        self.pwr_n += 1
        x, y = snap(x), snap(y)
        self._place_raw("power:PWR_FLAG", f"#FLG{self.pwr_n:03d}", "PWR_FLAG", x, y, 0, hide_ref=True,
                        in_bom=False)
        # chân PWR_FLAG ở (0,0) hướng xuống: nối bằng dây xuống 2.54 rồi gắn net
        self.wire(x, y, x, y + STUB)
        self._terminate(net, x, y + STUB, 270)

    def _terminate(self, net, x, y, ang):
        """Đặt nhãn hoặc symbol nguồn tại đầu dây; ang = hướng đi ra (độ, toạ độ màn hình: 0 phải, 90 lên)."""
        if net in POWER_NETS:
            self.power(net, x, y, ang)
        else:
            self.label(net, x, y, ang)

    def text(self, s, x, y, size=1.27, bold=False):
        font = ["font", ["size", num(size), num(size)]]
        if bold:
            font.append(["bold", "yes"])
        self.items.append(["text", Q(s), ["at", num(x), num(y), "0"],
                           ["effects", font, ["justify", "left", "bottom"]], ["uuid", uid()]])

    def box(self, x1, y1, x2, y2, title=None):
        self.items.append(["rectangle", ["start", num(x1), num(y1)], ["end", num(x2), num(y2)],
                           ["stroke", ["width", "0.254"], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", uid()]])
        if title:
            self.text(title, x1 + 1.27, y1 + 3.81, size=2.0, bold=True)

    def no_connect(self, x, y):
        self.items.append(["no_connect", ["at", num(x), num(y)], ["uuid", uid()]])

    # -- API chính
    def part(self, lib_id, ref, value, x, y, rot=0, nets=None, fields=None, stub=STUB, mirror=None, unit=1,
             hide_val=False, tpos=None, in_bom=True):
        """nets: {số chân: tên net | 'NC'}. Chân không liệt kê -> báo lỗi để không bỏ sót."""
        assert ref not in self.refs, ref
        self.refs.add(ref)
        x, y = snap(x), snap(y)
        sym = self._place_raw(lib_id, ref, value, x, y, rot, fields, mirror=mirror, unit=unit, hide_val=hide_val,
                              tpos=tpos, in_bom=in_bom, on_board=True)
        pins = symbol_pins(sym, unit)
        nets = dict(nets or {})
        missing = set(pins) - set(nets)
        extra = set(nets) - set(pins)
        if missing or extra:
            raise ValueError(f"{ref} ({lib_id}): thiếu chân {sorted(missing)}, thừa {sorted(extra)}; "
                             f"chân có: {[(k, v['name']) for k, v in sorted(pins.items())]}")
        for pn, p in pins.items():
            net = nets[pn]
            cx, cy = self._xf(x, y, rot, mirror, p["x"], p["y"])
            if net == "NC":
                self.no_connect(cx, cy)
                continue
            out = (p["a"] + 180 + rot) % 360 if mirror != "y" else (180 - p["a"] + 180 + rot) % 360
            out = int(round(out)) % 360
            dx, dy = round(math.cos(math.radians(out))), -round(math.sin(math.radians(out)))
            ex, ey = cx + dx * stub, cy + dy * stub
            self.wire(cx, cy, ex, ey)
            self._terminate(net, ex, ey, out)
            self.expected[(ref, pn)] = net
        return pins

    # -- xuất file
    def save(self, path):
        root = ["kicad_sch", ["version", "20260306"], ["generator", Q("eeschema")],
                ["generator_version", Q("10.0")], ["uuid", Q(self.root)], ["paper", Q(self.paper)],
                ["title_block", ["title", Q("Booth-Core-S3")], ["rev", Q("v1")],
                 ["company", Q("Paradise.booth")]],
                ["lib_symbols"] + list(self.lib.values())]
        root += self.items
        root.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        root.append(["embedded_fonts", "no"])
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(root) + "\n")
