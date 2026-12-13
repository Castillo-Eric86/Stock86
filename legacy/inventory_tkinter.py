# Inventario legacy (Tkinter) para Windows 7/8.
#
# Versión simplificada y sin login, pensada para PCs muy viejas.
# Corre con Python 3.8, el último que soporta Windows 7.
#
# Uso:
#     python inventory_tkinter.py

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

# Archivo donde se guardan los productos.
databaseFile = "data.db"


# Abre una conexión corta a la base.
def connect():
    return sqlite3.connect(databaseFile)


# Crea la tabla de productos si todavía no existe.
def initDb():
    with connect() as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS inventory ("
            "itemId INTEGER PRIMARY KEY, "
            "itemName TEXT NOT NULL, "
            "itemPrice REAL NOT NULL, "
            "itemQuantity INTEGER NOT NULL)"
        )


# Devuelve todos los productos, del más nuevo al más viejo.
def loadItems():
    with connect() as connection:
        return connection.execute(
            "SELECT itemId, itemName, itemPrice, itemQuantity "
            "FROM inventory ORDER BY itemId DESC"
        ).fetchall()


# Inserta un producto nuevo.
def addItem(itemId, name, price, quantity):
    with connect() as connection:
        connection.execute(
            "INSERT INTO inventory (itemId, itemName, itemPrice, itemQuantity) "
            "VALUES (?, ?, ?, ?)",
            (itemId, name, price, quantity),
        )


# Actualiza un producto existente por su id.
def updateItem(itemId, name, price, quantity):
    with connect() as connection:
        connection.execute(
            "UPDATE inventory SET itemName = ?, itemPrice = ?, itemQuantity = ? "
            "WHERE itemId = ?",
            (name, price, quantity, itemId),
        )


# Borra un producto por su id.
def deleteItem(itemId):
    with connect() as connection:
        connection.execute("DELETE FROM inventory WHERE itemId = ?", (itemId,))


# Ventana única con formulario, botones y lista de productos.
class LegacyInventory:
    # Guarda la ventana y arma todos los controles.
    def __init__(self, root):
        self.root = root
        self.root.title("Inventario legacy")
        try:
            self.root.state("zoomed")  # Solo funciona en Windows.
        except tk.TclError:
            pass

        frame = ttk.Frame(root, padding=10)
        frame.pack(fill="both", expand=True)

        self.idEntry = self._field(frame, 0, "ID")
        self.nameEntry = self._field(frame, 1, "Nombre")
        self.priceEntry = self._field(frame, 2, "Precio")
        self.quantityEntry = self._field(frame, 3, "Cantidad")

        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
        for text, command in (
            ("Agregar", self.add),
            ("Modificar", self.modify),
            ("Eliminar", self.remove),
            ("Calcular total", self.total),
        ):
            ttk.Button(buttons, text=text, command=command).pack(side="left", padx=2)

        self.tree = ttk.Treeview(
            frame, columns=("id", "name", "price", "quantity"), show="headings"
        )
        for key, title, width in (
            ("id", "ID", 60),
            ("name", "Nombre", 220),
            ("price", "Precio", 100),
            ("quantity", "Cantidad", 100),
        ):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width)
        self.tree.grid(row=5, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
        frame.rowconfigure(5, weight=1)
        frame.columnconfigure(1, weight=1)

        self.reload()

    # Crea una etiqueta y su campo de texto en la fila indicada.
    def _field(self, parent, row, label):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=2)
        entry = ttk.Entry(parent, width=32)
        entry.grid(row=row, column=1, sticky="ew", pady=2)
        return entry

    # Valida el formulario y devuelve (id, nombre, precio, cantidad).
    def _readForm(self):
        itemId = int(self.idEntry.get())
        name = self.nameEntry.get().strip()
        if not name:
            raise ValueError("El nombre no puede estar vacío.")
        price = float(self.priceEntry.get())
        quantity = int(self.quantityEntry.get())
        if price < 0 or quantity < 0:
            raise ValueError("Precio y cantidad deben ser positivos.")
        return itemId, name, price, quantity

    # Limpia los cuatro campos del formulario.
    def _clear(self):
        for entry in (
            self.idEntry,
            self.nameEntry,
            self.priceEntry,
            self.quantityEntry,
        ):
            entry.delete(0, tk.END)

    # Vuelve a dibujar la lista con lo que hay en la base.
    def reload(self):
        self.tree.delete(*self.tree.get_children())
        for row in loadItems():
            self.tree.insert("", "end", values=row)

    # Agrega el producto cargado en el formulario.
    def add(self):
        try:
            addItem(*self._readForm())
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Error", str(error))
            return
        self._clear()
        self.reload()

    # Modifica el producto con el id cargado.
    def modify(self):
        try:
            updateItem(*self._readForm())
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Error", str(error))
            return
        self._clear()
        self.reload()

    # Borra el producto seleccionado en la lista.
    def remove(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Aviso", "Seleccioná un producto de la lista.")
            return
        itemId = self.tree.item(selection[0])["values"][0]
        deleteItem(int(itemId))
        self.reload()

    # Muestra el valor total del inventario.
    def total(self):
        totalValue = sum(price * quantity for _, _, price, quantity in loadItems())
        messagebox.showinfo("Total", f"Valor total: ${totalValue:.2f}")


# Arranca la aplicación.
def main():
    initDb()
    root = tk.Tk()
    LegacyInventory(root)
    root.mainloop()


if __name__ == "__main__":
    main()
