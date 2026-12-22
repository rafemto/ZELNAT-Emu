# Peanuts Native 0.2.2.1 → Android 12 (minSdk 31)

Workflow corregido para `rafemto/ZELNAT-Emu` (rama `intel-only`), sin Eden:
checkout directo de `igawa6/peanuts-native` tag `v0.2.2.1-1`.

## Por qué fallaba la v3

- `android/ondevice/build.sh` es un script **zsh de Mac** (`#!/bin/zsh`,
  `${0:A:h}`, `$=CC`, globs `(N)`). La v3 lo corría con `bash`, y antes el
  shebang daba `cannot execute: required file not found` (zsh no viene en
  el runner). Corrección: instalar zsh y correrlo con zsh desde la raíz
  del repo.
- En este tag **no existe `tools/build_packer.py`**: el packer on-device
  se construye con `android/ondevice/build.sh <workdir>` → `<workdir>/stage`
  y Gradle lo recibe con `-PnxPackStage=<workdir>/stage`.
- Sin `ANDROID_NDK_HOME`, el script busca el NDK en `~/Library/Android/sdk`
  (ruta de Mac). Aquí se fija al NDK 28.2.13676358 del runner.
- Faltaban `ninja-build` (Capstone va con `-G Ninja`), .NET 10 SDK (el
  traductor `libdmsh_xlate.so` es NativeAOT) y clang/zlib para NativeAOT.
- Las `.so` del packer se compilaban `--target=aarch64-linux-android33` /
  `ANDROID_PLATFORM=android-33`. Con minSdk 31 eso puede impedir cargarlas
  en Android 12: se parchean a 31 en el workflow.

## Qué compila

- `-PnxApp=peanuts -PnxAppId=peanuts12` (input, por defecto `peanuts12`):
  se instala **al lado** del Peanuts de release, con sus propios datos;
  no hay que desinstalar el release ni se pierden saves. Con
  `app_id=peanuts` usa el mismo id pero firma debug: Android rechazará
  instalarlo encima del release.
- `-PnxVersion=0.2.2.1 -PnxMinSdk=31` (Peanuts ya trae minSdk 31 por
  defecto; se pasa explícito y se verifica con `aapt2` que el APK dice
  `sdkVersion:'31'`).
- Packer **real** por defecto (`pack_engine=native`): CPython 3.14,
  Capstone, lz4, traductor y SPIRV-Tools dentro del APK, para que
  Prepare funcione en el teléfono. `pack_engine=fake` solo sirve para
  ver pantallas: sus packs nunca arrancan (queda avisado en la corrida).
- Si el packer falla, la corrida sube `xlate.log`/`spvtools.log` como
  artefacto `peanuts-packer-logs` para ver el error exacto.

## Honesto

- Peanuts ya soporta Android 12 en el launcher (minSdk 31, llamadas API 33
  con guardas), pero su propio código avisa: **los juegos necesitan
  Android 13 o un driver Vulkan 1.3**. En el S10 (Android 12, Adreno 640)
  el APK debe instalar y abrir; que un juego arranque depende del driver
  (Turnip puede dar Vulkan 1.3 donde el de sistema no).
- La etapa `tools` del packer (NativeAOT .NET 10 cruzado a Android arm64
  desde Linux) es la parte nunca probada en Ubuntu: upstream la construye
  en Mac. Si falla, el log queda en el artefacto y se ajusta desde ahí;
  no se cae a fake en silencio.
- Sin keys, firmware ni juegos. Solo artefacto en el fork.

## Subir a rafemto/ZELNAT-Emu (intel-only)

- `.github/workflows/peanuts-android12.yml` (reemplaza la v3)
- Correr Actions → peanuts-android12 → `app_id=peanuts12`,
  `pack_engine=native` (o dejar que el push lo dispare con esos valores).
