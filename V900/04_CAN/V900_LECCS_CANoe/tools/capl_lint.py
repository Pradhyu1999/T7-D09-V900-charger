"""Static checks for the CAPL files: names against the DBCs, declarations, braces, declaration placement."""
import re, sys, cantools
db = cantools.database.load_file(sys.argv[1])
envs = set(re.findall(r"^EV_ (\w+):", open(sys.argv[2]).read(), re.M))
sigs = {m.name: {s.name for s in m.signals} for m in db.messages}
allsig = {s for v in sigs.values() for s in v}
KW = set("""if else for while return void int long float double byte word dword char const message msTimer timer on start key
envVar this output write setTimer putValue getValue timeNow strncpy strncmp snprintf elcount includes variables testcase
testStepPass testStepFail testWaitForTimeout testCaseTitle testCaseDescription testModuleTitle testModuleDescription MainTest phys raw
time byte""".split())
bad = 0
for f in sys.argv[3:]:
    src = open(f, encoding="cp1252").read()
    code = re.sub(r"/\*.*?\*/", "", src, flags=re.S); code = re.sub(r"//[^\n]*", "", code)
    code_ns = re.sub(r'"(\\.|[^"\\])*"', '""', code); code_ns = re.sub(r"'.'", "0", code_ns)
    def err(m):
        global bad; bad += 1; print(f"  {f.split('/')[-1]}: {m}")
    print(f)
    if code_ns.count("{") != code_ns.count("}"): err(f"brace mismatch {code_ns.count('{')} vs {code_ns.count('}')}")
    if code_ns.count("(") != code_ns.count(")"): err("paren mismatch")
    msgvars = dict((v, t) for t, v in re.findall(r"\bmessage\s+(\w+)\s+(\w+)\s*;", code_ns))
    for v, t in msgvars.items():
        if t not in sigs: err(f"message type {t} not in DBC")
    for v, s in re.findall(r"\b(m[0-9A-F]{3})\.(\w+)", code_ns):
        if s in ("byte",): continue
        if s not in sigs.get(msgvars.get(v, ""), set()): err(f"{v}.{s} not a signal of {msgvars.get(v)}")
    def blocks(pattern):
        out = []
        for m in re.finditer(pattern, code_ns, flags=re.M):
            i = code_ns.index("{", m.end() - 1); depth = 0
            for j in range(i, len(code_ns)):
                if code_ns[j] == "{": depth += 1
                elif code_ns[j] == "}":
                    depth -= 1
                    if depth == 0: out.append((m.group(1), code_ns[i + 1:j])); break
        return out
    for h, body in blocks(r"on message (\w+)\s*\{"):
        if h not in sigs: err(f"on message {h} not in DBC"); continue
        for s in re.findall(r"this\.(\w+)", body):
            if s not in ("time", "byte") and s not in sigs[h]: err(f"this.{s} not in {h}")
    dup = {s for s in allsig if sum(s in v for v in sigs.values()) > 1}
    for s in re.findall(r"\$(\w+)", code_ns):
        if s not in allsig: err(f"${s} not a signal")
        elif s in dup: err(f"${s} is in more than one message: qualify it with the message")
    for e in re.findall(r"(?:getValue|putValue)\((\w+)", code_ns):
        if e not in envs: err(f"env var {e} not in control DBC")
    # declared identifiers: globals + function params + locals
    decl = set(re.findall(r"\b(?:int|long|float|double|byte|word|dword|char)\s+(\w+)", code_ns))
    for grp in re.findall(r"\b(?:int|long|float|double|byte|word|dword|char)\s+((?:\w+(?:\[\d*\])?\s*(?:=\s*[^,;]+)?\s*,\s*)+\w+)", code_ns):
        decl |= set(re.findall(r"(?:^|,)\s*(\w+)", grp))
    decl |= set(msgvars) | set(re.findall(r"msTimer\s+(\w+)", code_ns))
    funcs = set(re.findall(r"^\s*(?:void|int|long|float|double|dword|testcase)\s+(\w+)\s*\(", code_ns, flags=re.M))
    decl |= funcs
    # CAPL reserved words and selectors cannot be used as names (e.g. 'raw' -> parse error in CANoe)
    RESERVED = set("""raw raw64 phys this message msTimer timer byte word dword qword int64 char int long float double struct enum
    signal sysvar envvar testcase testfunction variables includes on case switch break continue default do const export
    key start preStart stopMeasurement errorFrame busOff time dlc rtr linFrame diagRequest diagResponse
    pg frFrame ethernetPacket""".split())
    TYPES = {"byte", "word", "dword", "qword", "int64", "char", "int", "long", "float", "double"}   # parser artefacts of parameter lists
    # '.raw' on signals is rejected by some CANoe versions ("Invalid expression"); plain access is already the raw value
    for s in re.findall(r"\.(\w+)\.raw\b", code_ns):
        err(f"'.{s}.raw' selector not portable: write the signal without '.raw'")
    for v in sorted((decl - TYPES) & RESERVED):
        err(f"'{v}' is a CAPL reserved word or selector and cannot be used as a name")
    for tok in set(re.findall(r"\b([A-Za-z_]\w*)\b", code_ns)):
        if tok in KW or tok in decl or tok in allsig or tok in envs or tok in sigs: continue
        if tok in ("EnvEV", "EnvEVSE") or tok[0].isupper() and tok in ("ST_A",): continue
        err(f"identifier '{tok}' not declared")
    # C89 rule: declarations before statements in each function body
    for fname, body in blocks(r"^\s*(?:void|int|long|float|double|dword|testcase)\s+(\w+)\s*\([^)]*\)\s*\{") + blocks(r"^on (?:key '.'|start|timer \w+|message \w+)()\s*\{"):
        lines = [l.strip() for x in body.split("\n") for l in x.split(";") if l.strip()]
        seen_stmt = False
        for l in lines:
            isdecl = re.match(r"^(int|long|float|double|byte|word|dword|char)\s+\w+", l)
            if isdecl and seen_stmt: err(f"{fname}: declaration after statement: {l[:60]}")
            if not isdecl: seen_stmt = True
print("ISSUES:", bad)
