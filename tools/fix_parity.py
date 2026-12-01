"""Đồng bộ PCB với schematic (theo netlist) mà KHÔNG đụng tới dây đồng: tên net, mã footprint (kèm thư viện),
trường LCSC/Description và thuộc tính loại khỏi BOM. Chạy sau khi đi dây xong, trước khi xuất Gerber.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/fix_parity.py output/Booth-Core-S3.net IN.kicad_pcb OUT.kicad_pcb
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import pcbnew  # noqa: E402
from sch_lib import find, first, parse  # noqa: E402

net_path, src, dst = sys.argv[1:4]
tree = parse(open(net_path, encoding="utf-8").read())
b = pcbnew.LoadBoard(src)

# ---- tên net: PCB đang dùng tên bỏ dấu "/" -> đổi về đúng tên trong schematic
rename = {}
for n in find(first(tree, "nets"), "net"):
    name = first(n, "name")[1]
    if name.startswith("/") and len(name) > 1:
        rename[name[1:]] = name
nr = 0
for old, new in rename.items():
    ni = b.FindNet(old)
    if ni is not None and ni.GetNetCode() > 0:
        ni.SetNetname(new)
        nr += 1

# ---- footprint id, trường, thuộc tính BOM
comps = {}
for c in find(first(tree, "components"), "comp"):
    ref = first(c, "ref")[1]
    fpid = first(c, "footprint")
    fields = {}
    fl = first(c, "fields")
    if fl:
        for f in find(fl, "field"):
            nm = first(f, "name")[1]
            fields[nm] = f[2] if len(f) > 2 and isinstance(f[2], str) else ""
    desc = first(c, "description")
    excl = any(first(p, "name") and first(p, "name")[1] == "exclude_from_bom" for p in find(c, "property"))
    ts = first(c, "tstamps")
    val = first(c, "value")
    comps[ref] = {"uuid": ts[1] if ts else "", "value": val[1] if val else "", "fp": fpid[1] if fpid else "", "fields": fields, "desc": desc[1] if desc else "", "excl": excl}

nf = nfield = 0
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref not in comps:
        continue
    info = comps[ref]
    if info["uuid"]:                         # ghép footprint với symbol theo UUID (Update PCB from Schematic)
        fp.SetPath(pcbnew.KIID_PATH("/" + info["uuid"]))
    if ":" in info["fp"]:
        lib, name = info["fp"].split(":", 1)
        cur = fp.GetFPID()
        if cur.GetLibNickname() != lib or cur.GetLibItemName() != name:
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            nf += 1
    if info["value"] and fp.GetValue() != info["value"]:
        fp.SetValue(info["value"])
    ds = info["fields"].get("Datasheet", "")
    if fp.HasField("Datasheet"):
        fp.GetField("Datasheet").SetText(ds)
    for k, v in info["fields"].items():
        if k in ("Footprint", "Datasheet", "Description", "Reference", "Value"):
            continue
        fp.SetField(k, v)
        f = fp.GetField(k)
        if f is not None:
            f.SetVisible(False)
        nfield += 1
    if info["desc"]:
        fp.SetLibDescription(info["desc"])
        if fp.HasField("Description"):
            fp.GetField("Description").SetText(info["desc"])
    if info["excl"]:
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(dst)
print(f"Đổi tên {nr} net, sửa {nf} mã footprint, ghi {nfield} trường → {dst}")
