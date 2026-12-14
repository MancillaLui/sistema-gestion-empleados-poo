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


from .componentes import Tema, Componentes, Tabla, SelectorArea
from .modelos import Alcance
from .repositorio import RepositorioPlanillas, RepositorioAuditoria
from .dialogos import DialogoEmpleado, DialogoAumento, DialogoPlanilla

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
    titulo = "Resumen mensual"
    subtitulo = "Dotación y remuneraciones del período actual."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        barra = self.barra()
        Componentes.texto(barra, f"PERÍODO  /  {Reloj.periodo()}", 9, Tema.TENUE, negrita=True).pack(side="left")
        Componentes.boton(barra, "+ Registrar empleado", lambda: DialogoEmpleado(app), True).pack(side="right")
        empresa = self.servicio.empresa
        planilla = self.servicio.planilla(Reloj.periodo())
        tarjetas = tk.Frame(self, bg=Tema.FONDO)
        tarjetas.pack(fill="x")
        datos = (
            ("Trabajadores", str(len(empresa.todos())), "Personal registrado", Tema.TEXTO),
            ("Planilla neta estimada", Componentes.dinero(planilla.total), "Después de descuentos", Tema.VERDE),
            ("Departamentos", str(len(empresa.departamentos())), "Áreas registradas", Tema.TEXTO),
        )
        for indice, datos_tarjeta in enumerate(datos):
            tarjetas.columnconfigure(indice, weight=1, uniform="tarjetas")
            Componentes.tarjeta(tarjetas, *datos_tarjeta).grid(row=0, column=indice, sticky="nsew", padx=(0, 14 if indice < 2 else 0))
        paneles = tk.Frame(self, bg=Tema.FONDO)
        paneles.pack(fill="both", expand=True, pady=14)
        paneles.columnconfigure(0, weight=3)
        paneles.columnconfigure(1, weight=2)
        paneles.rowconfigure(0, weight=1)
        izquierdo = tk.Frame(paneles, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        izquierdo.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        Componentes.texto(izquierdo, "Composición del equipo", 14, negrita=True).pack(anchor="w", padx=22, pady=(20, 4))
        Componentes.texto(izquierdo, "Trabajadores por modalidad de contratación", 10, Tema.TENUE).pack(anchor="w", padx=22)
        conteo = Counter(e.codigo for e in empresa.todos())
        total_personas = max(sum(conteo.values()), 1)
        for clase in self.servicio.catalogo.modalidades():
            fila = tk.Frame(izquierdo, bg=Tema.PAPEL)
            fila.pack(fill="x", padx=22, pady=(10, 0))
            Componentes.texto(fila, clase.etiqueta, 10).pack(side="left")
            Componentes.texto(fila, f"{conteo[clase.codigo]}     {conteo[clase.codigo] / total_personas:.0%}", 10, negrita=True).pack(side="right")
            progreso = tk.Canvas(izquierdo, height=8, bg="#edf2f6", highlightthickness=0)
            progreso.pack(fill="x", padx=22, pady=(7, 0))
            proporcion = conteo[clase.codigo] / total_personas
            progreso.bind("<Configure>", lambda e, p=progreso, v=proporcion: self._barra(p, v))
        derecho = tk.Frame(paneles, bg=Tema.PAPEL, highlightbackground=Tema.BORDE, highlightthickness=1)
        derecho.grid(row=0, column=1, sticky="nsew")
        Componentes.texto(derecho, "Detalle del pago", 14, negrita=True).pack(anchor="w", padx=22, pady=(14, 6))
        for rotulo, importe in (("Bruto", planilla.bruto), ("Descuentos", -planilla.descuentos), ("Neto", planilla.total)):
            linea = tk.Frame(derecho, bg=Tema.PAPEL)
            linea.pack(fill="x", padx=22, pady=4)
            Componentes.texto(linea, rotulo, 10, Tema.TENUE).pack(side="left")
            Componentes.texto(linea, Componentes.dinero(importe), 11, Tema.VERDE if rotulo == "Neto" else Tema.TEXTO, negrita=True).pack(side="right")
        importes = Counter()
        for fila in planilla.filas:
            importes[fila.area] += fila.neto
        if importes:
            Componentes.texto(derecho, "NETO POR DEPARTAMENTO" if len(importes) <= 3 else "TRES ÁREAS CON MAYOR NETO", 9, Tema.TENUE, negrita=True).pack(anchor="w", padx=22, pady=(6, 2))
            for area, neto in importes.most_common(3):
                linea = tk.Frame(derecho, bg=Tema.PAPEL)
                linea.pack(fill="x", padx=22, pady=2)
                Componentes.texto(linea, Componentes.dinero(neto), 10, Tema.VERDE, negrita=True).pack(side="right")
                Componentes.texto(linea, area, 10).pack(side="left")
        Componentes.boton(derecho, "Revisar planilla  →", lambda: app.mostrar("planillas"), True).pack(fill="x", padx=22, pady=10)
        if not empresa.todos():
            Componentes.boton(derecho, "Cargar datos de ejemplo", lambda: self.ejecutar(self.servicio.cargar_demostracion), True).pack(fill="x", padx=22, pady=(0, 0))

    def _barra(self, canvas: tk.Canvas, proporcion: float) -> None:
        canvas.delete("all")
        canvas.create_rectangle(0, 0, canvas.winfo_width() * proporcion, 10, fill=Tema.VERDE, outline="")


class VistaEmpleados(Vista):
    titulo = "Directorio de empleados"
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
        self.selector = SelectorArea(filtros, self.servicio.empresa, self.area, "Todos los departamentos", width=24)
        self.selector.pack(side="left", padx=(0, 10))
        self.buscador = buscador
        modalidades = ["Todas las modalidades"] + [c.etiqueta for c in self.servicio.catalogo.modalidades()]
        ttk.Combobox(filtros, textvariable=self.modalidad, values=modalidades, state="readonly", width=21).pack(side="left")
        Componentes.texto(self, "Ctrl+F para buscar por nombre o DNI · Haz doble clic en una fila para editar.", 9, Tema.TENUE).pack(anchor="w", pady=(0, 10))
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
        area = self.selector.destino()
        empleados = self.servicio.filtrar(self.busqueda.get(), area, codigo)
        areas = {e.dni: a for a, grupo in self.servicio.empresa.grupos() for e in grupo}
        self.tabla.cargar([(e.dni, (e.dni, e.nombre, areas[e.dni], e.tipo(),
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
    titulo = "Departamentos"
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
    titulo = "Planilla mensual"
    subtitulo = "Prepara una planilla, revisa sus importes y archiva una copia del período."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        self.periodo = tk.StringVar(value=Reloj.periodo())
        self.area = tk.StringVar(value="Toda la empresa")
        barra = self.barra()
        Componentes.texto(barra, "Período (AAAA-MM)", 10).pack(side="left", padx=(0, 8))
        ttk.Entry(barra, textvariable=self.periodo, width=10).pack(side="left", padx=(0, 12))
        self.selector = SelectorArea(barra, self.servicio.empresa, self.area, width=25)
        self.selector.pack(side="left")
        Componentes.boton(barra, "Preparar planilla", lambda: self.ejecutar(self.preparar, ""), True).pack(side="right")
        self.indicador = tk.StringVar()
        tk.Label(self, textvariable=self.indicador, bg=Tema.VERDE_CLARO, fg="#236c5e", padx=15, pady=11,
                 anchor="w", font=("Times New Roman", 12, "bold")).pack(fill="x", pady=(0, 15))
        self.tabla = Tabla(self, (("dni", "DNI", 84), ("nombre", "TRABAJADOR", 155), ("area", "ÁREA", 101),
                                 ("tipo", "MODALIDAD", 117), ("bruto", "BRUTO", 105), ("descuento", "DESCUENTO", 113), ("neto", "NETO", 106)))
        self.tabla.pack(fill="both", expand=True)
        acciones = tk.Frame(self, bg=Tema.FONDO)
        acciones.pack(fill="x", pady=18)
        Componentes.boton(acciones, "Archivar planilla", lambda: self.ejecutar(self.archivar, ""), True).pack(side="left")
        Componentes.boton(acciones, "Exportar CSV", lambda: self.ejecutar(lambda: self.exportar("csv"), "")).pack(side="left", padx=10)
        Componentes.boton(acciones, "Reporte para imprimir", lambda: self.ejecutar(lambda: self.exportar("html"), "")).pack(side="left")
        Componentes.boton(acciones, "Aumento colectivo", lambda: DialogoAumento(app, destino=self.selector.destino())).pack(side="right")
        Componentes.texto(self, "El período etiqueta los importes actuales. Para consultar un corte anterior, ve a Historial.", 9, Tema.TENUE).pack(anchor="w")
        self.preparar()

    def preparar(self) -> None:
        self.servicio.actualizar()
        area = self.selector.destino()
        self.planilla = self.servicio.planilla(self.periodo.get().strip(), area)
        self.tabla.cargar([(f.dni, (f.dni, f.nombre, f.area, f.modalidad,
                           Componentes.dinero(f.bruto), Componentes.dinero(f.descuento), Componentes.dinero(f.neto))) for f in self.planilla.filas])
        self.indicador.set(f"{self.planilla.periodo}  ·  {self.planilla.etiqueta}  ·  {len(self.planilla.filas)} trabajadores     |     Neto: {Componentes.dinero(self.planilla.total)}")

    def comprobar(self) -> None:
        area = self.selector.destino()
        if self.periodo.get().strip() != self.planilla.periodo or area != (Alcance.GLOBAL if self.planilla.clase == "global" else self.planilla.alcance):
            raise ValueError("Cambiaste los filtros. Pulsa Preparar planilla antes de continuar.")
        if not self.planilla.filas:
            raise ValueError("No hay empleados para generar una planilla.")

    def archivar(self) -> None:
        self.comprobar()
        identificador = self.app.archivo.guardar_planilla(self.planilla)
        self.app.notificar(f"Planilla #{identificador} archivada. Disponible en Historial.")
        messagebox.showinfo("Planilla archivada", f"Se guardó el corte #{identificador} de {self.planilla.periodo}.\nLos cambios futuros no alterarán esta planilla.", parent=self)

    def exportar(self, formato: str) -> None:
        self.comprobar()
        self.app.exportar(self.planilla, formato)


class VistaHistorial(Vista):
    titulo = "Historial de operaciones"
    subtitulo = "Consulta planillas archivadas y el registro de actividad del sistema."

    def __init__(self, app: "AplicacionEscritorio") -> None:
        super().__init__(app)
        barra = self.barra()
        Componentes.texto(barra, "PLANILLAS ARCHIVADAS", 10, Tema.TENUE, negrita=True).pack(side="left")
        Componentes.boton(barra, "Abrir planilla", lambda: self.ejecutar(self.abrir, ""), True).pack(side="right")
        self.planillas = Tabla(self, (("id", "N.º", 55), ("periodo", "PERÍODO", 100), ("alcance", "ALCANCE", 190),
                                     ("cantidad", "PERSONAS", 90), ("neto", "NETO", 140), ("fecha", "ARCHIVADA EN", 180)), alto=3)
        self.planillas.pack(fill="both", expand=True)
        self.consulta = tk.StringVar()
        ttk.Entry(barra, textvariable=self.consulta, width=22).pack(side="right", padx=12)
        Componentes.texto(barra, "Filtrar por período o área", 10, Tema.TENUE).pack(side="right")
        self.cortes = self.app.archivo.planillas()
        self.consulta.trace_add("write", lambda *_: self.filtrar())
        self.filtrar()
        self.planillas.arbol.bind("<Return>", lambda _: self.ejecutar(self.abrir, ""))
        self.planillas.arbol.bind("<Double-1>", lambda e: self.ejecutar(self.abrir, ""))
        Componentes.texto(self, "ACTIVIDAD RECIENTE · HASTA 500 OPERACIONES", 10, Tema.TENUE, negrita=True).pack(anchor="w", pady=(18, 10))
        actividad = Tabla(self, (("fecha", "FECHA (PERÚ)", 170), ("accion", "OPERACIÓN", 180), ("detalle", "DETALLE", 420)), alto=3)
        actividad.pack(fill="both", expand=True)
        actividad.cargar([(str(h["id"]), (h["fecha"][:19].replace("T", " "), h["accion"], h["detalle"]))
                          for h in self.app.bitacora.historial()])

    def filtrar(self):
        prefijo = {"area": "Área · ", "legado": "Histórico · "}
        texto = self.consulta.get().strip().casefold()
        self.planillas.cargar([(str(p["id"]), (p["id"], p["periodo"], prefijo.get(p["clase"], "") + p["alcance"], p["trabajadores"],
                                              Componentes.dinero(p["total"]), p["fecha"][:19].replace("T", " ")))
                               for p in self.cortes if texto in (p["periodo"] + " " + p["alcance"]).casefold()])

    def abrir(self) -> None:
        planilla = self.app.archivo.obtener_planilla(int(self.planillas.seleccion()))
        DialogoPlanilla(self.app, planilla)


class VistaConfiguracion(Vista):
    titulo = "Configuración"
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
        panel2.pack(fill="x", pady=14)
        Componentes.texto(panel2, "Respaldo y almacenamiento", 15, negrita=True).pack(anchor="w", padx=24, pady=(22, 10))
        Componentes.texto(panel2, "Régimen local · SQLite v2   |   Copia la base antes de trasladarla a otro equipo.", 10, Tema.TENUE).pack(anchor="w", padx=24)
        ruta = f"Revisión {self.servicio.empresa.revision}    ·    {app.ruta_datos}"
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
            self.app.bitacora.respaldo(Path(ruta))
            self.app.notificar(f"Copia de seguridad creada: {ruta}")


class AplicacionEscritorio(tk.Tk):
    """Raíz de presentación: navegación y coordinación de las vistas."""

    VISTAS = {
        "resumen": VistaResumen, "empleados": VistaEmpleados, "departamentos": VistaDepartamentos,
        "planillas": VistaPlanillas, "historial": VistaHistorial, "configuracion": VistaConfiguracion,
    }

    def __init__(self, servicio: ServicioEmpleados, ruta_datos: Path, demostracion: bool = False, archivo=None, bitacora=None) -> None:
        super().__init__()
        self.servicio = servicio
        self.ruta_datos = ruta_datos
        self.demostracion = demostracion
        self._archivo, self._bitacora = archivo, bitacora
        self.title("Huamanga · Gestión de empleados" + (" · Demostración" if demostracion else ""))
        ancho = min(1360, self.winfo_screenwidth() - 60)
        alto = min(860, self.winfo_screenheight() - 90)
        self.geometry(f"{ancho}x{alto}+30+30")
        self.minsize(1100, 760)
        Tema.aplicar(self)
        self.seccion = "resumen"
        self.botones: dict[str, tk.Button] = {}
        lateral = tk.Frame(self, bg=Tema.LATERAL, width=209)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        Componentes.texto(lateral, "CH.", 34, "#79deda", negrita=True).pack(anchor="w", padx=26, pady=(22, 2))
        Componentes.texto(lateral, "HUAMANGA", 17, "white", negrita=True).pack(anchor="w", padx=26)
        Componentes.texto(lateral, "Recursos humanos", 10, "#93afbb").pack(anchor="w", padx=26, pady=(3, 16))
        tk.Frame(lateral, bg="#274653", height=1).pack(fill="x", padx=24, pady=(0, 15))
        nombres = (("resumen", "Resumen"), ("empleados", "Empleados"), ("departamentos", "Departamentos"),
                   ("planillas", "Planillas"), ("historial", "Historial"), ("configuracion", "Configuración"))
        for clave, etiqueta in nombres:
            boton = tk.Button(lateral, text=etiqueta, command=lambda c=clave: self.navegar(c),
                              anchor="w", bg=Tema.LATERAL, fg="#cfdbef", activebackground="#233c6e",
                              activeforeground="white", relief="flat", bd=0, padx=17, pady=11,
                              cursor="hand2", font=("Times New Roman", 11))
            boton.pack(fill="x", padx=12, pady=3)
            self.botones[clave] = boton
        Componentes.texto(lateral, "SISTEMA DE PERSONAL\nAyacucho   /   Perú", 9, "#93afbb", justify="left").pack(side="bottom", anchor="w", padx=26, pady=25)
        if demostracion:
            Componentes.texto(lateral, "MODO DEMOSTRACIÓN\nDatos ficticios en una base aparte", 9, "#78d4bc", justify="left", wraplength=180).pack(side="bottom", anchor="w", padx=26, pady=10)
        principal = tk.Frame(self, bg=Tema.FONDO)
        principal.pack(side="left", fill="both", expand=True)
        cabecera = tk.Frame(principal, bg=Tema.PAPEL, height=54)
        cabecera.pack(fill="x")
        cabecera.pack_propagate(False)
        self.empresa_label = Componentes.texto(cabecera, servicio.empresa.razon_social, 11, negrita=True)
        self.empresa_label.pack(side="left", padx=28)
        Componentes.boton(cabecera, "Actualizar", lambda: self.navegar(self.seccion)).pack(side="right", padx=24, pady=10)
        self.estado = tk.StringVar(value="Guardado automático activo    ·    Ctrl+N  Nuevo empleado    ·    F5  Actualizar")
        tk.Label(principal, textvariable=self.estado, anchor="w", bg="#e9eff4", fg=Tema.TENUE,
                 padx=28, pady=9, font=("Times New Roman", 9)).pack(side="bottom", fill="x")
        encabezado = tk.Frame(principal, bg=Tema.FONDO)
        encabezado.pack(fill="x", padx=28, pady=(18, 14))
        self.titulo = Componentes.texto(encabezado, "", 24, negrita=True, anchor="w")
        self.titulo.pack(fill="x")
        self.subtitulo = Componentes.texto(encabezado, "", 10, Tema.TENUE, anchor="w")
        self.subtitulo.pack(fill="x", pady=(6, 0))
        self.contenido = tk.Frame(principal, bg=Tema.FONDO)
        self.contenido.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        self.bind("<Control-f>", lambda _: self.vista.buscador.focus_set() if self.seccion == "empleados" else None)
        self.bind("<Control-n>", lambda e: DialogoEmpleado(self) if not self.grab_current() else None)
        self.bind("<F5>", lambda e: self.navegar(self.seccion) if not self.grab_current() else None)
        self.mostrar("resumen")

    @property
    def archivo(self) -> RepositorioPlanillas:
        return self._archivo or self.servicio.repositorio

    @property
    def bitacora(self) -> RepositorioAuditoria:
        return self._bitacora or self.servicio.repositorio

    def mostrar(self, seccion: str) -> None:
        self.seccion = seccion
        for widget in self.contenido.winfo_children():
            widget.destroy()
        for clave, boton in self.botones.items():
            boton.configure(bg="#2958ae" if clave == seccion else Tema.LATERAL, fg="white" if clave == seccion else "#cfdbef")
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
