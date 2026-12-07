"""Interfaz de escritorio Tkinter: vistas y diálogos orientados a objetos."""

from collections import Counter
import logging
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any, Callable
import webbrowser

from .aplicacion import ServicioEmpleados
from .modelos import Empleado
from .planillas import ExportadorPlanilla, Planilla, Reloj


class Tema:
    FONDO = "#f3f6fa"
    PAPEL = "#ffffff"
    TEXTO = "#173042"
    TENUE = "#6a7e90"
    BORDE = "#dfe7ee"
    LATERAL = "#102d3a"
    VERDE = "#078578"
    VERDE_CLARO = "#e6f5ef"
    ROJO = "#b64848"

    @classmethod
    def aplicar(cls, raiz: tk.Tk) -> None:
        raiz.configure(bg=cls.FONDO)
        raiz.option_add("*Font", ("Segoe UI", 10))
        estilo = ttk.Style(raiz)
        estilo.theme_use("clam")
        estilo.configure("TFrame", background=cls.FONDO)
        estilo.configure("TLabel", background=cls.FONDO, foreground=cls.TEXTO)
        estilo.configure("TEntry", padding=9, fieldbackground=cls.PAPEL, bordercolor=cls.BORDE)
        estilo.configure("TCombobox", padding=8, fieldbackground=cls.PAPEL, bordercolor=cls.BORDE)
        estilo.map("TCombobox", fieldbackground=[("readonly", cls.PAPEL)], selectbackground=[("readonly", cls.PAPEL)],
                   selectforeground=[("readonly", cls.TEXTO)])
        estilo.configure("Treeview", background=cls.PAPEL, fieldbackground=cls.PAPEL, foreground=cls.TEXTO,
                         rowheight=40, borderwidth=0, font=("Segoe UI", 10))
        estilo.configure("Treeview.Heading", background="#eaf0f5", foreground=cls.TENUE,
                         padding=(10, 12), font=("Segoe UI", 9, "bold"), relief="flat")
        estilo.map("Treeview", background=[("selected", "#d9eee9")], foreground=[("selected", cls.TEXTO)])
        estilo.map("Treeview.Heading", background=[("active", "#dfe9ef")])
        estilo.configure("Vertical.TScrollbar", background="#ccd8e2", troughcolor=cls.FONDO, borderwidth=0)


class Componentes:
    @staticmethod
    def texto(padre: tk.Misc, texto: str = "", tamano: int = 10, color: str = Tema.TEXTO,
              fondo: str | None = None, negrita: bool = False, **opciones: Any) -> tk.Label:
        return tk.Label(padre, text=texto, font=("Segoe UI", tamano, "bold" if negrita else "normal"),
                        fg=color, bg=fondo or padre.cget("bg"), **opciones)

    @staticmethod
    def boton(padre: tk.Misc, texto: str, comando: Callable[[], Any], primario: bool = False,
              peligro: bool = False, **opciones: Any) -> tk.Button:
        fondo = Tema.ROJO if peligro else Tema.VERDE if primario else "#e8eef4"
        color = "white" if primario or peligro else Tema.TEXTO
        boton = tk.Button(padre, text=texto, command=comando, bg=fondo, fg=color, relief="flat",
                          activebackground="#126e66" if primario else "#d9e4ed", activeforeground=color,
                          padx=16, pady=10, cursor="hand2", bd=0, font=("Segoe UI", 10, "bold"), **opciones)
        return boton

    @staticmethod
    def dinero(valor: float) -> str:
        return f"S/ {valor:,.2f}"

    @staticmethod
    def tarjeta(padre: tk.Misc, titulo: str, valor: str, detalle: str, color: str = Tema.VERDE) -> tk.Frame:
        marco = tk.Frame(padre, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        Componentes.texto(marco, titulo.upper(), 9, Tema.TENUE, negrita=True).pack(anchor="w", padx=20, pady=(17, 6))
        Componentes.texto(marco, valor, 25, color, negrita=True).pack(anchor="w", padx=20)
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
            self.arbol.column(clave, width=ancho, minwidth=75, anchor="w", stretch=True)
        self.arbol.tag_configure("par", background="#f7fafc")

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
                return 0, float(valor.replace("S/", "").replace(",", "").strip())
            except ValueError:
                return 1, valor.casefold()

        inverso = self._orden.get(columna, False)
        for indice, identificador in enumerate(sorted(self.arbol.get_children(), key=clave, reverse=inverso)):
            self.arbol.move(identificador, "", indice)
        self._orden[columna] = not inverso


class Vista(tk.Frame):
    titulo = ""
    subtitulo = ""

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app.contenido, bg=Tema.FONDO)
        self.app = app
        self.servicio = app.servicio

    def barra(self) -> tk.Frame:
        barra = tk.Frame(self, bg=Tema.FONDO)
        barra.pack(fill="x", pady=(0, 18))
        return barra

    def ejecutar(self, operacion: Callable[[], Any], mensaje: str = "Cambios guardados.") -> None:
        self.app.ejecutar(operacion, mensaje)


class VistaResumen(Vista):
    titulo = "Todo tu equipo, en un lugar"
    subtitulo = "Una vista clara de las personas y remuneraciones de tu empresa."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        barra = self.barra()
        Componentes.texto(barra, f"PANORAMA GENERAL  /  {Reloj.periodo()}", 9, Tema.TENUE, negrita=True).pack(side="left")
        Componentes.boton(barra, "+ Registrar empleado", lambda: DialogoEmpleado(app), True).pack(side="right")
        empresa = self.servicio.empresa
        planilla = self.servicio.planilla(Reloj.periodo())
        tarjetas = tk.Frame(self, bg=Tema.FONDO)
        tarjetas.pack(fill="x")
        datos = (
            ("Trabajadores", str(len(empresa.todos())), "Cuatro modalidades disponibles", Tema.TEXTO),
            ("Planilla neta estimada", Componentes.dinero(planilla.total), "Con los parámetros actuales", Tema.VERDE),
            ("Departamentos", str(len(empresa.departamentos())), "Áreas de tu organización", Tema.TEXTO),
        )
        for indice, datos_tarjeta in enumerate(datos):
            tarjetas.columnconfigure(indice, weight=1, uniform="tarjetas")
            Componentes.tarjeta(tarjetas, *datos_tarjeta).grid(row=0, column=indice, sticky="nsew", padx=(0, 14 if indice < 2 else 0))
        paneles = tk.Frame(self, bg=Tema.FONDO)
        paneles.pack(fill="both", expand=True, pady=20)
        paneles.columnconfigure(0, weight=3)
        paneles.columnconfigure(1, weight=2)
        paneles.rowconfigure(0, weight=1)
        izquierdo = tk.Frame(paneles, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        izquierdo.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        Componentes.texto(izquierdo, "Distribución del equipo", 14, negrita=True).pack(anchor="w", padx=22, pady=(20, 4))
        Componentes.texto(izquierdo, "Trabajadores por modalidad de contratación", 10, Tema.TENUE).pack(anchor="w", padx=22)
        conteo = Counter(e.codigo for e in empresa.todos())
        maximo = max(conteo.values(), default=1)
        for clase in self.servicio.catalogo.modalidades():
            fila = tk.Frame(izquierdo, bg=Tema.PAPEL)
            fila.pack(fill="x", padx=22, pady=(18, 0))
            Componentes.texto(fila, clase.etiqueta, 10).pack(side="left")
            Componentes.texto(fila, str(conteo[clase.codigo]), 10, negrita=True).pack(side="right")
            progreso = tk.Canvas(izquierdo, height=9, bg="#edf2f6", highlightthickness=0)
            progreso.pack(fill="x", padx=22, pady=(7, 0))
            proporcion = conteo[clase.codigo] / maximo
            progreso.bind("<Configure>", lambda e, p=progreso, v=proporcion: self._barra(p, v))
        derecho = tk.Frame(paneles, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        derecho.grid(row=0, column=1, sticky="nsew")
        Componentes.texto(derecho, "Tu próxima acción", 14, negrita=True).pack(anchor="w", padx=22, pady=(20, 12))
        accesos = (("Gestionar mi equipo  →", "empleados"), ("Preparar una planilla  →", "planillas"),
                   ("Organizar departamentos  →", "departamentos"), ("Consultar actividad  →", "historial"))
        if not empresa.todos():
            accesos = accesos[:2]
        for texto, destino in accesos:
            Componentes.boton(derecho, texto, lambda d=destino: app.mostrar(d)).pack(fill="x", padx=22, pady=5)
        if not empresa.todos():
            Componentes.boton(derecho, "Cargar datos de ejemplo", lambda: self.ejecutar(self.servicio.cargar_demostracion), True).pack(fill="x", padx=22, pady=(20, 0))

    def _barra(self, canvas: tk.Canvas, proporcion: float) -> None:
        canvas.delete("all")
        canvas.create_rectangle(0, 0, canvas.winfo_width() * proporcion, 10, fill=Tema.VERDE, outline="")


class VistaEmpleados(Vista):
    titulo = "Personas que hacen la diferencia"
    subtitulo = "Registra, consulta y actualiza la información de tu equipo."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        barra = self.barra()
        Componentes.boton(barra, "+ Nuevo empleado", lambda: DialogoEmpleado(app), True).pack(side="left")
        Componentes.boton(barra, "Editar seleccionado", lambda: self.ejecutar(self.editar, "")).pack(side="left", padx=8)
        Componentes.boton(barra, "Aplicar aumento", lambda: self.ejecutar(self.aumento, "")).pack(side="left")
        Componentes.boton(barra, "Eliminar", lambda: self.ejecutar(self.eliminar, ""), peligro=True).pack(side="right")
        filtros = tk.Frame(self, bg=Tema.FONDO)
        filtros.pack(fill="x", pady=(0, 15))
        self.busqueda = tk.StringVar()
        self.area = tk.StringVar(value="Todos los departamentos")
        self.modalidad = tk.StringVar(value="Todas las modalidades")
        buscador = ttk.Entry(filtros, textvariable=self.busqueda, width=29)
        buscador.pack(side="left", fill="x", expand=True, padx=(0, 10))
        areas = ["Todos los departamentos"] + [d.nombre for d in self.servicio.empresa.departamentos()]
        ttk.Combobox(filtros, textvariable=self.area, values=areas, state="readonly", width=25).pack(side="left", padx=(0, 10))
        modalidades = ["Todas las modalidades"] + [c.etiqueta for c in self.servicio.catalogo.modalidades()]
        ttk.Combobox(filtros, textvariable=self.modalidad, values=modalidades, state="readonly", width=21).pack(side="left")
        Componentes.texto(self, "Busca por nombre o DNI · Haz doble clic en una fila para editar.", 9, Tema.TENUE).pack(anchor="w", pady=(0, 10))
        self.tabla = Tabla(self, (("dni", "DNI", 95), ("nombre", "TRABAJADOR", 190), ("area", "DEPARTAMENTO", 140),
                                 ("tipo", "MODALIDAD", 130), ("bruto", "BRUTO", 110), ("neto", "NETO MENSUAL", 130)))
        self.tabla.pack(fill="both", expand=True)
        self.tabla.arbol.bind("<Double-1>", lambda e: self.ejecutar(self.editar, ""))
        self.resumen = tk.StringVar()
        tk.Label(self, textvariable=self.resumen, bg=Tema.FONDO, fg=Tema.TENUE, anchor="w").pack(fill="x", pady=12)
        for variable in (self.busqueda, self.area, self.modalidad):
            variable.trace_add("write", lambda *_: self.refrescar())
        self.refrescar()

    def refrescar(self) -> None:
        codigo = next((c.codigo for c in self.servicio.catalogo.modalidades() if c.etiqueta == self.modalidad.get()), "")
        area = "" if self.area.get() == "Todos los departamentos" else self.area.get()
        empleados = self.servicio.filtrar(self.busqueda.get(), area, codigo)
        self.tabla.cargar([(e.dni, (e.dni, e.nombre, self.servicio.empresa.area_de(e.dni), e.tipo(),
                                   Componentes.dinero(e.calcular_bruto()), Componentes.dinero(e.calcular_salario()))) for e in empleados])
        self.resumen.set(f"{len(empleados)} resultados de {len(self.servicio.empresa.todos())} trabajadores")

    def editar(self) -> None:
        empleado = self.servicio.empresa.buscar(self.tabla.seleccion())
        if empleado is None:
            raise ValueError("Actualiza la vista; el empleado ya no existe.")
        DialogoEmpleado(self.app, empleado)

    def aumento(self) -> None:
        DialogoAumento(self.app, self.tabla.seleccion())

    def eliminar(self) -> None:
        dni = self.tabla.seleccion()
        empleado = self.servicio.empresa.buscar(dni)
        if messagebox.askyesno("Eliminar empleado", f"¿Eliminar a {empleado.nombre} ({dni})?\nLas planillas archivadas se conservarán.", parent=self):
            self.servicio.eliminar(dni)
            self.app.mostrar("empleados")
            self.app.notificar("Empleado eliminado. Las planillas históricas se conservan.")


class VistaDepartamentos(Vista):
    titulo = "Una organización bien conectada"
    subtitulo = "Administra las áreas y conoce el costo mensual de cada equipo."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        barra = self.barra()
        Componentes.boton(barra, "+ Crear departamento", lambda: self.ejecutar(self.crear, ""), True).pack(side="left")
        Componentes.boton(barra, "Renombrar", lambda: self.ejecutar(self.renombrar, "")).pack(side="left", padx=10)
        Componentes.boton(barra, "Eliminar vacío", lambda: self.ejecutar(self.eliminar, ""), peligro=True).pack(side="right")
        self.tabla = Tabla(self, (("nombre", "DEPARTAMENTO", 280), ("cantidad", "TRABAJADORES", 160),
                                 ("bruto", "BRUTO MENSUAL", 180), ("neto", "NETO MENSUAL", 180)))
        self.tabla.pack(fill="both", expand=True)
        self.tabla.cargar([(d.nombre, (d.nombre, len(d.empleados()),
                            Componentes.dinero(self.servicio.planilla(Reloj.periodo(), d.nombre).bruto),
                            Componentes.dinero(self.servicio.planilla(Reloj.periodo(), d.nombre).total)))
                           for d in self.servicio.empresa.departamentos()])
        Componentes.texto(self, "Para trasladar a una persona, edita su departamento desde Empleados.", 10, Tema.TENUE).pack(anchor="w", pady=16)

    def crear(self) -> None:
        nombre = simpledialog.askstring("Nuevo departamento", "Nombre del departamento:", parent=self)
        if nombre is not None:
            self.servicio.crear_departamento(nombre)
            self.app.mostrar("departamentos")
            self.app.notificar("Departamento creado.")

    def renombrar(self) -> None:
        actual = self.tabla.seleccion()
        nuevo = simpledialog.askstring("Renombrar departamento", "Nuevo nombre:", initialvalue=actual, parent=self)
        if nuevo is not None:
            self.servicio.renombrar_departamento(actual, nuevo)
            self.app.mostrar("departamentos")
            self.app.notificar("Departamento actualizado.")

    def eliminar(self) -> None:
        nombre = self.tabla.seleccion()
        if self.servicio.empresa.listar_por_area(nombre):
            raise ValueError("Este departamento contiene empleados. Trasládalos antes de eliminarlo.")
        if messagebox.askyesno("Eliminar departamento", f"¿Eliminar el departamento {nombre}?", parent=self):
            self.servicio.eliminar_departamento(nombre)
            self.app.mostrar("departamentos")
            self.app.notificar("Departamento eliminado.")


class VistaPlanillas(Vista):
    titulo = "Pagos claros, decisiones simples"
    subtitulo = "Prepara una planilla, revisa sus importes y archiva una copia del período."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        self.periodo = tk.StringVar(value=Reloj.periodo())
        self.area = tk.StringVar(value="Toda la empresa")
        barra = self.barra()
        Componentes.texto(barra, "Período (AAAA-MM)", 10).pack(side="left", padx=(0, 8))
        ttk.Entry(barra, textvariable=self.periodo, width=10).pack(side="left", padx=(0, 12))
        areas = ["Toda la empresa"] + [d.nombre for d in self.servicio.empresa.departamentos()]
        ttk.Combobox(barra, textvariable=self.area, values=areas, state="readonly", width=24).pack(side="left")
        Componentes.boton(barra, "Preparar planilla", lambda: self.ejecutar(self.preparar, ""), True).pack(side="right")
        self.indicador = tk.StringVar()
        tk.Label(self, textvariable=self.indicador, bg=Tema.VERDE_CLARO, fg="#236c5e", padx=15, pady=14,
                 anchor="w", font=("Segoe UI", 12, "bold")).pack(fill="x", pady=(0, 15))
        self.tabla = Tabla(self, (("dni", "DNI", 90), ("nombre", "TRABAJADOR", 170), ("area", "ÁREA", 120),
                                 ("tipo", "MODALIDAD", 120), ("bruto", "BRUTO", 110), ("descuento", "DESCUENTO", 110), ("neto", "NETO", 110)))
        self.tabla.pack(fill="both", expand=True)
        acciones = tk.Frame(self, bg=Tema.FONDO)
        acciones.pack(fill="x", pady=18)
        Componentes.boton(acciones, "Archivar planilla", lambda: self.ejecutar(self.archivar, ""), True).pack(side="left")
        Componentes.boton(acciones, "Exportar CSV", lambda: self.ejecutar(lambda: self.exportar("csv"), "")).pack(side="left", padx=10)
        Componentes.boton(acciones, "Reporte para imprimir", lambda: self.ejecutar(lambda: self.exportar("html"), "")).pack(side="left")
        Componentes.boton(acciones, "Aumento por área / global", lambda: DialogoAumento(app)).pack(side="right")
        Componentes.texto(self, "El período etiqueta los importes actuales. Para consultar un corte anterior, ve a Historial.", 9, Tema.TENUE).pack(anchor="w")
        self.preparar()

    def preparar(self) -> None:
        self.servicio.actualizar()
        area = "" if self.area.get() == "Toda la empresa" else self.area.get()
        self.planilla = self.servicio.planilla(self.periodo.get().strip(), area)
        self.tabla.cargar([(f.dni, (f.dni, f.nombre, f.area, f.modalidad,
                           Componentes.dinero(f.bruto), Componentes.dinero(f.descuento), Componentes.dinero(f.neto))) for f in self.planilla.filas])
        self.indicador.set(f"{self.planilla.periodo}  ·  {self.planilla.alcance}  ·  {len(self.planilla.filas)} trabajadores     |     Neto: {Componentes.dinero(self.planilla.total)}")

    def comprobar(self) -> None:
        area = "" if self.area.get() == "Toda la empresa" else self.area.get()
        if self.periodo.get().strip() != self.planilla.periodo or (area or "Toda la empresa") != self.planilla.alcance:
            raise ValueError("Cambiaste los filtros. Pulsa Preparar planilla antes de continuar.")
        if not self.planilla.filas:
            raise ValueError("No hay empleados para generar una planilla.")

    def archivar(self) -> None:
        self.comprobar()
        identificador = self.servicio.repositorio.guardar_planilla(self.planilla)
        self.app.notificar(f"Planilla #{identificador} archivada. Disponible en Historial.")
        messagebox.showinfo("Planilla archivada", f"Se guardó el corte #{identificador} de {self.planilla.periodo}.\nLos cambios futuros no alterarán esta planilla.", parent=self)

    def exportar(self, formato: str) -> None:
        self.comprobar()
        self.app.exportar(self.planilla, formato)


class VistaHistorial(Vista):
    titulo = "Cada cambio tiene una historia"
    subtitulo = "Consulta planillas archivadas y el registro de actividad del sistema."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        barra = self.barra()
        Componentes.texto(barra, "PLANILLAS ARCHIVADAS", 10, Tema.TENUE, negrita=True).pack(side="left")
        Componentes.boton(barra, "Abrir planilla", lambda: self.ejecutar(self.abrir, ""), True).pack(side="right")
        self.planillas = Tabla(self, (("id", "N.º", 55), ("periodo", "PERÍODO", 100), ("alcance", "ALCANCE", 190),
                                     ("cantidad", "PERSONAS", 90), ("neto", "NETO", 140), ("fecha", "ARCHIVADA EN", 180)), alto=3)
        self.planillas.pack(fill="both", expand=True)
        self.planillas.cargar([(str(p["id"]), (p["id"], p["periodo"], p["alcance"], p["trabajadores"],
                                              Componentes.dinero(p["total"]), p["fecha"][:19].replace("T", " ")))
                               for p in self.servicio.repositorio.planillas()])
        self.planillas.arbol.bind("<Double-1>", lambda e: self.ejecutar(self.abrir, ""))
        Componentes.texto(self, "ACTIVIDAD RECIENTE · HASTA 500 OPERACIONES", 10, Tema.TENUE, negrita=True).pack(anchor="w", pady=(24, 12))
        actividad = Tabla(self, (("fecha", "FECHA (PERÚ)", 180), ("accion", "OPERACIÓN", 190), ("detalle", "DETALLE", 450)), alto=3)
        actividad.pack(fill="both", expand=True)
        actividad.cargar([(str(h["id"]), (h["fecha"][:19].replace("T", " "), h["accion"], h["detalle"]))
                          for h in self.servicio.repositorio.historial()])

    def abrir(self) -> None:
        planilla = self.servicio.repositorio.obtener_planilla(int(self.planillas.seleccion()))
        DialogoPlanilla(self.app, planilla)


class VistaConfiguracion(Vista):
    titulo = "Tu empresa, a tu manera"
    subtitulo = "Personaliza el nombre de la organización y protege tus registros."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        panel = tk.Frame(self, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        panel.pack(fill="x")
        Componentes.texto(panel, "Información de la empresa", 15, negrita=True).pack(anchor="w", padx=24, pady=(22, 18))
        Componentes.texto(panel, "Razón social", 10, Tema.TENUE).pack(anchor="w", padx=24)
        self.nombre = tk.StringVar(value=self.servicio.empresa.razon_social)
        ttk.Entry(panel, textvariable=self.nombre, width=65).pack(fill="x", padx=24, pady=(8, 12))
        Componentes.boton(panel, "Guardar información", lambda: self.ejecutar(lambda: self.servicio.configurar(self.nombre.get())), True).pack(anchor="w", padx=24, pady=(0, 24))
        panel2 = tk.Frame(self, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        panel2.pack(fill="x", pady=20)
        Componentes.texto(panel2, "Respaldo y almacenamiento", 15, negrita=True).pack(anchor="w", padx=24, pady=(22, 10))
        Componentes.texto(panel2, "Cada cambio se guarda automáticamente en una base de datos local.", 10, Tema.TENUE).pack(anchor="w", padx=24)
        ruta = str(app.ruta_datos)
        Componentes.texto(panel2, ruta, 9, Tema.TENUE, wraplength=740, justify="left").pack(anchor="w", padx=24, pady=8)
        Componentes.boton(panel2, "Crear copia de seguridad", lambda: self.ejecutar(self.respaldo, "")).pack(anchor="w", padx=24, pady=(4, 24))
        Componentes.texto(self, "SOBRE EL PROYECTO", 10, Tema.TENUE, negrita=True).pack(anchor="w", pady=(4, 10))
        Componentes.texto(self, "Sistema académico en Python · Arquitectura por capas · Abstracción, encapsulamiento, herencia y polimorfismo.",
                          10, Tema.TENUE, wraplength=850, justify="left").pack(anchor="w")
        Componentes.texto(self, "Reglas del caso: 13 % de descuento, 160 h regulares y 25 % de recargo por hora extra. Practicantes sin descuento.",
                          9, Tema.TENUE, wraplength=850, justify="left").pack(anchor="w", pady=8)

    def respaldo(self) -> None:
        ruta = filedialog.asksaveasfilename(parent=self, title="Guardar copia de seguridad", defaultextension=".sqlite3",
                                           initialfile=f"respaldo_huamanga_{Reloj.periodo()}.sqlite3", filetypes=[("Base de datos SQLite", "*.sqlite3")])
        if ruta:
            self.servicio.repositorio.respaldo(Path(ruta))
            self.app.notificar(f"Copia de seguridad creada: {ruta}")


class Dialogo(tk.Toplevel):
    """Base común para diálogos modales centrados y accesibles por teclado."""

    def __init__(self, app: "AplicacionEscritorio", titulo: str, ancho: int = 560, alto: int = 640) -> None:
        super().__init__(app)
        self.app = app
        self.servicio = app.servicio
        self.title(titulo)
        self.configure(bg=Tema.PAPEL)
        self.resizable(False, False)
        self.transient(app)
        x = app.winfo_rootx() + max((app.winfo_width() - ancho) // 2, 0)
        y = max(10, app.winfo_rooty() + (app.winfo_height() - alto) // 2)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()
        self.error = tk.StringVar()

    def cabecera(self, titulo: str, descripcion: str) -> None:
        Componentes.texto(self, titulo, 20, negrita=True).pack(anchor="w", padx=26, pady=(23, 5))
        Componentes.texto(self, descripcion, 10, Tema.TENUE, wraplength=500, justify="left").pack(anchor="w", padx=26, pady=(0, 16))

    def campo(self, padre: tk.Misc, etiqueta: str, variable: tk.StringVar, solo_lectura: bool = False) -> ttk.Entry:
        Componentes.texto(padre, etiqueta, 10, Tema.TENUE).pack(anchor="w", pady=(8, 5))
        entrada = ttk.Entry(padre, textvariable=variable, state="readonly" if solo_lectura else "normal")
        entrada.pack(fill="x")
        return entrada

    def intentar(self, operacion: Callable[[], None]) -> None:
        try:
            operacion()
        except (ValueError, OSError, sqlite3.Error) as error:
            self.error.set(str(error))


class DialogoEmpleado(Dialogo):
    def __init__(self, app: "AplicacionEscritorio", empleado: Empleado | None = None) -> None:
        super().__init__(app, "Editar empleado" if empleado else "Nuevo empleado", alto=735)
        self.empleado = empleado
        self.cabecera("Editar empleado" if empleado else "Sumar una persona al equipo",
                      "Completa los datos y selecciona su modalidad de contratación.")
        cuerpo = tk.Frame(self, bg=Tema.PAPEL)
        cuerpo.pack(fill="x", padx=26)
        self.dni = tk.StringVar(value=empleado.dni if empleado else "")
        self.nombre = tk.StringVar(value=empleado.nombre if empleado else "")
        self.area = tk.StringVar(value=self.servicio.empresa.area_de(empleado.dni) if empleado else "")
        self.campo(cuerpo, "DNI · 8 dígitos" + (" · no editable" if empleado else ""), self.dni, bool(empleado)).focus_set()
        self.campo(cuerpo, "Nombres y apellidos", self.nombre)
        Componentes.texto(cuerpo, "Departamento · puedes escribir uno nuevo", 10, Tema.TENUE).pack(anchor="w", pady=(8, 5))
        ttk.Combobox(cuerpo, textvariable=self.area, values=[d.nombre for d in self.servicio.empresa.departamentos()]).pack(fill="x")
        clases = self.servicio.catalogo.modalidades()
        self.tipo = tk.StringVar(value=empleado.tipo() if empleado else clases[0].etiqueta)
        Componentes.texto(cuerpo, "Modalidad de contratación", 10, Tema.TENUE).pack(anchor="w", pady=(8, 5))
        selector = ttk.Combobox(cuerpo, textvariable=self.tipo, values=[c.etiqueta for c in clases], state="readonly")
        selector.pack(fill="x")
        selector.bind("<<ComboboxSelected>>", lambda e: self.campos_modalidad())
        self.dinamico = tk.Frame(cuerpo, bg=Tema.PAPEL)
        self.dinamico.pack(fill="x", pady=(5, 0))
        self.parametros: dict[str, tk.StringVar] = {}
        self.borradores: dict[str, dict[str, str]] = {}
        self.codigo_actual = ""
        self.campos_modalidad()
        acciones = tk.Frame(self, bg=Tema.PAPEL)
        acciones.pack(side="bottom", fill="x", padx=26, pady=20)
        Componentes.boton(acciones, "Guardar empleado", lambda: self.intentar(self.guardar), True).pack(side="right")
        Componentes.boton(acciones, "Cancelar", self.destroy).pack(side="right", padx=10)
        tk.Label(self, textvariable=self.error, wraplength=500, justify="left", bg=Tema.PAPEL,
                 fg=Tema.ROJO).pack(side="bottom", fill="x", padx=26, pady=(8, 0))

    def campos_modalidad(self) -> None:
        if self.codigo_actual:
            self.borradores[self.codigo_actual] = {k: v.get() for k, v in self.parametros.items()}
        for widget in self.dinamico.winfo_children():
            widget.destroy()
        clase = next(c for c in self.servicio.catalogo.modalidades() if c.etiqueta == self.tipo.get())
        self.codigo_actual = clase.codigo
        originales = self.empleado.parametros() if self.empleado and self.empleado.codigo == clase.codigo else {}
        valores = self.borradores.get(clase.codigo, originales)
        self.parametros = {}
        for campo in clase.campos:
            variable = tk.StringVar(value=str(valores.get(campo.clave, "")))
            self.parametros[campo.clave] = variable
            self.campo(self.dinamico, campo.etiqueta, variable)
            Componentes.texto(self.dinamico, campo.ayuda, 9, Tema.TENUE).pack(anchor="w", pady=(3, 0))
        self.error.set("")

    def guardar(self) -> None:
        datos = {"dni": self.dni.get(), "nombre": self.nombre.get(), "tipo": self.codigo_actual,
                 "parametros": {k: v.get() for k, v in self.parametros.items()}}
        if self.empleado:
            self.servicio.editar(self.empleado.dni, self.area.get(), datos)
        else:
            self.servicio.registrar(self.area.get(), datos)
        self.destroy()
        self.app.mostrar("empleados")
        self.app.notificar("Empleado guardado correctamente.")


class DialogoAumento(Dialogo):
    def __init__(self, app: "AplicacionEscritorio", dni: str = "") -> None:
        super().__init__(app, "Aplicar aumento", alto=455)
        self.dni = dni
        self.cabecera("Reconocer el trabajo del equipo", "El aumento modifica el sueldo base, la tarifa o la subvención. El bono del gerente se conserva.")
        cuerpo = tk.Frame(self, bg=Tema.PAPEL)
        cuerpo.pack(fill="x", padx=26)
        empleado = self.servicio.empresa.buscar(dni) if dni else None
        self.area = tk.StringVar(value="Toda la empresa")
        if empleado:
            Componentes.texto(cuerpo, f"{empleado.nombre} · {empleado.dni}", 12, negrita=True).pack(anchor="w", pady=10)
        else:
            Componentes.texto(cuerpo, "Alcance del aumento", 10, Tema.TENUE).pack(anchor="w", pady=(8, 5))
            ttk.Combobox(cuerpo, textvariable=self.area, values=["Toda la empresa"] + [d.nombre for d in self.servicio.empresa.departamentos()], state="readonly").pack(fill="x")
        self.porcentaje = tk.StringVar(value="10")
        self.campo(cuerpo, "Porcentaje de aumento · mayor que 0 y hasta 100", self.porcentaje)
        tk.Label(self, textvariable=self.error, wraplength=500, fg=Tema.ROJO, bg=Tema.PAPEL, justify="left").pack(fill="x", padx=26, pady=12)
        acciones = tk.Frame(self, bg=Tema.PAPEL)
        acciones.pack(side="bottom", fill="x", padx=26, pady=24)
        Componentes.boton(acciones, "Revisar y aplicar", lambda: self.intentar(self.aplicar), True).pack(side="right")
        Componentes.boton(acciones, "Cancelar", self.destroy).pack(side="right", padx=10)

    def aplicar(self) -> None:
        from .modelos import Validacion

        porcentaje = Validacion.numero(self.porcentaje.get(), "Porcentaje")
        if not 0 < porcentaje <= 100:
            raise ValueError("El porcentaje debe ser mayor que 0 y hasta 100.")
        area = "" if self.area.get() == "Toda la empresa" else self.area.get()
        afectados = [self.servicio.empresa.buscar(self.dni)] if self.dni else self.servicio.filtrar(area=area)
        if not afectados or afectados == [None]:
            raise ValueError("No hay empleados en el alcance seleccionado.")
        if messagebox.askyesno("Confirmar aumento", f"¿Aplicar un aumento del {porcentaje:g} % a {len(afectados)} trabajador(es)?\nSe guardará inmediatamente en el historial.", parent=self):
            cantidad = self.servicio.aumentar(porcentaje, self.dni, area)
            self.destroy()
            self.app.mostrar(self.app.seccion)
            self.app.notificar(f"Aumento del {porcentaje:g} % aplicado a {cantidad} trabajador(es).")


class DialogoPlanilla(Dialogo):
    def __init__(self, app: "AplicacionEscritorio", planilla: Planilla) -> None:
        super().__init__(app, f"Planilla archivada · {planilla.periodo}", ancho=960, alto=600)
        self.cabecera(f"Planilla {planilla.periodo} · {Componentes.dinero(planilla.total)}", f"{planilla.alcance} · {planilla.empresa} · Corte archivado e inmutable")
        tabla = Tabla(self, (("dni", "DNI", 90), ("nombre", "NOMBRE", 170), ("area", "ÁREA", 120),
                             ("tipo", "MODALIDAD", 130), ("bruto", "BRUTO", 110), ("descuento", "DESCUENTO", 110), ("neto", "NETO", 110)))
        tabla.pack(fill="both", expand=True, padx=26, pady=12)
        tabla.cargar([(f.dni, (f.dni, f.nombre, f.area, f.modalidad, Componentes.dinero(f.bruto),
                              Componentes.dinero(f.descuento), Componentes.dinero(f.neto))) for f in planilla.filas])
        acciones = tk.Frame(self, bg=Tema.PAPEL)
        acciones.pack(fill="x", padx=26, pady=20)
        Componentes.boton(acciones, "Exportar CSV", lambda: self.intentar(lambda: app.exportar(planilla, "csv", self))).pack(side="left")
        Componentes.boton(acciones, "Reporte para imprimir", lambda: self.intentar(lambda: app.exportar(planilla, "html", self)), True).pack(side="left", padx=10)
        Componentes.boton(acciones, "Cerrar", self.destroy).pack(side="right")
        tk.Label(self, textvariable=self.error, fg=Tema.ROJO, bg=Tema.PAPEL).pack(fill="x", padx=26)


class AplicacionEscritorio(tk.Tk):
    """Raíz de presentación: navegación y coordinación de las vistas."""

    VISTAS = {
        "resumen": VistaResumen, "empleados": VistaEmpleados, "departamentos": VistaDepartamentos,
        "planillas": VistaPlanillas, "historial": VistaHistorial, "configuracion": VistaConfiguracion,
    }

    def __init__(self, servicio: ServicioEmpleados, ruta_datos: Path, demostracion: bool = False) -> None:
        super().__init__()
        self.servicio = servicio
        self.ruta_datos = ruta_datos
        self.demostracion = demostracion
        self.title("Huamanga · Gestión de empleados" + (" · Demostración" if demostracion else ""))
        ancho = min(1360, self.winfo_screenwidth() - 60)
        alto = min(860, self.winfo_screenheight() - 90)
        self.geometry(f"{ancho}x{alto}+30+30")
        self.minsize(1100, 760)
        Tema.aplicar(self)
        self.seccion = "resumen"
        self.botones: dict[str, tk.Button] = {}
        lateral = tk.Frame(self, bg=Tema.LATERAL, width=224)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        Componentes.texto(lateral, "CH.", 35, "#66d1ba", negrita=True).pack(anchor="w", padx=26, pady=(30, 5))
        Componentes.texto(lateral, "HUAMANGA", 17, "white", negrita=True).pack(anchor="w", padx=26)
        Componentes.texto(lateral, "Gestión de personas", 10, "#93afbb").pack(anchor="w", padx=26, pady=(3, 28))
        tk.Frame(lateral, bg="#274653", height=1).pack(fill="x", padx=24, pady=(0, 25))
        nombres = (("resumen", "01    Resumen"), ("empleados", "02    Empleados"), ("departamentos", "03    Departamentos"),
                   ("planillas", "04    Planillas"), ("historial", "05    Historial"), ("configuracion", "06    Configuración"))
        for clave, etiqueta in nombres:
            boton = tk.Button(lateral, text=etiqueta, command=lambda c=clave: self.navegar(c),
                              anchor="w", bg=Tema.LATERAL, fg="#b7cbd4", activebackground="#204b59",
                              activeforeground="white", relief="flat", bd=0, padx=17, pady=14,
                              cursor="hand2", font=("Segoe UI", 11))
            boton.pack(fill="x", padx=12, pady=3)
            self.botones[clave] = boton
        Componentes.texto(lateral, "PROYECTO POO\nPython · Edición de escritorio", 9, "#93afbb", justify="left").pack(side="bottom", anchor="w", padx=26, pady=25)
        if demostracion:
            Componentes.texto(lateral, "MODO DEMOSTRACIÓN\nDatos ficticios en una base aparte", 9, "#78d4bc", justify="left", wraplength=180).pack(side="bottom", anchor="w", padx=26, pady=10)
        principal = tk.Frame(self, bg=Tema.FONDO)
        principal.pack(side="left", fill="both", expand=True)
        cabecera = tk.Frame(principal, bg=Tema.PAPEL, height=64)
        cabecera.pack(fill="x")
        cabecera.pack_propagate(False)
        self.empresa_label = Componentes.texto(cabecera, servicio.empresa.razon_social, 11, negrita=True)
        self.empresa_label.pack(side="left", padx=28)
        Componentes.boton(cabecera, "Actualizar", lambda: self.navegar(self.seccion)).pack(side="right", padx=24, pady=10)
        self.estado = tk.StringVar(value="Listo · Guardado automático activado")
        tk.Label(principal, textvariable=self.estado, anchor="w", bg="#e9eff4", fg=Tema.TENUE,
                 padx=28, pady=9, font=("Segoe UI", 9)).pack(side="bottom", fill="x")
        encabezado = tk.Frame(principal, bg=Tema.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(25, 20))
        self.titulo = Componentes.texto(encabezado, "", 24, negrita=True, anchor="w")
        self.titulo.pack(fill="x")
        self.subtitulo = Componentes.texto(encabezado, "", 10, Tema.TENUE, anchor="w")
        self.subtitulo.pack(fill="x", pady=(6, 0))
        self.contenido = tk.Frame(principal, bg=Tema.FONDO)
        self.contenido.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        self.bind("<Control-n>", lambda e: DialogoEmpleado(self) if not self.grab_current() else None)
        self.bind("<F5>", lambda e: self.navegar(self.seccion) if not self.grab_current() else None)
        self.mostrar("resumen")

    def mostrar(self, seccion: str) -> None:
        self.seccion = seccion
        for widget in self.contenido.winfo_children():
            widget.destroy()
        for clave, boton in self.botones.items():
            boton.configure(bg="#1e4d58" if clave == seccion else Tema.LATERAL, fg="white" if clave == seccion else "#b7cbd4")
        clase = self.VISTAS[seccion]
        self.titulo.configure(text=clase.titulo)
        self.subtitulo.configure(text=clase.subtitulo)
        self.empresa_label.configure(text=self.servicio.empresa.razon_social)
        self.vista = clase(self)
        self.vista.pack(fill="both", expand=True)

    def navegar(self, seccion: str) -> None:
        self.ejecutar(lambda: self._navegar(seccion), "Vista actualizada.")

    def _navegar(self, seccion: str) -> None:
        self.servicio.actualizar()
        self.mostrar(seccion)

    def notificar(self, mensaje: str) -> None:
        self.estado.set(mensaje)

    def ejecutar(self, operacion: Callable[[], Any], mensaje: str = "Cambios guardados.") -> None:
        try:
            operacion()
            if mensaje:
                self.mostrar(self.seccion)
                self.notificar(mensaje)
        except (ValueError, OSError, sqlite3.Error) as error:
            messagebox.showerror("No se pudo completar la operación", str(error), parent=self)

    def exportar(self, planilla: Planilla, formato: str, padre: tk.Misc | None = None) -> None:
        titulo = "Reporte HTML" if formato == "html" else "Archivo CSV"
        ruta = filedialog.asksaveasfilename(parent=padre or self, title=f"Guardar {titulo}",
                                           defaultextension=f".{formato}", initialfile=f"planilla_{planilla.periodo}.{formato}",
                                           filetypes=[(titulo, f"*.{formato}")])
        if not ruta:
            return
        exportador = ExportadorPlanilla()
        getattr(exportador, formato)(planilla, Path(ruta))
        self.notificar(f"Reporte guardado: {ruta}")
        if formato == "html":
            webbrowser.open(Path(ruta).resolve().as_uri())

    def report_callback_exception(self, tipo: type[BaseException], error: BaseException, traza: Any) -> None:
        logging.error("Error de interfaz", exc_info=(tipo, error, traza))
        messagebox.showerror("Error inesperado", "No se pudo completar la acción. Consulta el archivo aplicacion.log para el detalle.", parent=self)
