"""Estilos y controles comunes de la interfaz."""
import tkinter as tk
from tkinter import ttk
from decimal import Decimal, InvalidOperation
from .modelos import Alcance
from typing import Any, Callable

class Tema:
    FONDO = "#f2f5fa"
    PAPEL = "#ffffff"
    TEXTO = "#152344"
    TENUE = "#4e607b"
    BORDE = "#dfe7ee"
    LATERAL = "#152344"
    VERDE = "#124c99"
    VERDE_CLARO = "#e6f5ef"
    ROJO = "#b64848"

    @classmethod
    def aplicar(cls, raiz: tk.Tk) -> None:
        raiz.configure(bg=cls.FONDO)
        raiz.option_add("*Font", ("Times New Roman", 11))
        estilo = ttk.Style(raiz)
        estilo.theme_use("clam")
        estilo.configure(".", font=("Times New Roman", 11))
        estilo.configure("TFrame", background=cls.FONDO)
        estilo.configure("TLabel", background=cls.FONDO, foreground=cls.TEXTO)
        estilo.configure("TEntry", padding=6, fieldbackground=cls.PAPEL, bordercolor=cls.BORDE)
        estilo.configure("TCombobox", padding=6, fieldbackground=cls.PAPEL, bordercolor=cls.BORDE)
        estilo.map("TCombobox", fieldbackground=[("readonly", cls.PAPEL)], selectbackground=[("readonly", cls.PAPEL)],
                   selectforeground=[("readonly", cls.TEXTO)])
        estilo.configure("Treeview", background=cls.PAPEL, fieldbackground=cls.PAPEL, foreground=cls.TEXTO,
                         rowheight=42, borderwidth=0, font=("Times New Roman", 11))
        estilo.configure("Treeview.Heading", background="#e1ebf8", foreground=cls.TENUE,
                         padding=(5, 11), font=("Times New Roman", 9, "bold"), relief="flat")
        estilo.map("Treeview", background=[("selected", "#ddeaff")], foreground=[("selected", cls.TEXTO)])
        estilo.map("Treeview.Heading", background=[("active", "#dfe9ef")])
        estilo.configure("Vertical.TScrollbar", background="#ccd8e2", troughcolor=cls.FONDO, borderwidth=0)


class Componentes:
    @staticmethod
    def texto(padre: tk.Misc, texto: str = "", tamano: int = 10, color: str = Tema.TEXTO,
              fondo: str | None = None, negrita: bool = False, **opciones: Any) -> tk.Label:
        return tk.Label(padre, text=texto, font=("Times New Roman", tamano, "bold" if negrita else "normal"),
                        fg=color, bg=fondo or padre.cget("bg"), **opciones)

    @staticmethod
    def boton(padre: tk.Misc, texto: str, comando: Callable[[], Any], primario: bool = False,
              peligro: bool = False, **opciones: Any) -> tk.Button:
        fondo = Tema.ROJO if peligro else Tema.VERDE if primario else "#e6edfb"
        color = "white" if primario or peligro else Tema.TEXTO
        boton = tk.Button(padre, text=texto, command=comando, bg=fondo, fg=color, relief="flat",
                          activebackground="#126e66" if primario else "#d9e4ed", activeforeground=color,
                          padx=13, pady=9, cursor="hand2", bd=0, font=("Times New Roman", 11, "bold"), **opciones)
        boton.bind("<Enter>", lambda e: boton.configure(bg="#983838" if peligro else "#104798" if primario else "#d3e1fa"))
        boton.bind("<Leave>", lambda e: boton.configure(bg=fondo))
        return boton

    @staticmethod
    def dinero(valor: Decimal | int) -> str:
        return f"S/ {valor:,.2f}".replace(",", " ").replace(".", ",")

    @staticmethod
    def tarjeta(padre: tk.Misc, titulo: str, valor: str, detalle: str, color: str = Tema.VERDE) -> tk.Frame:
        marco = tk.Frame(padre, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        tk.Frame(marco, height=3, bg=color).pack(fill="x")
        Componentes.texto(marco, titulo.upper(), 9, Tema.TENUE, negrita=True).pack(anchor="w", padx=20, pady=(17, 6))
        Componentes.texto(marco, valor, 22, color, negrita=True).pack(anchor="w", padx=20)
        Componentes.texto(marco, detalle, 9, Tema.TENUE).pack(anchor="w", padx=20, pady=(5, 18))
        return marco


class Tabla(tk.Frame):
    """Tabla reutilizable con desplazamiento y ordenación por encabezados."""

    def __init__(self, padre: tk.Misc, columnas: tuple[tuple[str, str, int], ...], alto: int = 4) -> None:
        super().__init__(padre, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        self.arbol = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings", height=alto, selectmode="browse")
        self.arbol.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.arbol.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.arbol.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.arbol.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self._orden: dict[str, bool] = {}
        for clave, etiqueta, ancho in columnas:
            self.arbol.heading(clave, text=etiqueta, command=lambda c=clave: self.ordenar(c))
            self.arbol.column(clave, width=ancho, minwidth=75, anchor="e" if clave in {"bruto", "neto", "descuento", "antes", "despues", "cambio"} else "center" if clave == "tasa" else "w", stretch=True)
        self.arbol.tag_configure("par", background="#f3f7fc")

    def cargar(self, filas: list[tuple[str, tuple[Any, ...]]]) -> None:
        self.arbol.delete(*self.arbol.get_children())
        for indice, (identificador, valores) in enumerate(filas):
            self.arbol.insert("", "end", iid=identificador, values=valores, tags=("par",) if indice % 2 else ())

    def seleccion(self) -> str:
        seleccion = self.arbol.selection()
        if not seleccion:
            raise ValueError("Selecciona primero una fila de la tabla.")
        return seleccion[0]

    def ordenar(self, columna: str) -> None:
        def clave(identificador: str) -> tuple[int, Any]:
            valor = self.arbol.set(identificador, columna)
            try:
                return 0, Decimal(valor.replace("S/", "").replace(" ", "").replace(",", ".") if "S/" in valor else valor.replace(",", ""))
            except (ValueError, InvalidOperation):
                return 1, valor.casefold()

        inverso = self._orden.get(columna, False)
        for indice, identificador in enumerate(sorted(self.arbol.get_children(), key=clave, reverse=inverso)):
            self.arbol.move(identificador, "", indice)
            self.arbol.item(identificador, tags=("par",) if indice % 2 else ())
        for clave in self.arbol["columns"]:
            actual = self.arbol.heading(clave, "text").rstrip(" ↑↓")
            sentido = (" ↓" if inverso else " ↑") if clave == columna else ""
            self.arbol.heading(clave, text=actual + sentido)
        self._orden[columna] = not inverso



class SelectorArea(ttk.Combobox):
    """La posición identifica el destino. Las etiquetas nunca se usan como claves SQL."""

    def __init__(self, padre, empresa, variable, texto="Toda la empresa", **kwargs):
        self.destinos = [Alcance.GLOBAL] + [d.nombre for d in empresa.departamentos()]
        etiquetas = [texto] + [f"Área · {nombre}" for nombre in self.destinos[1:]]
        super().__init__(padre, textvariable=variable, values=etiquetas, state="readonly", **kwargs)
        self.current(0)

    def destino(self):
        indice = self.current()
        if indice < 0:
            raise ValueError("Vuelve a seleccionar el departamento.")
        return self.destinos[indice]
