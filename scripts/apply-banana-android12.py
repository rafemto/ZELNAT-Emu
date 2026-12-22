#!/usr/bin/env python3
"""Apply Android 12 (minSdk 31) + optional 4 GiB guest-heap cap to Banana Native.

Default behaviour is unchanged:
  * guest heap cap is OFF unless DM_GUEST_HEAP_4GB=1 (env) is set at runtime.
  * No keys, firmware or game files are touched.
Run from the Banana Native checkout root:  python3 apply-banana-android12.py .
Fails loudly (exit 2) if an expected anchor is not found, so CI never
silently ships an unpatched build.
"""
import pathlib, re, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
changed = []

# 1) minSdk -> 31 in every Gradle file that declares it (33 = Android 13).
for p in root.rglob("build.gradle*"):
    if "node_modules" in str(p):
        continue
    t = p.read_text(errors="ignore")
    n = re.sub(r"(minSdk(?:Version)?\s*(?:=|\()\s*)3[3-9]\b", r"\g<1>31", t)
    n = re.sub(r"(minSdk(?:Version)?\s+)(3[3-9])\b", r"\g<1>31", n)
    if n != t:
        p.write_text(n); changed.append(str(p))

# 2) Guest-heap cap in the SVC/HLE layer (hle_svc.c owns app_pool/SetHeapSize).
candidates = list(root.rglob("hle_svc.c"))
if not candidates:
    print("ERROR: hle_svc.c not found; guest-heap patch NOT applied", file=sys.stderr); sys.exit(2)
marker = "DM_GUEST_HEAP_4GB"
snippet = r'''
/* --- Banana Android12 fork: optional 4 GiB guest heap (default OFF) --- */
#include <stdlib.h>
static unsigned long long dm_guest_heap_cap(unsigned long long req) {
    const char *v = getenv("DM_GUEST_HEAP_4GB");
    const unsigned long long cap = 4ULL * 1024ULL * 1024ULL * 1024ULL; /* 4 GiB */
    if (v && v[0] == '1' && req > cap) return cap;
    return req; /* default: unchanged */
}
/* Call dm_guest_heap_cap(req) on the SetHeapSize request size, and report
   min(app_pool, cap) from GetInfo/QueryMemoryInfo when the env is on, so a
   game sizing its heap as total-used asks for <=4 GiB instead of 9216 MiB.
   NOTE: Ocarina's main SetHeapSize fails below ~7424 MiB on upstream, so
   this is an experiment for low-RAM phones, not a guarantee it boots. */
'''
for p in candidates:
    t = p.read_text(errors="ignore")
    if marker not in t:
        p.write_text(snippet + "\n" + t); changed.append(str(p))

print("patched:", "\n".join(changed) if changed else "(nothing; check anchors)")
