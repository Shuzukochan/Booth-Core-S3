"""Nới rộng track của các net dòng lớn tại chỗ (không đi dây lại), hạ dần ở đoạn nào vướng khe hở.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/widen_tracks.py set IN.kicad_pcb OUT.kicad_pcb
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/widen_tracks.py step IN.kicad_pcb OUT.kicad_pcb drc.json
'set'  : đặt bề rộng mục tiêu cho các net trong TARGET.
'step' : đoạn track bị DRC báo (clearance/shorting) -> hạ xuống nấc kế tiếp trong STEPS (không thấp hơn bề rộng cũ).
"""
import json
import sys

import pcbnew

TARGET = {  # net: bề rộng mục tiêu (mm)
    "+12V": 1.0, "/12V_IN": 1.0, "/12V_FUSED": 1.0,
    "/LAMP_COLOR_N": 0.8, "/LAMP_BW_N": 0.8, "/SLOT_LED_N": 0.8, "/COUNTDOWN_LAMP_N": 0.8,
}
STEPS = [1.0, 0.8, 0.6, 0.5, 0.4, 0.25]
MIN_OF = {"+12V": 0.8, "/12V_IN": 0.8, "/12V_FUSED": 0.8}   # không hạ thấp hơn bề rộng gốc

mode, src, dst = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
MM = pcbnew.FromMM
if mode == "set":
    n = 0
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() in TARGET:
            t.SetWidth(MM(TARGET[t.GetNetname()]))
            n += 1
    print(f"Đặt bề rộng mục tiêu cho {n} đoạn")
else:
    d = json.load(open(sys.argv[4], encoding="utf-8"))
    bad = set()
    for v in d["violations"]:
        if v["type"] in ("clearance", "shorting_items", "tracks_crossing", "copper_edge_clearance",
                         "hole_clearance", "solder_mask_bridge"):
            for it in v["items"]:
                bad.add(it["uuid"])
    n = 0
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.m_Uuid.AsString() not in bad:
            continue
        nm = t.GetNetname()
        if nm not in TARGET:
            continue
        w = round(pcbnew.ToMM(t.GetWidth()), 2)
        lo = MIN_OF.get(nm, 0.25)
        nxt = next((s for s in STEPS if s < w - 1e-6), lo)
        nxt = max(nxt, lo)
        if nxt < w - 1e-6:
            t.SetWidth(MM(nxt))
            n += 1
    print(f"Hạ bề rộng {n} đoạn vướng")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(dst)
