"""Formularios de gestión de personal y detalle de pagos."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from typing import Any, Callable
from .modelos import Empleado, Alcance
from .planillas import Planilla, Reloj
from .componentes import Tema, Componentes, Tabla, SelectorArea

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
        self.entradas = {}

    def cabecera(self, titulo: str, descripcion: str) -> None:
        Componentes.texto(self, titulo, 20, negrita=True).pack(anchor="w", padx=26, pady=(15, 4))
        Componentes.texto(self, descripcion, 10, Tema.TENUE, wraplength=500, justify="left").pack(anchor="w", padx=26, pady=(0, 10))

    def campo(self, padre: tk.Misc, etiqueta: str, variable: tk.StringVar, solo_lectura: bool = False) -> ttk.Entry:
        Componentes.texto(padre, etiqueta, 10, Tema.TENUE).pack(anchor="w", pady=(6, 3))
        entrada = ttk.Entry(padre, textvariable=variable, state="readonly" if solo_lectura else "normal")
        entrada.pack(fill="x")
        self.entradas[etiqueta.split(" (")[0].split(" ·")[0]] = entrada
        return entrada

    def intentar(self, operacion: Callable[[], None]) -> None:
        try:
            operacion()
        except (ValueError, OSError, sqlite3.Error) as error:
            self.error.set(str(error))
            for etiqueta, entrada in self.entradas.items():
                if entrada.winfo_exists() and etiqueta.split()[0].lower() in str(error).lower():
                    entrada.focus_set()
                    entrada.selection_range(0, "end")
                    break


class DialogoEmpleado(Dialogo):
    def __init__(self, app: "AplicacionEscritorio", empleado: Empleado | None = None) -> None:
        super().__init__(app, "Editar empleado" if empleado else "Nuevo empleado", alto=680)
        self.empleado = empleado
        self.cabecera("Editar empleado" if empleado else "Registro de empleado",
                      "Completa los datos y selecciona su modalidad de contratación.")
        cuerpo = tk.Frame(self, bg=Tema.PAPEL)
        cuerpo.pack(fill="x", padx=26)
        self._identidad(cuerpo, empleado)
        self._modalidades(cuerpo, empleado)
        self._acciones()
        self.bind("<Control-Return>", lambda _: self.intentar(self.guardar))

    def _identidad(self, cuerpo: tk.Frame, empleado: Empleado | None) -> None:
        self.dni = tk.StringVar(value=empleado.dni if empleado else "")
        self.nombre = tk.StringVar(value=empleado.nombre if empleado else "")
        self.area = tk.StringVar(value=self.servicio.empresa.area_de(empleado.dni) if empleado else "")
        self.campo(cuerpo, "DNI · 8 dígitos" + (" · no editable" if empleado else ""), self.dni, bool(empleado)).focus_set()
        self.campo(cuerpo, "Nombres y apellidos", self.nombre)
        Componentes.texto(cuerpo, "Departamento · puedes escribir uno nuevo", 10, Tema.TENUE).pack(anchor="w", pady=(6, 3))
        ttk.Combobox(cuerpo, textvariable=self.area, values=[d.nombre for d in self.servicio.empresa.departamentos()]).pack(fill="x")

    def _modalidades(self, cuerpo: tk.Frame, empleado: Empleado | None) -> None:
        clases = self.servicio.catalogo.modalidades()
        self.tipo = tk.StringVar(value=empleado.tipo() if empleado else clases[0].etiqueta)
        Componentes.texto(cuerpo, "Modalidad de contratación", 10, Tema.TENUE).pack(anchor="w", pady=(6, 3))
        selector = ttk.Combobox(cuerpo, textvariable=self.tipo, values=[c.etiqueta for c in clases], state="readonly")
        selector.pack(fill="x")
        selector.bind("<<ComboboxSelected>>", lambda e: self.campos_modalidad())
        self.dinamico = tk.Frame(cuerpo, bg=Tema.PAPEL)
        self.dinamico.pack(fill="x", pady=(5, 0))
        self.parametros: dict[str, tk.StringVar] = {}
        self.borradores: dict[str, dict[str, str]] = {}
        self.codigo_actual = ""
        self.campos_modalidad()

    def _acciones(self) -> None:
        acciones = tk.Frame(self, bg=Tema.PAPEL)
        acciones.pack(side="bottom", fill="x", padx=26, pady=13)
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
    def __init__(self, app: "AplicacionEscritorio", dni: str = "", destino=Alcance.GLOBAL) -> None:
        super().__init__(app, "Aplicar aumento", ancho=870, alto=648)
        self.dni = dni
        self.cabecera("Aumento de remuneración", "El aumento modifica el sueldo base, la tarifa o la subvención. El bono del gerente se conserva.")
        cuerpo = tk.Frame(self, bg=Tema.PAPEL)
        cuerpo.pack(fill="x", padx=26)
        empleado = self.servicio.empresa.buscar(dni) if dni else None
        self.area = tk.StringVar(value="Toda la empresa")
        self.selector = SelectorArea(cuerpo, self.servicio.empresa, self.area)
        self.selector.current(self.selector.destinos.index(destino))
        if empleado:
            Componentes.texto(cuerpo, f"{empleado.nombre} · {empleado.dni}", 12, negrita=True).pack(anchor="w", pady=10)
        else:
            Componentes.texto(cuerpo, "Alcance del aumento", 10, Tema.TENUE).pack(anchor="w", pady=(6, 3))
            self.selector.pack(fill="x")
        self.porcentaje = tk.StringVar(value="10")
        self.campo(cuerpo, "Porcentaje de aumento · mayor que 0 y hasta 100", self.porcentaje)
        self.tabla = Tabla(self, (("nombre", "TRABAJADOR", 160), ("unidad", "BASE", 100),
                                ("antes", "ANTERIOR", 105), ("tasa", "TASA", 75),
                                ("despues", "NUEVA", 105), ("cambio", "CAMBIO NETO", 125)), alto=4)
        self.tabla.pack(fill="both", expand=True, padx=26, pady=(14, 5))
        self.resumen = Componentes.texto(self, "", 12, Tema.VERDE, negrita=True)
        self.resumen.pack(anchor="w", padx=26)
        for variable in (self.area, self.porcentaje):
            variable.trace_add("write", lambda *_: self.intentar(self.previsualizar))
        self.intentar(self.previsualizar)
        tk.Label(self, textvariable=self.error, wraplength=780, fg=Tema.ROJO, bg=Tema.PAPEL, justify="left").pack(fill="x", padx=26, pady=12)
        acciones = tk.Frame(self, bg=Tema.PAPEL)
        acciones.pack(side="bottom", fill="x", padx=26, pady=24)
        Componentes.boton(acciones, "Confirmar aumento", lambda: self.intentar(self.aplicar), True).pack(side="right")
        Componentes.boton(acciones, "Cancelar", self.destroy).pack(side="right", padx=10)

    def previsualizar(self):
        self.error.set("")
        self.vista = None
        self.tabla.cargar([])
        self.resumen.configure(text="Revisa el porcentaje y el alcance.")
        v = self.servicio.simular(self.porcentaje.get(), self.dni, self.selector.destino())
        self.tabla.cargar([(f.dni, (f.nombre, f.unidad, Componentes.dinero(f.antes), f"{v.porcentaje:g} %",
                                     Componentes.dinero(f.despues), Componentes.dinero(f.diferencia_neta)))
                           for f in v.filas])
        self.resumen.configure(text=f"Personas afectadas   {len(v.filas)}   ·   Incremento neto mensual   {Componentes.dinero(v.incremento_neto)}")
        self.vista = v

    def aplicar(self) -> None:
        if self.vista is None:
            self.previsualizar()
        v = self.vista
        resumen = f"¿Aplicar {v.porcentaje:g} % a {len(v.filas)} persona(s)?\nIncremento neto mensual de {Componentes.dinero(v.incremento_neto)}."
        if messagebox.askyesno("Confirmar aumento", resumen, parent=self):
            cantidad = self.servicio.confirmar(v)
            self.destroy()
            self.app.mostrar(self.app.seccion)
            self.app.notificar(f"Aumento del {v.porcentaje:g} % aplicado a {cantidad} trabajador(es).")


class DialogoPlanilla(Dialogo):
    def __init__(self, app: "AplicacionEscritorio", planilla: Planilla) -> None:
        super().__init__(app, f"Planilla archivada · {planilla.periodo}", ancho=960, alto=600)
        self.cabecera(f"Planilla {planilla.periodo} · {Componentes.dinero(planilla.total)}", f"{planilla.etiqueta} · {planilla.empresa} · Corte archivado e inmutable")
        tabla = Tabla(self, (("dni", "DNI", 90), ("nombre", "NOMBRE", 170), ("area", "ÁREA", 120),
                             ("tipo", "MODALIDAD", 130), ("bruto", "BRUTO", 110), ("descuento", "DESCUENTO", 110), ("neto", "NETO", 110)))
        tabla.pack(fill="both", expand=True, padx=26, pady=12)
        tabla.cargar([(f.dni, (f.dni, f.nombre, f.area, f.modalidad, Componentes.dinero(f.bruto),
                              Componentes.dinero(f.descuento), Componentes.dinero(f.neto))) for f in planilla.filas])
        acciones = tk.Frame(self, bg=Tema.PAPEL)
        acciones.pack(fill="x", padx=26, pady=13)
        Componentes.boton(acciones, "Exportar CSV", lambda: self.intentar(lambda: app.exportar(planilla, "csv", self))).pack(side="left")
        Componentes.boton(acciones, "Reporte para imprimir", lambda: self.intentar(lambda: app.exportar(planilla, "html", self)), True).pack(side="left", padx=10)
        Componentes.boton(acciones, "Cerrar", self.destroy).pack(side="right")
        tk.Label(self, textvariable=self.error, fg=Tema.ROJO, bg=Tema.PAPEL).pack(fill="x", padx=26)
