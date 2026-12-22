# Parche: heap invitado 4 GB (default off)

Dónde: `hle_svc.c`, la capa que posee `app_pool` y `SetHeapSize`
(documentado en `dm/games/README.md`: `mem_reserve`, `mem_alias`,
`mem_stack`, `app_pool`; `SetHeapSize` cobra `mem_used` junto al heap).

Cambio (lo inserta `scripts/apply-banana-android12.py`):
```c
#include <stdlib.h>
static unsigned long long dm_guest_heap_cap(unsigned long long req) {
    const char *v = getenv("DM_GUEST_HEAP_4GB");
    const unsigned long long cap = 4ULL * 1024ULL * 1024ULL * 1024ULL;
    if (v && v[0] == '1' && req > cap) return cap;
    return req; /* default: unchanged */
}
```
Y se aplica `dm_guest_heap_cap(req)` al tamaño pedido en `SetHeapSize`,
reportando además `min(app_pool, cap)` en GetInfo/QueryMemoryInfo cuando la
opción está encendida, para que el juego dimensione su heap como
total − usado y pida ≤4 GiB en vez de 9216 MiB.

Default: apagado. Sin `DM_GUEST_HEAP_4GB=1`, `req` pasa intacto.

Riesgo conocido: Ocarina of Time (Switch 2) pide heap invitado de 9216 MiB y
su `SetHeapSize` principal falla por debajo de ~7424 MiB según el fork
OoT Native. Con 4 GiB puede abortar en `nninitStartup`/`nnMain`. Es una
prueba para el S10 (8 GB, Snapdragon 855, Android 12), combinable con
Strong RAM saver, preset Performance 960x540 y Full vegetation off.
