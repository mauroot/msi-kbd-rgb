# Changelog

## [0.2.0] - 2026-12-16

- Nuevos modos, tomados de las capturas de MSI Center: respiración (`breathe COLOR 0-2`),
  arco iris (`rainbow`, "Color Shift") y ciclo de respiración (`breathing-cycle`).
- El ciclo de Fn+F8 incluye arco iris y ciclo de respiración.
- Documentación del protocolo: modo, velocidad, brillo, cantidad de colores y paleta.
- Las pruebas comparan cada modo con los 38 paquetes reales de las capturas.

## [0.1.0] - 2026-12-16

- Fn+F8 rota los modos del teclado en la MSI Crosshair 17 (MysticLight MS-1563).
- Modos: apagado y color fijo (blanco, rojo, verde, azul) con 5 niveles de brillo.
- Último modo persistente, restaurado al iniciar y al despertar de la suspensión.
- Verificación del descriptor HID antes de enviar.
- Instalador, desinstalador y pruebas sin hardware.
