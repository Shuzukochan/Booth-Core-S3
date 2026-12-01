"""Chạy ERC + xuất netlist bằng kicad-cli, đối chiếu chân→net với expected_nets.json."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sch_lib import parse, find, first  # noqa: E402

CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH = os.path.join(PROJ, "Booth-Core-S3.kicad_sch")
OUT = os.path.join(PROJ, "output")
os.makedirs(OUT, exist_ok=True)


def run(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def main():
    # ---- netlist
    net_path = os.path.join(OUT, "Booth-Core-S3.net")
    rc, log = run("sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_path, SCH)
    if rc:
        print(log)
        sys.exit("Xuất netlist lỗi")
    tree = parse(open(net_path, encoding="utf-8").read())
    actual = {}
    for net in find(first(tree, "nets"), "net"):
        name = first(net, "name")[1].lstrip("/")
        for node in find(net, "node"):
            actual[f"{first(node, 'ref')[1]}.{first(node, 'pin')[1]}"] = name
    exp = json.load(open(os.path.join(PROJ, "tools", "expected_nets.json"), encoding="utf-8"))
    bad = [(k, v, actual.get(k)) for k, v in exp.items() if actual.get(k) != v]
    # chân nằm chung net nhưng không mong muốn (chập do dây/nhãn đè nhau)
    print(f"Netlist: {len(exp)} chân kiểm tra, {len(bad)} sai")
    for k, v, a in bad[:40]:
        print(f"  SAI {k}: muốn {v}, thực tế {a}")
    unconnected_nets = {}
    for k, v in actual.items():
        unconnected_nets.setdefault(v, []).append(k)
    singles = sorted(n for n, pins in unconnected_nets.items() if len(pins) == 1 and not n.startswith("unconnected"))
    if singles:
        print("  Net chỉ có 1 chân (chờ khối sau):", ", ".join(singles))

    # ---- ERC
    erc_path = os.path.join(OUT, "erc.json")
    rc, log = run("sch", "erc", "--format", "json", "--severity-all", "-o", erc_path, SCH)
    data = json.load(open(erc_path, encoding="utf-8"))
    cnt = {"error": 0, "warning": 0}
    by_type = {}
    for sheet in data.get("sheets", []):
        for v in sheet.get("violations", []):
            sev = v.get("severity", "?")
            cnt[sev] = cnt.get(sev, 0) + 1
            items = "; ".join(i.get("description", "") for i in v.get("items", []))
            by_type.setdefault((sev, v.get("type"), v.get("description")), []).append(items)
    for (sev, typ, desc), lst in sorted(by_type.items()):
        print(f"  ERC {sev} ×{len(lst)} [{typ}] {desc}")
        for it in lst[:6]:
            print(f"      → {it}")
    print(f"ERC: {cnt.get('error', 0)} lỗi, {cnt.get('warning', 0)} cảnh báo")
    sys.exit(1 if bad or cnt.get("error") else 0)


if __name__ == "__main__":
    main()
