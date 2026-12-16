# Decisiones de diseño

## Contexto

En notebooks MSI con el controlador MysticLight MS-1563, la retroiluminación del teclado
la maneja un dispositivo USB independiente (`1462:1563`). El firmware no actúa sobre él:
en Windows, MSI Center recibe la tecla de iluminación y envía la orden por USB.

En Linux, el dispositivo queda asociado al driver genérico `hid-generic` (`/dev/hidrawN`)
y la combinación Fn+F8 llega como el scancode `0x8e` del teclado
`AT Translated Set 2 keyboard`, sin tecla asignada en la tabla de systemd
(`60-keyboard.hwdb`).

## Envío de paquetes capturados

Se consideraron OpenRGB, `msi-mysticlight` y `meestic`. En ese momento, ninguno tenía
soporte confirmado para el MS-1563, o enviaba paquetes pensados para otros controladores.

Este proyecto se basa en el método de
[msi-kbd-backlight-linux](https://github.com/Teftelka24/msi-kbd-backlight-linux):
reproducir los *feature reports* que envía MSI Center. Aunque las capturas permiten deducir
la estructura completa del paquete, solo se aceptan las combinaciones que aparecen en
ellas. Los modos `rainbow` y `breathing-cycle` se envían exactamente como fueron capturados.
Las pruebas verifican los 38 paquetes reales.

## Servicio systemd en lugar de un atajo del escritorio

Un atajo del entorno gráfico solo funciona con una sesión iniciada. El servicio funciona
desde el arranque, también en la consola de texto, y restaura el último modo al iniciar.
Se descartó `triggerhappy` porque se ejecuta como `nobody` y habría requerido además una
regla udev para dar acceso a `/dev/hidrawN`.

## `KEY_KBDILLUMTOGGLE` mediante hwdb

Es el código estándar para alternar la iluminación del teclado. La regla se limita a la
Crosshair 17 (`pnCrosshair17*`) para no alterar otros equipos.

## Solo biblioteca estándar

El programa usa `ioctl(HIDIOCSFEATURE)` y lee directamente `struct input_event`, sin
`hidapi` ni `python-evdev`. No hay dependencias que instalar, y el servicio se puede
restringir con las opciones de aislamiento de systemd.

## Aislamiento del servicio

El servicio necesita privilegios de root para leer el dispositivo de entrada y escribir en
`/dev/hidrawN`. Para limitar el impacto, se ejecuta sin red (`PrivateNetwork`), sin acceso a
`/home` (`ProtectHome`), con el sistema de archivos en solo lectura (`ProtectSystem=strict`)
excepto su directorio de estado, y solo procesa un código de tecla.
