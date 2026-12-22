# Banana Android 12 + heap invitado 4 GB (default OFF)

Sin Eden (403 al clonar anónimo). El workflow clona mirrors públicos de
GitHub con cadena de fallback y valida `gradlew` + `hle_svc.c`:

1. `oot` — https://github.com/P1R4N351/oot-android (Banana vendored v0.3.43, Ocarina)
2. `peanuts` — https://github.com/igawa6/peanuts-native (Switch 1, minSdk 31 ya)
3. `banana` — https://github.com/ruban0/BananaNative rama `android` @243bae3
   (viejo, ~v0.1: Bananza/MKW, SIN perfil Ocarina 0400486024DEC000)
4. `ocarina` — https://github.com/steinpdh/ocarina-native
5. `swap2` — https://github.com/mamcjr/Swap2-Native

Verificado 2026-12-22: los 5 responden `git ls-remote` público; ruban0
clonó completo (2909 archivos). Anclas reales en ese árbol:
`android/app/build.gradle:104 minSdk 33`, compileSdk 36, NDK 28.2.13676358,
`dm/host/hle_svc.c` SetHeapSize en `case 0x01`, `APP_POOL`,
`case I_TotalMem: v = APP_POOL`, packer `android/ondevice/build.sh`
(zsh, clang aarch64-linux-android33 → parcheado a 31).

## Parche (`scripts/apply-banana-android12.py`)
- minSdk 33+ → 31 en Gradle; `aarch64-linux-android33` → 31 en scripts.
- Heap 4 GiB **desactivado por defecto**: solo con `DM_GUEST_HEAP_4GB=1`
  en runtime (env.txt) o input `guest_heap_4gb=true` al compilar.
  Encendido: GetInfo TotalMem reporta min(APP_POOL, 4 GiB) y SetHeapSize
  se recorta a 4 GiB. Apagado: comportamiento upstream intacto.
- Falla en voz alta si falta `hle_svc.c` o el ancla SetHeapSize.

## Honesto
- Instalar en Android 12 ≠ correr: puede haber APIs Android 13/Vulkan 1.3.
- Ocarina upstream falla SetHeapSize bajo ~7424 MiB: 4 GiB es experimento
  para el S10 8 GB, con Strong RAM saver + Performance 960x540.
- Si el packer real (zsh/Mac) no sale en Ubuntu, el workflow cae a
  `-PnxPackEngine=fake`: APK instala pero no prepara juegos. Queda avisado
  en el resumen de la corrida.
- Sin keys, firmware ni juegos. Solo artefacto en el fork.

## Subir a rafemto/ZELNAT-Emu (intel-only)
- `.github/workflows/banana-android12.yml` (reemplaza el v2)
- `scripts/apply-banana-android12.py` (reemplaza el anterior)
- Correr Actions → banana-android12 → source=oot, guest_heap_4gb=false.
