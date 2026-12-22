# Banana Native Android 12 + heap invitado 4 GB (opcional, default off)

Para Rafa, fork `rafemto/ZELNAT-Emu` rama `intel-only`. Sin keys, firmware ni juegos.

## Qué hace
1. **Android 12**: baja `minSdk` de 33 (Android 13) a **31** (Android 12) en los
   `build.gradle*` y compila con `-PnxMinSdk=31`. Ojo: instalar en Android 12
   no garantiza que corra; Banana pide Android 13+, Snapdragon/Adreno y 12 GB
   de RAM, y puede usar APIs de Android 13 que en el S10 fallen al ejecutar.
2. **Heap invitado de 4 GB, desactivado por defecto**: nueva opción
   `DM_GUEST_HEAP_4GB`. Apagada (default, `0` o sin definir) el comportamiento
   es el de upstream, sin cambios. Encendida (`1`), el tamaño pedido a
   `SetHeapSize` se recorta a 4 GiB y el pool reportado al juego se limita en
   consecuencia, para que un juego que pide 9216 MiB (Ocarina of Time remake)
   pida como máximo 4 GiB.
   - Advertencia honesta: upstream documenta que el `SetHeapSize` principal
     de Ocarina falla por debajo de ~7424 MiB. Pedir 4 GB es un experimento
     para teléfonos de 8 GB como el S10 Snapdragon; puede que el juego
     aborte al arrancar en vez de cerrarse por RAM. No es una garantía.
3. **Workflow** `.github/workflows/banana-android12.yml`: descarga Banana
   Native de Wick3dPhant0m (ref `android` por defecto, cambiable al lanzar),
   aplica el parche con `scripts/apply-banana-android12.py`, compila y deja
   el APK como artefacto de la corrida. No publica nada fuera del repo.
   El input `guest_heap_4gb` viene en `false` por defecto.

## Archivos
- `.github/workflows/banana-android12.yml` — workflow listo para subir al fork.
- `scripts/apply-banana-android12.py` — parche: minSdk 31 + opción de heap.
  Falla en voz alta si no encuentra `hle_svc.c`, para no compilar sin parche
  creyendo que sí.
- `patches/guest-heap-4gb.md` — explicación del cambio en la capa SVC/HLE.

## Cómo activarlo en el teléfono (cuando exista el APK)
La opción va por variable de entorno del proceso del juego
(`DM_GUEST_HEAP_4GB=1`), pensada para exponerse luego como ajuste en la app
(Game settings → Advanced → Guest heap 4 GB, off por defecto). Hasta que ese
ajuste exista en la UI, el workflow puede hornearla con el input en `true`.

## Pendiente de aprobación
La clonación local de Banana Native para verificar anclas exactas del parche
quedó sin aprobar y no se reintentó. Antes de dar el APK por bueno hay que
correr el workflow en el fork y revisar el log: si el script no encuentra
`hle_svc.c` o el task de Gradle no es `apk`, la corrida lo dirá y se ajusta.
