# Agregar modos nuevos

Los modos se agregan solo a partir de paquetes capturados de MSI Center. No se deben
probar valores no capturados en el controlador.

Las capturas del [issue #2289 de OpenRGB](https://gitlab.com/CalcProgrammer1/OpenRGB/-/issues/2289)
ya están incorporadas (`tests/captured_packets.tsv`). Para colores arbitrarios, otras
velocidades u otros modos, hacen falta capturas nuevas.

## Capturar desde Windows

1. Instalar Wireshark e incluir **USBPcap** durante la instalación.
2. Iniciar una captura en la interfaz USBPcap del bus donde está el dispositivo
   `1462:1563`.
3. En MSI Center, aplicar un único modo o cambio. Detener la captura y guardarla con un
   nombre descriptivo, por ejemplo `rainbow_speed1.pcapng`.
4. Repetir variando un solo parámetro por vez (velocidad, brillo o color), para poder
   identificar qué byte controla cada uno.

Las capturas se guardan en `captures/`, que está excluido del repositorio.

## Extraer los paquetes

```bash
tshark -r captures/ARCHIVO.pcapng -Y 'usb.bmRequestType == 0x21' \
  -T fields -e frame.number -e usb.data_fragment
```

Cada línea es un *feature report* enviado al controlador. Se compara con el formato
descrito en [`protocolo.md`](protocolo.md).

## Incorporar el modo

1. Agregar los paquetes a `tests/captured_packets.tsv` y la prueba correspondiente en
   `tests/test_msi_kbd_rgb.py`.
2. Implementar el modo en `src/msi-kbd-rgb.py`: si sigue la estructura conocida, como
   campos de la plantilla; si no, como paquete completo en `CAPTURED`.
3. Verificar con `--dry-run` que el paquete generado coincide con la captura.
4. Probarlo en el teclado y documentarlo en `protocolo.md`.

## Recuperación

Si el teclado deja de responder, apagar la notebook por completo durante unos segundos.
Si persiste, aplicar cualquier modo desde MSI Center en Windows.
