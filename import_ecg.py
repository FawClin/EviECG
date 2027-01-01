import csv, ast, urllib.request, pathlib, json, concurrent.futures, time
base="https://physionet.org/files/ptb-xl/1.0.3/"
out=pathlib.Path("clinical"); out.mkdir(exist_ok=True)
def get(p):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(base+p,timeout=60) as r: return r.read()
        except Exception:
            if attempt==2: raise
            time.sleep(2)
keys="NORM IMI AMI LBBB RBBB LVH AFIB STACH SBRAD IRBBB".split()
groups={k:[] for k in keys}
for row in csv.DictReader(get("ptbxl_database.csv").decode().splitlines()):
    codes=ast.literal_eval(row["scp_codes"])
    matches=[k for k in keys if codes.get(k)==100]
    if len(matches)==1: groups[matches[0]].append(dict(key=matches[0],path=row["filename_lr"]))
items=[]
while len(items)<1000 and any(groups.values()):
    for g in groups.values():
        if g and len(items)<1000: items.append(g.pop(0))
def download(item):
    try:
        p=item["path"]; target=out/p; target.parent.mkdir(parents=True,exist_ok=True)
        for ext in [".hea",".dat"]:
            f=pathlib.Path(str(target)+ext)
            if not f.exists(): f.write_bytes(get(p+ext))
        return item
    except Exception as e:
        print(item["path"],e,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    good=[x for x in pool.map(download,items) if x]
if not good: raise RuntimeError("No ECGs downloaded")
(out/"index.json").write_text(json.dumps(good))
(out/"ATTRIBUTION.txt").write_text("PTB-XL, Wagner et al., PhysioNet, version 1.0.3, https://doi.org/10.13026/kfzx-aw45. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . Selected records, original waveform files; educational display and labels adapted.")
print("Downloaded",len(good))
