# Versión legacy (Windows 7/8)

Esta es una versión reducida de Stock86 en Tkinter, pensada para computadoras
muy viejas que no pueden correr la interfaz moderna (Qt 6).

## Qué incluye

- Alta, modificación y eliminación de productos.
- Lista de productos y cálculo del valor total del inventario.
- Los datos se guardan en `data.db`, en la misma carpeta.

## Qué no incluye

- Login, usuarios ni modo multiusuario.
- Temas, cambio de idioma, respaldos automáticos o importación/exportación CSV.

## Requisitos

- Windows 7/8 con **Python 3.8** (el último que soporta Windows 7).
- En Windows XP no funciona: el último Python compatible es 3.4.

## Ejecutar

```bash
python inventory_tkinter.py
```
