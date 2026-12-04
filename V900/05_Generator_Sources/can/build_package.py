# -*- coding: utf-8 -*-
"""Build, check and zip the V900 CANoe package (sources from make_v900_can.py + the V900-only extras)."""
import os, sys, json, shutil, subprocess, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_v900_can

PY = sys.executable
def sh(*a, cwd=HERE):
    p = subprocess.run([PY, *a], cwd=cwd, capture_output=True, text=True)
    if p.returncode: print(p.stdout[-2000:], p.stderr[-3000:]); raise SystemExit("FAILED " + " ".join(a))
    return p.stdout

make_v900_can.build()
shutil.copy(f"{HERE}/extra/plot_v900.py", f"{HERE}/tools/plot_v900.py")
shutil.copy(f"{HERE}/make_v900_can.py", f"{HERE}/tools/make_v900_can.py")
for _f in ("leccs_names.py", "leccs_step.py"): shutil.copy(f"{HERE}/{_f}", f"{HERE}/tools/{_f}")
print(sh("tools/gen_dbc.py", "pkg/dbc").strip())
if os.path.exists(f"{HERE}/work/traces"): shutil.rmtree(f"{HERE}/work/traces")
out = sh("tools/scenarios.py", "work/traces")
print(out.strip().splitlines()[-1])
S = json.load(open(f"{HERE}/work/traces/_summary.json"))
n_chk = sum(len(s["results"]) for s in S.values()); n_fail = sum(1 for s in S.values() for r in s["results"] if r[0] == "FAIL")
assert n_fail == 0
lint = sh("tools/capl_lint.py", "pkg/dbc/LECCS_IS17017-31_V2_V900.dbc", "pkg/dbc/V900_SimControl.dbc",
          "pkg/capl/EVSE_V900.can", "pkg/capl/EV_Scooter_V900.can", "pkg/capl/V900_TestModule.can")
print(lint.strip().splitlines()[-1]); assert "ISSUES: 0" in lint
os.makedirs(f"{HERE}/pkg/docs", exist_ok=True)
print(sh("tools/build_kmatrix.py", "pkg/docs/V900_LECCS_V2_CAN_Matrix_SE-CAN-V900-001_RevA.xlsx").strip())
print(sh("tools/plot_v900.py", "pkg/docs").strip())
import glob as _g
_rc = _g.glob("/root/.claude/skills/synced/*/xlsx/scripts/recalc.py")[0]
_r = subprocess.run([PY, _rc, f"{HERE}/pkg/docs/V900_LECCS_V2_CAN_Matrix_SE-CAN-V900-001_RevA.xlsx", "60"], capture_output=True, text=True).stdout
assert '"total_errors": 0' in _r, _r
print("matrix recalculated, 0 errors")
import leccs_names
readme = leccs_names.apply(open(f"{HERE}/extra/README_template.md", encoding="utf-8").read())
readme = readme.replace("{N_SCEN}", str(len(S))).replace("{N_CHECKS}", str(n_chk)).replace("{N_FAIL}", str(n_fail))
open(f"{HERE}/pkg/README.md", "w", encoding="utf-8").write(readme)

# ---- dist
D = f"{HERE}/dist/V900_LECCS_CANoe"
if os.path.exists(f"{HERE}/dist"): shutil.rmtree(f"{HERE}/dist")
for sub in ("capl", "dbc", "docs"):
    shutil.copytree(f"{HERE}/pkg/{sub}", f"{D}/{sub}")
shutil.copy(f"{HERE}/pkg/README.md", D)
os.makedirs(f"{D}/traces"); os.makedirs(f"{D}/tools")
for f in sorted(os.listdir(f"{HERE}/work/traces")):
    if f.endswith(".asc"): shutil.copy(f"{HERE}/work/traces/{f}", f"{D}/traces/{f}")
shutil.copy("/home/claude/t7d/can/work/traces/LECCS_V2_HappyFlow_Reference_PCAN.asc", f"{D}/traces/")
for f in ("spec.py", "gen_dbc.py", "refmodel.py", "scenarios.py", "capl_lint.py", "parse_trc.py", "plot_v900.py", "make_v900_can.py", "leccs_names.py", "leccs_step.py"):
    shutil.copy(f"{HERE}/tools/{f}", f"{D}/tools/{f}")
Z = f"{HERE}/dist/V900_LECCS_CANoe.zip"
with zipfile.ZipFile(Z, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(D):
        for f in sorted(files):
            z.write(os.path.join(root, f), os.path.relpath(os.path.join(root, f), f"{HERE}/dist"))
print("zip", Z, os.path.getsize(Z) // 1024, "kB;", len(S), "scenarios,", n_chk, "checks, 0 FAIL")
