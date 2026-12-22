#!/usr/bin/env python3
"""Banana/NXNative -> Android 12 (minSdk 31) + optional 4 GiB guest heap.

Default OFF: with no env and no --heap-default-on, behaviour is upstream.
Turn on at runtime with DM_GUEST_HEAP_4GB=1 (env.txt), or bake the default
with --heap-default-on. When ON:
  * GetInfo TotalMem reports min(APP_POOL, 4 GiB), so a game sizing its heap
    as total-used asks for <=4 GiB instead of e.g. 9216 MiB (Ocarina).
  * SetHeapSize request is capped at 4 GiB.
Verified anchors (ruban0/BananaNative android @243bae3, same lineage in
Peanuts/OoT forks): android/app/build.gradle `minSdk 33`,
dm/host/hle_svc.c `#define APP_POOL`, `size_t size = regs[1];`,
`case I_TotalMem: case I_TotalNonSys: v = APP_POOL;`
Fails loudly (exit 2) if hle_svc.c or the SetHeapSize anchor is missing.
No keys, firmware or game files are touched.
"""
import pathlib, re, sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
heap_default_on = "--heap-default-on" in sys.argv
root = pathlib.Path(args[0] if args else ".")
changed = []

# 1) minSdk 33+ -> 31 (Android 12) in Gradle files.
for p in root.rglob("build.gradle*"):
    if "node_modules" in str(p):
        continue
    t = p.read_text(errors="ignore")
    n = re.sub(r"(minSdk(?:Version)?\s*(?:=|\(|\s)\s*)3[3-9]\b", r"\g<1>31", t)
    if n != t:
        p.write_text(n); changed.append(f"minSdk31 {p}")

# 2) Native target android33 -> android31 in build scripts (packer clang).
for pat in ("*.sh", "*.py", "*.cmake", "CMakeLists.txt"):
    for p in root.rglob(pat):
        if "third_party" in str(p):
            continue
        t = p.read_text(errors="ignore")
        n = t.replace("aarch64-linux-android33", "aarch64-linux-android31")
        n = n.replace("ANDROID_PLATFORM=android-33", "ANDROID_PLATFORM=android-31")
        if n != t:
            p.write_text(n); changed.append(f"android31 {p}")

# 3) Guest-heap cap wired into hle_svc.c.
candidates = [p for p in root.rglob("hle_svc.c") if "tests" not in str(p)]
if not candidates:
    print("ERROR: hle_svc.c not found; heap patch NOT applied", file=sys.stderr)
    sys.exit(2)

default_macro = "1" if heap_default_on else "0"
helper = f"""
/* --- fork: optional 4 GiB guest heap, DEFAULT OFF (DM_GUEST_HEAP_4GB=1) --- */
#ifndef DM_GUEST_HEAP_4GB_DEFAULT
#define DM_GUEST_HEAP_4GB_DEFAULT {default_macro}
#endif
static int dm_guest_heap_4gb_on(void) {{
    const char *v = getenv("DM_GUEST_HEAP_4GB");
    if (v && *v) return v[0] == '1';
    return DM_GUEST_HEAP_4GB_DEFAULT;
}}
static unsigned long long dm_guest_heap_cap_ull(unsigned long long req) {{
    const unsigned long long cap = 4ULL * 1024ULL * 1024ULL * 1024ULL;
    return (dm_guest_heap_4gb_on() && req > cap) ? cap : req;
}}
static size_t dm_guest_heap_cap_size(size_t req) {{
    return (size_t)dm_guest_heap_cap_ull((unsigned long long)req);
}}
/* NOTE: upstream Ocarina SetHeapSize fails below ~7424 MiB; 4 GiB is an
   experiment for 8 GB phones (combine Strong RAM saver + Performance
   960x540). It may abort at boot instead of being killed for RAM. */
"""

wired = 0
for p in candidates:
    t = p.read_text(errors="ignore")
    if "DM_GUEST_HEAP_4GB" in t:
        print(f"already patched: {p}"); wired += 1; continue
    orig = t
    # insert helper after APP_POOL define (fallback: after first #include)
    m = re.search(r"^#define APP_POOL.*$", t, re.M)
    if m:
        t = t[:m.end()] + "\n" + helper + t[m.end():]
    else:
        m2 = re.search(r"^#include.*$", t, re.M)
        if not m2:
            continue
        t = t[:m2.end()] + "\n" + helper + t[m2.end():]
    # wire SetHeapSize request
    t, n1 = re.subn(r"(size_t size = regs\[1\];)",
                    r"\1\n        size = dm_guest_heap_cap_size(size); /* fork: 4GiB cap, default off */",
                    t, count=1)
    # wire reported total pool
    t, n2 = re.subn(r"(case I_TotalMem:[^;]*?v = )APP_POOL(;)",
                    r"\1dm_guest_heap_cap_ull(APP_POOL)\2", t, count=1)
    if n1 == 0:
        print(f"ERROR: SetHeapSize anchor missing in {p}", file=sys.stderr)
        sys.exit(2)
    if t != orig:
        p.write_text(t); changed.append(f"heap4gb wired (setheap={n1} totalmem={n2}) {p}")
        wired += 1

if not wired:
    print("ERROR: no hle_svc.c patched", file=sys.stderr); sys.exit(2)
print("patched:\n" + "\n".join(changed))
