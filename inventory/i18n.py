# Traducciones de la interfaz (español/inglés).
#
# Se usa el texto en español como clave: si no hay traducción, se muestra
# tal cual. Así no hace falta mantener un catálogo de códigos aparte.

from __future__ import annotations

languages = {"es": "Español", "en": "English"}

_current = "es"

_english = {
    # --- ventana principal: menús y acciones -------------------------
    "Nuevo producto": "New product",
    "Editar": "Edit",
    "Eliminar": "Delete",
    "Actualizar": "Refresh",
    "Importar CSV…": "Import CSV…",
    "Exportar CSV…": "Export CSV…",
    "Crear respaldo": "Create backup",
    "Resumen…": "Summary…",
    "Usuarios…": "Users…",
    "Salir": "Exit",
    "Archivos": "Files",
    "Administración": "Administration",
    "Inventario": "Inventory",
    "Ajustes": "Settings",
    # --- filtros y tabla ---------------------------------------------
    "Buscar:": "Search:",
    "Nombre, categoría o código (Enter)": "Name, category or code (Enter)",
    "Categoría:": "Category:",
    "Stock:": "Stock:",
    "Todos": "All",
    "Todas": "All",
    "Stock bajo": "Low stock",
    "Sin stock": "Out of stock",
    "Stock normal": "Normal stock",
    "Precio:": "Price:",
    "Sin límite": "No limit",
    "Limpiar filtros": "Clear filters",
    "◀ Anterior": "◀ Previous",
    "Siguiente ▶": "Next ▶",
    "Página {page} de {total}  ·  {count} productos": "Page {page} of {total}  ·  {count} products",
    "Usuario: {user} ({role})   ·   Backend: {backend}   ·   Productos: {products}   ·   Unidades: {units}   ·   Valor total: ${value}": "User: {user} ({role})   ·   Backend: {backend}   ·   Products: {products}   ·   Units: {units}   ·   Total value: ${value}",
    "ID": "ID",
    "Nombre": "Name",
    "Categoría": "Category",
    "Precio": "Price",
    "Cantidad": "Quantity",
    "Stock mín.": "Min. stock",
    "Código de barras": "Barcode",
    "Actualizado": "Updated",
    # --- ajustes -----------------------------------------------------
    "Apariencia": "Appearance",
    "Tema de colores:": "Color theme:",
    "Filas por página:": "Rows per page:",
    "Idioma:": "Language:",
    "Salida": "Exit",
    "Pedir confirmación antes de salir": "Ask for confirmation before exiting",
    "Hacer un respaldo de la base al salir": "Back up the database on exit",
    "Salir de la aplicación": "Exit the application",
    "Stock86 {version}  ·  Backend: {backend}  ·  Base: {database}": "Stock86 {version}  ·  Backend: {backend}  ·  Database: {database}",
    "Tema aplicado: {name}": "Theme applied: {name}",
    "Estos ajustes se guardan en tu cuenta.": "These settings are saved to your account.",
    "Columnas": "Columns",
    "Deja al menos una columna visible.": "Leave at least one column visible.",
    "Desarrollado por {name} · Estudiante de programación": "Developed by {name} · Programming student",
    "Configuración": "Configuration",
    "No se pudo guardar config.ini:\n{error}": "Could not save config.ini:\n{error}",
    # --- nombres de temas y vista previa -----------------------------
    "Claro": "Light",
    "Claro · azul": "Light · blue",
    "Claro · verde": "Light · green",
    "Oscuro": "Dark",
    "Oscuro · azul": "Dark · blue",
    "Oscuro · violeta": "Dark · violet",
    "Alto contraste": "High contrast",
    "Texto principal": "Primary text",
    "Texto suave": "Muted text",
    "Acento": "Accent",
    # --- mensajes de la ventana principal ----------------------------
    "Sin selección": "No selection",
    "Selecciona un producto de la tabla.": "Select a product from the table.",
    "Código duplicado": "Duplicate barcode",
    "No encontrado": "Not found",
    "Otro usuario eliminó este producto.": "Another user deleted this product.",
    "No se pudo actualizar": "Could not update",
    "¿Eliminar el producto {name}?": "Delete product {name}?",
    "Exportar inventario": "Export inventory",
    "Se exportarán a CSV los productos que cumplen los filtros actuales.\n¿Continuar?": "The products matching the current filters will be exported to CSV.\nContinue?",
    "Exportado": "Exported",
    "Se exportaron {count} productos a:\n{path}": "{count} products exported to:\n{path}",
    "Importar productos": "Import products",
    "Los productos del CSV se agregarán como registros nuevos y esta acción no se puede deshacer.\n¿Continuar?": "The CSV products will be added as new records and this cannot be undone.\nContinue?",
    "Importar productos desde CSV": "Import products from CSV",
    "Importación terminada": "Import finished",
    "Importados: {count}": "Imported: {count}",
    "Con error: {count}": "With errors: {count}",
    "Respaldo": "Backup",
    "El respaldo desde la aplicación solo aplica a SQLite.\nPara PostgreSQL usa pg_dump en el servidor.": "In-app backup only applies to SQLite.\nFor PostgreSQL use pg_dump on the server.",
    "Respaldo creado:\n{path}": "Backup created:\n{path}",
    "¿Cerrar la aplicación?": "Close the application?",
    # --- inicio de sesión -------------------------------------------
    "Iniciar sesión": "Sign in",
    "Inventario del almacén": "Warehouse inventory",
    "Usuario": "Username",
    "Contraseña": "Password",
    "Entrar": "Sign in",
    "Cancelar": "Cancel",
    "Faltan datos": "Missing data",
    "Escribe tu usuario y contraseña.": "Enter your username and password.",
    "Acceso denegado": "Access denied",
    "Usuario o contraseña incorrectos, o la cuenta está desactivada.": "Wrong username or password, or the account is disabled.",
    "Crea la cuenta de administrador para empezar.": "Create the administrator account to get started.",
    "Crear administrador": "Create administrator",
    "Repetir contraseña": "Repeat password",
    "Las contraseñas no coinciden.": "The passwords do not match.",
    "Crear cuenta": "Create account",
    "Las cuentas nuevas entran como operador; un administrador puede cambiar el rol después.": "New accounts start as operator; an administrator can change the role later.",
    "No se pudo crear la cuenta": "Could not create the account",
    # --- alta/edición de producto ------------------------------------
    "Editar producto": "Edit product",
    "Nombre *": "Name *",
    "Precio *": "Price *",
    "Cantidad *": "Quantity *",
    "Stock mínimo": "Minimum stock",
    "Guardar": "Save",
    "El nombre es obligatorio.": "Name is required.",
    # --- usuarios ----------------------------------------------------
    "Gestión de usuarios": "User management",
    "Rol": "Role",
    "Activo": "Active",
    "Usuario:": "Username:",
    "Contraseña:": "Password:",
    "Rol:": "Role:",
    "Crear": "Create",
    "Activar / desactivar": "Enable / disable",
    "Cambiar contraseña": "Change password",
    "Cerrar": "Close",
    "Selecciona un usuario de la lista.": "Select a user from the list.",
    "No se pudo crear": "Could not create",
    "No permitido": "Not allowed",
    "No puedes desactivar tu propio usuario.": "You cannot disable your own user.",
    "Nueva contraseña para {user}:": "New password for {user}:",
    "No se pudo cambiar": "Could not change",
    "Listo": "Done",
    "Contraseña actualizada.": "Password updated.",
    "Cada usuario tiene su propio inventario y sus preferencias.": "Each user has their own inventory and preferences.",
    "Cambiar rol": "Change role",
    "Nuevo rol para {user}:": "New role for {user}:",
    "No puedes cambiar tu propio rol.": "You cannot change your own role.",
    "Rol actualizado.": "Role updated.",
    "Sí": "Yes",
    "No": "No",
    # --- resumen -----------------------------------------------------
    "Todavía no hay datos": "No data yet",
    "Resumen del inventario": "Inventory summary",
    "Productos": "Products",
    "Unidades": "Units",
    "Valor total": "Total value",
    "Valor por categoría": "Value by category",
    "Productos con stock bajo": "Low stock products",
    "Producto": "Product",
    # --- inicio de la aplicación ------------------------------------
    "Error": "Error",
    "No se pudo iniciar la aplicación:\n{error}": "The application could not start:\n{error}",
    # --- capa de datos -----------------------------------------------
    "Ya existe un producto con ese código de barras.": "A product with that barcode already exists.",
    "El producto #{id} ya no existe.": "Product #{id} no longer exists.",
    "El nombre de usuario no puede estar vacío.": "The username cannot be empty.",
    "La contraseña debe tener al menos {count} caracteres.": "The password must be at least {count} characters long.",
    "Rol inválido (usa 'admin' u 'operador').": "Invalid role (use 'admin' or 'operador').",
    "El usuario {name} ya existe.": "User {name} already exists.",
    "El usuario {name} no existe.": "User {name} does not exist.",
    "El usuario indicado no existe.": "The indicated user does not exist.",
    "Ya hay usuarios registrados. Inicia sesión o crea una cuenta.": "There are already registered users. Sign in or create an account.",
    "No se pudo iniciar sesión con la cuenta nueva.": "Could not sign in with the new account.",
    "falta el nombre": "missing name",
    "Línea {line}: {error}": "Line {line}: {error}",
    "Backend desconocido en config.ini: {backend} (usa 'sqlite' o 'postgres')": "Unknown backend in config.ini: {backend} (use 'sqlite' or 'postgres')",
}


def setLanguage(code: str) -> None:
    # Cambia el idioma global; ignora códigos desconocidos.
    global _current
    _current = code if code in languages else "es"


# Devuelve el código del idioma activo.
def currentLanguage() -> str:
    return _current


def tr(text: str) -> str:
    # Traduce un texto de la interfaz; si no hay traducción, lo deja igual.
    if _current == "en":
        return _english.get(text, text)
    return text
