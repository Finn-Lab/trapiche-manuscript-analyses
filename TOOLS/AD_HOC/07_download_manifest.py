#!/usr/bin/env python3
"""Parallel download of manifest URLs -> LOCAL_PATH.
Usage: 07_download_manifest.py MANIFEST.tsv STATUS_DIR [--task I --ntasks N] [--threads T] [--limit K]
Rows with row_index % ntasks == task are handled. Existing non-empty files are skipped.
Writes STATUS_DIR/status_<task>.tsv with URL, http status, bytes, seconds."""
import argparse, csv, os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ap = argparse.ArgumentParser()
ap.add_argument("manifest"); ap.add_argument("status_dir")
ap.add_argument("--task", type=int, default=int(os.environ.get("SLURM_ARRAY_TASK_ID", 0)))
ap.add_argument("--ntasks", type=int, default=1)
ap.add_argument("--threads", type=int, default=8)
ap.add_argument("--limit", type=int, default=None)
a = ap.parse_args()

rows = [r for i, r in enumerate(csv.DictReader(open(a.manifest), delimiter="\t")) if i % a.ntasks == a.task]
if a.limit: rows = rows[:a.limit]
local = threading.local()
def session():
    if not hasattr(local, "s"):
        s = requests.Session()
        s.mount("https://", HTTPAdapter(max_retries=Retry(total=8, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504), allowed_methods=("GET",))))
        local.s = s
    return local.s

def fetch(r):
    dest = r["LOCAL_PATH"]
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return r["URL"], "skip", os.path.getsize(dest), 0.0
    t0 = time.time()
    # Many SLURM array tasks (possibly on different compute nodes) create sibling
    # directories under the same shared filesystem concurrently. A directory just
    # mkdir'd by another node can briefly be invisible to this node
    # cache, so open()/os.replace() can raise FileNotFoundError even though the
    # mkdir already succeeded elsewhere. Retry the whole mkdir+download+write
    # sequence a few times on that specific error.
    last_exc = None
    for attempt in range(4):
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with session().get(r["URL"], stream=True, timeout=(30, 600)) as resp:
                if resp.status_code != 200:
                    return r["URL"], str(resp.status_code), 0, time.time() - t0
                tmp = f"{dest}.{os.getpid()}.{threading.get_ident()}.part"; n = 0
                with open(tmp, "wb") as fh:
                    for chunk in resp.iter_content(1 << 16):
                        fh.write(chunk); n += len(chunk)
                os.replace(tmp, dest)
                return r["URL"], "200", n, time.time() - t0
        except FileNotFoundError as e:
            last_exc = e
            time.sleep(0.5 * (attempt + 1))
        except Exception as e:
            return r["URL"], f"ERR:{type(e).__name__}", 0, time.time() - t0
    return r["URL"], f"ERR:{type(last_exc).__name__}", 0, time.time() - t0

os.makedirs(a.status_dir, exist_ok=True)
t0 = time.time(); done = 0
with open(f"{a.status_dir}/status_{a.task:03d}.tsv", "w") as out, ThreadPoolExecutor(a.threads) as ex:
    out.write("URL\tSTATUS\tBYTES\tSECONDS\n")
    for fut in as_completed([ex.submit(fetch, r) for r in rows]):
        u, st, n, s = fut.result(); done += 1
        out.write(f"{u}\t{st}\t{n}\t{s:.2f}\n"); out.flush()
        if done % 200 == 0:
            print(f"{done}/{len(rows)} files, {done/(time.time()-t0):.2f} files/s", flush=True)
print(f"task {a.task}: {done} files in {time.time()-t0:.0f}s", flush=True)
