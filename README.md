# msi-kbd-rgb

**Español** | [English](README.en.md)

Control de la retroiluminación RGB del teclado en notebooks MSI con el controlador
MysticLight MS-1563 (USB `1462:1563`) desde Linux, sin MSI Center.

Hace que **Fn+F8** funcione como en Windows: cada pulsación pasa al siguiente modo
(apagado, blanco, rojo, verde, azul, arco iris y ciclo de respiración). Funciona desde el
arranque, también en la consola de texto, y recuerda el último modo al reiniciar o al
volver de la suspensión.

## Hardware probado

| Equipo | Controlador | Sistema |
|---|---|---|
| MSI Crosshair 17 A11UDK (MS-17L2) | MysticLight MS-1563 `1462:1563` | Debian 13, kernel 6.12 |

El mismo controlador está presente en otros modelos (Alpha 15/17, Pulse GL76, entre
otros). La asignación de la tecla está limitada a la Crosshair 17; ver
[Otros modelos](#otros-modelos).

## Funcionamiento

```
Fn+F8 → scancode 0x8e → hwdb → KEY_KBDILLUMTOGGLE → msi-kbd-rgb → feature report HID → MS-1563
```

En Windows la tecla no actúa sobre los LEDs: MSI Center la recibe y envía la orden al
controlador por USB. Linux no tiene un driver para este controlador, así que
`msi-kbd-rgb` cumple ese papel. El formato de los paquetes está documentado en
[`docs/protocolo.md`](docs/protocolo.md).

## Instalación

Requisitos: Python 3 (sin dependencias externas), systemd y udev.

```bash
git clone https://github.com/mauroot/msi-kbd-rgb.git
cd msi-kbd-rgb
sudo ./install.sh
```

El instalador copia el programa a `/usr/local/bin/msi-kbd-rgb`, la regla de la tecla a
`/etc/udev/hwdb.d/`, el servicio `msi-kbd-rgb.service` y un script que restaura el modo
al volver de la suspensión.

Para desinstalar: `sudo ./uninstall.sh`.

## Uso

```bash
sudo msi-kbd-rgb set red 3          # color fijo: white | red | green | blue, brillo 1-5
sudo msi-kbd-rgb breathe blue 1     # respiración, velocidad 0-2
sudo msi-kbd-rgb rainbow            # cambio de color continuo ("Color Shift")
sudo msi-kbd-rgb breathing-cycle    # respiración que recorre 7 colores
sudo msi-kbd-rgb off                # apagar
sudo msi-kbd-rgb next               # siguiente modo, igual que Fn+F8
sudo msi-kbd-rgb restore            # reaplicar el último modo
msi-kbd-rgb status                  # mostrar el modo guardado
msi-kbd-rgb set blue 5 --dry-run    # mostrar el paquete sin enviarlo
```

### Configurar el ciclo de Fn+F8

El orden se define en la lista `CYCLE` de `src/msi-kbd-rgb.py`. Después de modificarla,
volver a ejecutar `sudo ./install.sh`.

```python
CYCLE = [
    ("off",),
    ("steady", "white", 5),
    ("steady", "red", 5),
    ("steady", "green", 5),
    ("steady", "blue", 5),
    ("rainbow",),
    ("breathing-cycle",),
]
```

Modos disponibles: `("off",)`, `("steady", COLOR, 1-5)`, `("breathing", COLOR, 0-2)`,
`("rainbow",)` y `("breathing-cycle",)`.

## Seguridad

- **Solo se envían combinaciones capturadas de MSI Center.** Se han reportado
  controladores RGB de MSI dañados por comandos no documentados, así que el programa
  rechaza cualquier modo, color o valor que no figure en las capturas.
- **El descriptor HID se verifica antes de cada envío.** Si el dispositivo no coincide
  byte a byte con el MS-1563 conocido, no se envía nada.
- **El servicio corre como root** para leer el teclado y escribir en el dispositivo HID.
  Solo procesa la tecla de iluminación, no tiene acceso a la red ni a `/home` y solo
  puede escribir en `/var/lib/msi-kbd-rgb`.

El software se distribuye sin garantía; ver [`LICENSE`](LICENSE).

## Limitaciones

- Colores disponibles: blanco, rojo, verde y azul. Los colores arbitrarios y la velocidad
  del arco iris requieren nuevas capturas; ver [`docs/agregar-modos.md`](docs/agregar-modos.md).
- No hay control por zonas.
- Como Fn+F8 se asigna a `KEY_KBDILLUMTOGGLE`, algunos entornos de escritorio pueden
  mostrar un aviso de brillo del teclado.

## Otros modelos

Para usarlo en otro modelo con el mismo controlador:

1. Confirmar el controlador: `lsusb | grep 1462:1563`.
2. Obtener el scancode de la tecla de iluminación con `sudo evtest` (campo `MSC_SCAN`).
3. Ajustar el patrón del modelo (`pn...`) y el scancode en
   `system/90-msi-crosshair17-kbd.hwdb`.

Se agradecen los reportes de modelos probados.

## Desarrollo

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas no requieren el hardware: comparan cada modo con los paquetes reales de las
capturas (`tests/captured_packets.tsv`).

```
src/       programa (línea de comandos y servicio)
system/    regla hwdb, unidad systemd y script de suspensión
docs/      protocolo, diseño y guía para agregar modos
tests/     pruebas unitarias
```

## Créditos

- Capturas USB del MS-1563: [OpenRGB, issue #2289](https://gitlab.com/CalcProgrammer1/OpenRGB/-/issues/2289).
- Método de envío por *feature report* y plantilla base:
  [Teftelka24/msi-kbd-backlight-linux](https://github.com/Teftelka24/msi-kbd-backlight-linux) (GPL-2.0).

## Licencia

[GPL-2.0](LICENSE).
