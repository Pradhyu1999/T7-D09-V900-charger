"""Parse the PCAN-View happy-flow trace (pdftotext output) into (t_ms, id, data) records."""
import re, sys, json
pat = re.compile(r"^\s*(\d+)\)\s+([\d.]+)\s+(Rx|Tx)\s+([0-9A-Fa-f]{3,8})\s+(\d)\s+((?:[0-9A-Fa-f]{1,2}\s*){0,8})\s*$")
recs, bad = [], 0
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = pat.match(line)
    if not m:
        if re.match(r"^\s*\d+\)", line): bad += 1
        continue
    dlc = int(m.group(5)); data = [int(x, 16) for x in m.group(6).split()]
    if len(data) != dlc: bad += 1; continue
    recs.append((int(m.group(1)), float(m.group(2)), m.group(3), int(m.group(4), 16), data))
json.dump(recs, open(sys.argv[2], "w"))
print("records", len(recs), "unparsed", bad)
