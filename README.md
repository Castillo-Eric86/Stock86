# Stock86

Inventario de escritorio para almacenes, supermercados y comercios. Podés buscar un producto por código de barras, ver qué hace falta reponer y consultar cuánto vale el stock de cada categoría.

**Versión del código 0.3.1** · Python 3.10+ · PySide6 · SQLite / PostgreSQL

[Descargas](https://github.com/Castillo-Eric86/Stock86/releases) · [Capturas](#capturas) · [Instalación](#instalación) · [Actualizar desde 0.2](#actualizar-desde-02) · [Pruebas](#pruebas)

![Stock86 en modo oscuro con los totales del inventario y el estado de cada producto](docs/capturas/inventario.png)

## Capturas

Las capturas muestran la aplicación real con cuentas ficticias y un inventario de 18 productos. Hacé clic en una imagen para ampliarla.

### Qué hace falta reponer

**Resumen** muestra el valor por categoría y ordena los productos para reponer por cantidad, empezando por los agotados. Los totales incluyen todo el inventario. El gráfico muestra hasta 12 categorías y la lista, hasta 100 productos.

![Resumen del inventario con el valor por categoría y cuatro productos para reponer](docs/capturas/resumen.png)

### Búsqueda y filtros

Buscá por nombre, categoría o código y presioná **Enter**. Podés combinar la búsqueda con un rango de precios y el estado del stock. En este ejemplo, el filtro muestra los tres artículos que todavía tienen unidades y llegaron al mínimo. El producto agotado aparece en **Sin stock**.

![Tema claro con el filtro Stock bajo aplicado](docs/capturas/filtros.png)

### Productos y usuarios

| Editar un producto | Administrar cuentas |
| --- | --- |
| [![Formulario de edición con precio, cantidad, mínimo y código de barras](docs/capturas/producto.png)](docs/capturas/producto.png) | [![Panel de administración con roles y cuentas activas e inactivas](docs/capturas/usuarios.png)](docs/capturas/usuarios.png) |
| Doble clic en una fila para cambiar el precio, la cantidad o el mínimo. | Un administrador puede crear cuentas, cambiar roles, restablecer contraseñas y desactivar usuarios. |

### Registro y recuperación en esta PC

| Crear la primera cuenta | Recuperar una cuenta local |
| --- | --- |
| [![Registro con confirmación de usuario y contraseña y pregunta opcional](docs/capturas/registro.png)](docs/capturas/registro.png) | [![Selección de una cuenta y su pregunta para cambiar la contraseña](docs/capturas/recuperacion.png)](docs/capturas/recuperacion.png) |

## Instalación

Podés descargar un ejecutable de [GitHub Releases](https://github.com/Castillo-Eric86/Stock86/releases). Las versiones y plataformas disponibles dependen de cada publicación. Para probar el código de este repositorio, abrí una terminal en la carpeta que contiene `main.py` y seguí los pasos de tu sistema.

### Linux Mint, Ubuntu y Debian

```bash
sudo apt install python3 python3-venv python3-pip libxcb-cursor0 libxkbcommon-x11-0 libegl1 libgl1
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

<details>
<summary>Windows 10 y 11 · PowerShell</summary>

Instalá [Python](https://www.python.org/downloads/windows/) con el lanzador `py`.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Para Windows 7 y 8 hay una [versión reducida en Tkinter](legacy/) sin cuentas ni respaldos automáticos. Usala en una carpeta separada.

</details>

<details>
<summary>macOS</summary>

Con Python instalado, ejecutá lo siguiente en Terminal.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

</details>

## Primeros pasos

1. Creá la primera cuenta de administrador. Escribí el usuario dos veces y después la contraseña dos veces. Cada par debe coincidir. Las claves nuevas admiten **hasta 8 caracteres** y no pueden quedar en blanco. Las claves anteriores más largas siguen funcionando al ingresar.
2. Elegí **Nuevo producto** o usá **Ctrl+N**. El código de barras es opcional y debe ser único dentro de tu inventario.
3. Probá **Ctrl+E** para editar y **F5** para actualizar la tabla, los totales y las categorías.
4. En **Ajustes** podés elegir entre siete temas, español o inglés y la cantidad de filas por página. En **Columnas** elegís los datos visibles.

### Cuentas y equipos

**Cada cuenta tiene su propio inventario**, incluso si varias computadoras usan la misma base. Para sumar una cuenta, entrá en **Administración → Usuarios**. El registro desde la pantalla de inicio está desactivado por defecto. Si necesitás que cualquiera con acceso a la app pueda crear su propia cuenta de operador, configurá `allow_registration = true` en la sección `[security]` de `config.ini`.

- **En una PC**, SQLite funciona sin configuración. Por defecto, `data.db`, `config.ini` y `backups/` se buscan en la carpeta desde la que ejecutás Stock86.
- **En varias PC**, copiá [config.example.ini](config.example.ini) como `config.ini` en cada equipo y configurá `backend = postgres` y los campos `pg_*`. La plantilla usa [verificación del certificado y del nombre del servidor](https://www.postgresql.org/docs/current/libpq-ssl.html) con `verify-full`. Configurá el certificado raíz del servidor en cada cliente. Si dejás la contraseña vacía podés usar el archivo de contraseñas de PostgreSQL.

El control de cuentas funciona dentro de Stock86. Protegé el acceso del sistema operativo a la base, a sus copias y a la configuración. Quien tiene acceso directo al archivo SQLite o a las credenciales compartidas de PostgreSQL puede acceder a datos de otras cuentas.

### Olvidé mi contraseña

En SQLite podés elegir una **pregunta misteriosa** al registrarte o desde **Ajustes → Pregunta misteriosa**. Para cambiarla o quitarla desde Ajustes se pide tu contraseña actual. Elegí una respuesta privada, difícil de adivinar y distinta de tu clave.

1. En el inicio de sesión, elegí **Olvidé mi contraseña** y seleccioná tu usuario. La lista muestra los nombres de las cuentas activas de la base local.
2. Respondé la pregunta. Se ignoran las diferencias de mayúsculas y los espacios de más. Los acentos sí cuentan.
3. Escribí dos veces la nueva contraseña y elegí **Restablecer contraseña**. Volvé a ingresar con esa clave. Tu inventario se conserva.

Después de cinco respuestas incorrectas, la recuperación de esa cuenta se pausa cinco minutos. Podés seguir ingresando con tu contraseña habitual. Si no configuraste una pregunta o usás PostgreSQL, pedile a un administrador que cambie tu clave desde **Administración → Usuarios**. Si sos el único administrador, configurá tu pregunta antes de necesitarla.

Las claves cortas y las respuestas fáciles de averiguar ofrecen protección limitada en equipos compartidos. Las guías de OWASP explican los riesgos de [limitar la longitud de las claves](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#implement-proper-password-strength-controls) y de [depender de una sola pregunta de recuperación](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html#security-questions).

### Importar y exportar CSV

Desde **Archivos** podés importar un CSV en UTF-8 con encabezados en español o inglés y separador de punto y coma o coma. Por ejemplo, guardá estas líneas en un archivo `ejemplo.csv`.

```csv
nombre;categoria;precio;cantidad;stock_minimo;codigo_barras
Café molido 250 g;Infusiones;6450,00;18;6;8600000000001
Leche entera 1 L;Lácteos;1420,00;4;8;8600000000002
```

La importación agrega productos nuevos. Si encuentra códigos repetidos o cantidades inválidas, informa las líneas con error. La exportación incluye todas las páginas que cumplen los filtros actuales. Al abrir el CSV en una planilla, importá los códigos de barras como texto para conservar los ceros iniciales.

## Actualizar desde 0.2

> [!IMPORTANT]
> **Hacé un respaldo antes de abrir la nueva versión y actualizá todos los equipos que compartan una base.** Las contraseñas existentes siguen funcionando en 0.3.1. Al iniciar sesión, Stock86 actualiza automáticamente su formato de almacenamiento. La versión 0.2 no puede validar las contraseñas ya actualizadas.

1. En SQLite usá **Archivos → Crear respaldo** en la versión anterior. En PostgreSQL hacé una copia en el servidor con `pg_dump`. Guardá otra copia fuera del equipo y comprobá que puedas restaurarla.
2. Cerrá todas las instancias. Conservá tu `config.ini` y tu base. Verificá las rutas antes de iniciar el código nuevo. Si aparece **Crear administrador** en una instalación con cuentas, cerrá la aplicación y revisá que esté usando la base correcta.
3. Iniciá sesión y comprobá los totales. En SQLite, configurá tu pregunta desde **Ajustes**. Si personalizaste las columnas en la versión anterior, podés activar **Estado** desde **Columnas**.

Los respaldos automáticos de SQLite están activados por defecto al salir. Se conservan los últimos 10 en `backups/`. Incluyen **todas las cuentas** y sus inventarios. Un CSV exportado solo contiene productos.

## Pruebas

Con las dependencias instaladas, ejecutá estos comandos desde la raíz del repositorio. El segundo vuelve a generar las imágenes del README con una base temporal y datos ficticios.

```bash
.venv/bin/python -m unittest discover -v
.venv/bin/python -m scripts.capturas
```

En Windows usá `.\.venv\Scripts\python.exe`. Las pruebas de Qt se ejecutan sin abrir ventanas en el escritorio. La [prueba de PostgreSQL](tests/test_postgres.py) se omite salvo que definas `STOCK86_TEST_PG` con el nombre de una base de pruebas y `PGUSER` con un usuario que pueda crear esquemas. También admite `PGHOST` y `PGPORT`. Usá una base de pruebas dedicada.

## Licencia

Este es mi proyecto de aprendizaje en Python. Podés usarlo en tu comercio, modificarlo y compartirlo gratis según los términos de la [licencia MIT con Commons Clause](LICENSE).

Hecho por **Castillo-Eric86**.
