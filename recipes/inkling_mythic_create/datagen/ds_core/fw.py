"""Fork worker (runs under /tmp/dsv/venv python): preloads cadquery, trimesh, music21; reads one JSON job per stdin line, forks a child per job (alarm + rlimit), prints one JSON result line."""
import sys, os, json, signal, resource, tempfile, ast, traceback
import cadquery as cq, trimesh, music21
from music21 import converter, pitch, interval, chord, key, stream, note, meter
import math
def cad_job(j):
    code = j["code"]
    tree = ast.parse(code)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]
            if any(m.split(".")[0] not in ("cadquery", "math") for m in mods): return {"err": "import not allowed: " + ",".join(mods)}
        if isinstance(n, ast.Name) and n.id in ("open", "exec", "eval", "__import__", "compile", "input", "globals", "locals", "getattr", "setattr", "vars", "breakpoint"): return {"err": "name not allowed: " + n.id}
        if isinstance(n, ast.Attribute) and n.attr.startswith("__"): return {"err": "dunder attribute not allowed"}
    ns = {"__name__": "cad"}
    exec(compile(code, "<cad>", "exec"), ns)
    if "result" not in ns: return {"err": "no variable named result"}
    r = ns["result"]
    if isinstance(r, cq.Assembly): r = cq.Workplane().add(r.toCompound())
    if not isinstance(r, cq.Workplane): r = cq.Workplane().add(r)
    shp = r.val()
    bb = shp.BoundingBox(); out = {"bbox": [bb.xlen, bb.ylen, bb.zlen], "volume": shp.Volume(), "valid": bool(shp.isValid()), "solids": len(shp.Solids())}
    with tempfile.TemporaryDirectory(dir="/tmp/dsv") as d:
        p = d + "/o.stl"; cq.exporters.export(r, p)
        m = trimesh.load(p); out["watertight"] = bool(m.is_watertight); out["mesh_volume"] = float(m.volume) if m.is_watertight else 0.0
    return out
def parse_abc(abc):
    s = converter.parseData(abc, format="abc")
    parts = list(s.parts) if s.parts else [s]
    p0 = parts[0]
    ks = p0.recurse().getElementsByClass(key.KeySignature); k = None
    for x in p0.recurse().getElementsByClass(key.Key): k = x; break
    if k is None:
        for x in ks: k = x.asKey(); break
    ts = None
    for x in p0.recurse().getElementsByClass(meter.TimeSignature): ts = x.ratioString; break
    ms = list(p0.getElementsByClass(stream.Measure))
    notes = [n for n in p0.recurse().notes]
    midis = []; names = []
    for n in notes:
        if isinstance(n, note.Note): midis.append(n.pitch.midi); names.append(n.pitch.nameWithOctave)
        elif isinstance(n, chord.Chord): pass
    return {"key": (k.tonic.name, k.mode) if k else None, "key_sharps": k.sharps if k else None, "time": ts, "measures": len([m for m in ms if m.duration.quarterLength > 0]), "midis": midis, "names": names, "parts": len(parts), "last_pc": (notes[-1].pitch.pitchClass if notes and isinstance(notes[-1], note.Note) else None)}
def music_job(j):
    t = j["type"]
    if t == "parse": return parse_abc(j["abc"])
    if t == "transpose":
        s = converter.parseData(j["abc"], format="abc"); iv = interval.Interval(j["interval"]); t2 = s.transpose(iv)
        return {"midis": [n.pitch.midi for n in t2.recurse().notes if isinstance(n, note.Note)]}
    if t == "chord":
        c = chord.Chord(j["notes"]); return {"pcs": sorted({p.pitchClass for p in c.pitches}), "common": c.commonName, "names": [p.name for p in c.pitches]}
    if t == "interval":
        iv = interval.Interval(pitch.Pitch(j["a"]), pitch.Pitch(j["b"])); return {"name": iv.niceName, "directed": iv.directedName, "semitones": iv.semitones, "simple": iv.simpleName}
    if t == "scale":
        from music21 import scale
        sc = {"major": scale.MajorScale, "minor": scale.MinorScale, "dorian": scale.DorianScale, "mixolydian": scale.MixolydianScale, "lydian": scale.LydianScale, "phrygian": scale.PhrygianScale}[j["mode"]](j["tonic"])
        ps = [p.name for p in sc.getPitches(j["tonic"] + "4", j["tonic"] + "5")]
        return {"names": ps[:-1], "pcs": sorted({pitch.Pitch(n).pitchClass for n in ps})}
    if t == "chordq":
        q = {"major": ["M3", "P5"], "minor": ["m3", "P5"], "diminished": ["m3", "d5"], "augmented": ["M3", "A5"], "dominant7": ["M3", "P5", "m7"], "major7": ["M3", "P5", "M7"], "minor7": ["m3", "P5", "m7"], "half-diminished7": ["m3", "d5", "m7"], "diminished7": ["m3", "d5", "d7"]}[j["quality"]]
        r = pitch.Pitch(j["root"] + "4"); ps = [r] + [r.transpose(i) for i in q]
        return {"names": [p.name for p in ps], "pcs": sorted({p.pitchClass for p in ps})}
    if t == "key_sig":
        k = key.Key(j["tonic"], j["mode"]); return {"sharps": k.sharps, "relative": k.relative.tonic.name + " " + k.relative.mode, "parallel": k.parallel.tonic.name + " " + k.parallel.mode}
    return {"err": "unknown type"}
def run(j):
    if j["kind"] == "cad": return cad_job(j)
    if j["kind"] == "music": return music_job(j)
    return {"err": "unknown kind"}
def main():
    for line in sys.stdin:
        try: j = json.loads(line)
        except Exception: continue
        rfd, wfd = os.pipe(); pid = os.fork()
        if pid == 0:
            os.close(rfd)
            try:
                signal.alarm(int(j.get("timeout", 60))); resource.setrlimit(resource.RLIMIT_AS, (6 * 2**30, 6 * 2**30))
                try: res = run(j)
                except BaseException as e: res = {"err": (type(e).__name__ + ": " + str(e))[:300]}
                os.write(wfd, (json.dumps(res) + "\n").encode())
            finally: os._exit(0)
        os.close(wfd); data = b""
        with os.fdopen(rfd, "rb") as f: data = f.read()
        os.waitpid(pid, 0)
        sys.stdout.write((data.decode().strip() or json.dumps({"err": "timeout/killed"})) + "\n"); sys.stdout.flush()
main()
