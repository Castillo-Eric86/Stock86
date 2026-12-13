# Política de seguridad

Mantenido por **Castillo-Eric86**.

## Versiones soportadas

Se corrigen problemas de seguridad en la última versión publicada del
inventario.

## Cómo reportar una vulnerabilidad

- Abrí un issue privado de seguridad en GitHub (*Security → Report a
  vulnerability*) si el repositorio tiene esa opción habilitada.
- Si no está disponible, abrí un issue normal **sin detalles explotables** y
  pedí un canal privado para coordinar.
- Incluí: versión, sistema operativo, pasos para reproducir, impacto esperado
  y, si podés, una prueba de concepto mínima.

## Alcance

Casos típicos que se agradecen:

- Inyección de SQL (aunque todas las consultas usan parámetros).
- Manipulación de contraseñas, sesiones o permisos de usuario.
- Inyección de fórmulas a través de CSV importado/exportado.
- Fallos al manejar archivos CSV o bases malformadas.
- Fugas de datos en logs, respaldos o mensajes de error.

## Lo que no debés subir

`data.db`, `backups/`, `config.ini`, `.env` y cualquier CSV con datos reales ya
están en `.gitignore`. Si encontrás alguno de estos archivos en el repositorio
público, reportalo como un problema de seguridad.

## Tiempos de respuesta

Este es un proyecto pequeño: se intentará confirmar el reporte y avisar los
próximos pasos lo antes posible, sin plazos formales garantizados.
