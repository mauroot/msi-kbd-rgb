# Protocolo del MysticLight MS-1563

Protocolo deducido de las 20 capturas USB de MSI Center publicadas en
[OpenRGB #2289](https://gitlab.com/CalcProgrammer1/OpenRGB/-/issues/2289)
(equipo: MSI Alpha 15 B5EEK). Los 38 paquetes extraídos están en
[`tests/captured_packets.tsv`](../tests/captured_packets.tsv), y las pruebas verifican que
el programa los reproduce byte por byte.

## Dispositivo

| Campo | Valor |
|---|---|
| USB VID:PID | `1462:1563` |
| Nombre HID | `MSI MysticLight MS-1563 v0001` |
| Driver Linux | `hid-generic` → `/dev/hidrawN` |
| Página de uso | `0xFF00` (propietaria del fabricante) |

El descriptor HID (157 bytes) declara los informes 1 a 7. El programa lo compara byte a
byte antes de enviar nada (`EXPECTED_DESC` en `src/msi-kbd-rgb.py`).

## Envío

- **Tipo:** *feature report* (`SET_REPORT`: `bmRequestType 0x21`, `bRequest 0x09`, `wValue 0x0302`).
- **En Linux:** `ioctl(fd, HIDIOCSFEATURE(64), paquete)` sobre `/dev/hidrawN`.
- **Report ID:** `0x02`. **Longitud:** 64 bytes (incluye el Report ID).
- MSI Center envía **un solo paquete** por cambio, sin paquete de confirmación.

## Formato del paquete

| Byte | Campo | Valores capturados |
|---|---|---|
| 0 | Report ID | `02` |
| 1 | — | siempre `00` |
| 2 | **Modo** | `00` apagado · `01` fijo · `02` respiración · `05` cambio de color |
| 3 | **Velocidad** | `00` (mínima) · `01` · `02` (máxima) |
| 4 | **Brillo** | `02` · `04` · `06` · `08` · `0a` (niveles 1 a 5) |
| 5 | **Cantidad de colores** | `01` (solo el primero) · `07` (recorre los 7) |
| 6–26 | **Paleta**: 7 colores RGB (3 bytes cada uno) | ver abajo |
| 27–63 | — | siempre `00` |

### Paletas observadas

| Uso | Colores (bytes 6–26) |
|---|---|
| Plantilla por defecto / cambio de color (arco iris) | `color1` · naranja `ff5000` · amarillo `ffff00` · verde `00ff00` · azul `0000ff` · violeta `9600ff` · magenta `ff00ff` |
| Ciclo de respiración | blanco `ffffff` · rojo `ff0000` · amarillo `ffff00` · verde `00ff00` · cian `00ffff` · azul `0000ff` · magenta `ff00ff` |

La paleta del ciclo de respiración coincide con la que muestra MSI Center para ese modo.

## Modos implementados

| Modo | Nombre en MSI Center | Construcción |
|---|---|---|
| `off` | Off | plantilla con modo `00` |
| `steady COLOR 1-5` | Steady | plantilla con modo `01`, brillo y color 1 |
| `breathing COLOR 0-2` | Breathing | plantilla con modo `02`, velocidad y color 1 (brillo máximo) |
| `breathing-cycle` | Breathing Cycle | paquete completo de la captura 19 |
| `rainbow` | Color Shift | paquete completo de la captura 19 |

## No verificado

- **Otros valores del modo** (`03`, `04`, `06`…): no aparecen en las capturas.
- **Colores arbitrarios** en la paleta: probablemente funcionan, pero no están capturados.
- **Respiración con brillo menor que el máximo**: la captura 18 dice "Brightness Full-to-MIN",
  pero todos sus paquetes tienen el byte 4 en `0a`.
- **Velocidad del cambio de color y del ciclo de respiración**: solo se capturó `02`.
- **Capturas 19 f13, f15 y f17**: son apagado, fijo blanco y respiración blanca con la
  paleta del ciclo de respiración en los colores 2 a 7. Como el byte 5 vale `01`, esos colores
  no se usan.

Para incorporar modos nuevos, ver [`agregar-modos.md`](agregar-modos.md).
