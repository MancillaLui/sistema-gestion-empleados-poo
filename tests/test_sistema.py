"""Pruebas de requisitos, arquitectura POO y operaciones de escritorio."""

import ast
import csv
from dataclasses import FrozenInstanceError
import inspect
from pathlib import Path
import sqlite3
from typing import Any

import pytest
from decimal import Decimal

from src.aplicacion import ServicioEmpleados
from src.modelos import (CatalogoModalidades, Empleado, EmpleadoPlanilla, EmpleadoPorHoras,
                         Empresa, Gerente, Practicante, Validacion)
from src.planillas import ExportadorPlanilla, GestorPlanilla, Reloj
from src.repositorio import ConflictoEdicion, RepositorioSQLite


class BaseCaso:
    @pytest.fixture(autouse=True)
    def preparar(self, tmp_path: Path) -> None:
        self.carpeta = tmp_path
        self.catalogo = CatalogoModalidades()
        self.ruta = tmp_path / "empresa.sqlite3"
        self.repositorio = RepositorioSQLite(self.ruta, self.catalogo)
        self.servicio = ServicioEmpleados(self.repositorio, self.catalogo)

    def datos(self, tipo: str = "planilla", dni: str = "70123456", nombre: str = "Ana Quispe", **parametros: Any) -> dict[str, Any]:
        return {"dni": dni, "nombre": nombre, "tipo": tipo, "parametros": parametros or {"sueldo_base": 2500}}

    def agregar(self, tipo: str = "planilla", area: str = "Ventas", **parametros: Any) -> Empleado:
        self.servicio.registrar(area, self.datos(tipo, **parametros))
        return self.servicio.empresa.buscar("70123456")

    def ejemplo(self) -> None:
        self.servicio.cargar_demostracion()

    def planilla(self) -> Any:
        return self.servicio.planilla("2026-12")


class TestRequisitos(BaseCaso):
    def test_P01_registro(self) -> None:
        empresa = Empresa()
        assert empresa.registrar("Ventas", EmpleadoPlanilla("70123456", "Ana Quispe", 2500)) is True

    def test_P02_duplicado_entre_departamentos(self) -> None:
        self.agregar()
        with pytest.raises(ValueError, match="DNI"):
            self.servicio.registrar("Soporte", self.datos(sueldo_base=6000))
        assert len(self.repositorio.cargar().todos()) == 1

    def test_P03_buscar_existente(self) -> None:
        self.agregar()
        assert self.servicio.empresa.buscar("70123456").nombre == "Ana Quispe"

    def test_P04_buscar_inexistente(self) -> None:
        assert self.servicio.empresa.buscar("99999999") is None

    def test_P05_planilla(self) -> None:
        assert self.agregar().calcular_salario() == 2175

    def test_P06_159_horas(self) -> None:
        assert self.agregar("por_horas", horas=159, tarifa_hora=15).calcular_salario() == Decimal("2074.95")

    def test_P07_160_horas(self) -> None:
        assert self.agregar("por_horas", horas=160, tarifa_hora=15).calcular_salario() == 2088

    def test_P08_161_horas(self) -> None:
        assert self.agregar("por_horas", horas=161, tarifa_hora=15).calcular_salario() == Decimal("2104.31")

    def test_P09_gerente(self) -> None:
        assert self.agregar("gerente", sueldo_base=6000, bono=1500).calcular_salario() == 6525

    def test_P10_aumento_planilla(self) -> None:
        self.agregar()
        assert self.servicio.aumentar(10, dni="70123456") == 1
        assert self.servicio.empresa.buscar("70123456").calcular_salario() == Decimal("2392.50")

    def test_P11_aumento_cero_dominio(self) -> None:
        empleado = self.agregar()
        empleado.aumentar(0)
        assert empleado.calcular_salario() == 2175

    def test_P12_aumento_horas(self) -> None:
        self.agregar("por_horas", horas=170, tarifa_hora=15)
        self.servicio.aumentar(10, dni="70123456")
        assert self.servicio.empresa.buscar("70123456").calcular_salario() == Decimal("2476.24")

    def test_P13_aumento_inexistente(self) -> None:
        assert self.servicio.empresa.aumentar_sueldo("99999999", 10) is False
        with pytest.raises(ValueError, match="No hay empleados"):
            self.servicio.aumentar(10, dni="99999999")

    def test_P14_listar_ventas(self) -> None:
        self.ejemplo()
        assert len(self.servicio.empresa.listar_por_area("Ventas")) == 2

    def test_P15_listar_vacia(self) -> None:
        assert self.servicio.empresa.listar_por_area("Logística") == []

    def test_P16_planilla_vacia(self) -> None:
        assert self.planilla().total == 0

    def test_P17_total_consolidado(self) -> None:
        self.ejemplo()
        self.servicio.eliminar("73456789")
        assert self.planilla().total == Decimal("11168.62")

    def test_P18_practicante(self) -> None:
        assert self.agregar("practicante", subvencion=1025).calcular_salario() == 1025

    def test_P19_aumento_practicante(self) -> None:
        self.agregar("practicante", subvencion=1025)
        self.servicio.aumentar(10, dni="70123456")
        assert self.servicio.empresa.buscar("70123456").calcular_salario() == Decimal("1127.50")

    def test_P20_total_con_practicante(self) -> None:
        self.ejemplo()
        assert self.planilla().total == Decimal("12193.62")


class TestPilares(BaseCaso):
    def test_clase_abstracta(self) -> None:
        with pytest.raises(TypeError):
            Empleado("12345678", "Test")

    @pytest.mark.parametrize("propiedad", ["dni", "nombre"])
    def test_propiedades_solo_lectura(self, propiedad: str) -> None:
        with pytest.raises(AttributeError):
            setattr(EmpleadoPlanilla("12345678", "Test", 1000), propiedad, "Otro")

    def test_colecciones_son_copias(self) -> None:
        self.agregar()
        empresa = self.servicio.empresa
        departamento = empresa.crear_departamento("Ventas")
        departamento.empleados().clear()
        empresa.departamentos().clear()
        empresa.todos().clear()
        empresa.listar_por_area("Ventas").clear()
        assert empresa.buscar("70123456") is not None

    def test_gerente_hereda_aumento_y_conserva_bono(self) -> None:
        assert Gerente.aumentar is EmpleadoPlanilla.aumentar
        gerente = Gerente("12345678", "Test", 6000, 1500)
        gerente.aumentar(10)
        assert gerente.calcular_salario() == 7047
        assert gerente.parametros()["bono"] == 1500

    def test_modalidad_nueva_sin_cambiar_gestor(self) -> None:
        class Becario(Practicante):
            codigo = "becario"
            etiqueta = "Becario externo"

        self.catalogo.registrar(Becario)
        self.servicio.registrar("Formación", self.datos("becario", subvencion=500))
        assert self.planilla().total == 500
        assert self.repositorio.cargar().buscar("70123456").tipo() == "Becario externo"

    def test_gestor_no_discrimina_modalidad(self) -> None:
        arbol = ast.parse(inspect.getsource(GestorPlanilla))
        assert not any(isinstance(n, ast.Name) and n.id == "isinstance" for n in ast.walk(arbol))
        assert not any(isinstance(n, ast.Attribute) and n.attr == "codigo" for n in ast.walk(arbol))

    def test_parametros_son_copias(self) -> None:
        empleado = self.agregar()
        empleado.parametros()["sueldo_base"] = 1
        assert empleado.calcular_salario() == 2175


class TestValidacion(BaseCaso):
    @pytest.mark.parametrize("dni", ["", "123", "123456789", "abcdefgh", "１２３４５６７８", "1234 678"])
    def test_rechaza_dni_invalido(self, dni: str) -> None:
        with pytest.raises(ValueError, match="DNI"):
            EmpleadoPlanilla(dni, "Test", 1000)

    @pytest.mark.parametrize("valor", [-1, "abc", "nan", "inf", "-inf", 1e20, ""])
    def test_rechaza_importes_invalidos(self, valor: Any) -> None:
        with pytest.raises(ValueError):
            EmpleadoPlanilla("12345678", "Test", valor)

    def test_rechaza_horas_fraccionarias(self) -> None:
        with pytest.raises(ValueError, match="entero"):
            EmpleadoPorHoras("12345678", "Test", 1.5, 15)

    def test_acepta_coma_decimal_y_cero(self) -> None:
        assert Validacion.numero("15,50", "Tarifa") == Decimal("15.5")
        assert Practicante("00123456", "Test", 0).calcular_salario() == 0

    @pytest.mark.parametrize("periodo", ["2026-13", "2026-00", "2026-1", "diciembre", "", "26-12"])
    def test_periodo_invalido(self, periodo: str) -> None:
        with pytest.raises(ValueError, match="período"):
            self.servicio.planilla(periodo)

    @pytest.mark.parametrize("porcentaje", [-10, 0, 101, "nan", "inf"])
    def test_limites_aumento_interfaz(self, porcentaje: Any) -> None:
        self.agregar()
        with pytest.raises(ValueError):
            self.servicio.aumentar(porcentaje)
        assert self.repositorio.cargar().buscar("70123456").calcular_salario() == 2175

    def test_rechaza_nombre_vacio(self) -> None:
        with pytest.raises(ValueError):
            EmpleadoPlanilla("12345678", "  ", 1000)


class TestGestionPersistencia(BaseCaso):
    def test_reabrir_recupera_todas_modalidades(self) -> None:
        self.ejemplo()
        otra = ServicioEmpleados(RepositorioSQLite(self.ruta, CatalogoModalidades()), CatalogoModalidades())
        assert otra.planilla("2026-12").total == Decimal("12193.62")
        assert len(otra.empresa.todos()) == 4

    def test_editar_cambia_modalidad_y_departamento(self) -> None:
        self.agregar()
        self.servicio.editar("70123456", "Formación", self.datos("practicante", nombre="Ana Actualizada", subvencion=1100))
        empleado = self.repositorio.cargar().buscar("70123456")
        assert isinstance(empleado, Practicante)
        assert empleado.nombre == "Ana Actualizada"
        assert empleado.calcular_salario() == 1100
        assert self.servicio.empresa.listar_por_area("Ventas") == []

    def test_dni_no_puede_cambiar_al_editar(self) -> None:
        self.agregar()
        with pytest.raises(ValueError):
            self.servicio.editar("70123456", "Ventas", self.datos(dni="99999999", sueldo_base=3000))
        assert self.repositorio.cargar().buscar("70123456") is not None

    def test_borrar_empleado_y_auditar(self) -> None:
        self.agregar()
        self.servicio.eliminar("70123456")
        assert self.repositorio.cargar().todos() == []
        assert self.repositorio.historial()[0]["accion"] == "Empleado eliminado"

    def test_departamento_sin_duplicados_por_mayusculas(self) -> None:
        self.servicio.crear_departamento("Ventas")
        with pytest.raises(ValueError):
            self.servicio.crear_departamento(" ventas ")

    def test_renombrar_departamento_conserva_empleados(self) -> None:
        self.agregar()
        self.servicio.renombrar_departamento("Ventas", "Comercial")
        assert self.repositorio.cargar().area_de("70123456") == "Comercial"

    def test_no_elimina_departamento_ocupado(self) -> None:
        self.agregar()
        with pytest.raises(ValueError):
            self.servicio.eliminar_departamento("Ventas")
        assert len(self.repositorio.cargar().todos()) == 1

    def test_eliminar_departamento_vacio(self) -> None:
        self.servicio.crear_departamento("Logística")
        self.servicio.eliminar_departamento("Logística")
        assert self.repositorio.cargar().departamentos() == []

    def test_aumento_area_no_afecta_otra(self) -> None:
        self.ejemplo()
        neto = self.servicio.empresa.buscar("71234567").calcular_salario()
        assert self.servicio.aumentar(10, area="Ventas") == 2
        assert self.servicio.empresa.buscar("71234567").calcular_salario() == neto

    def test_aumento_global(self) -> None:
        self.ejemplo()
        assert self.servicio.aumentar(10) == 4
        assert self.servicio.empresa.buscar("73456789").calcular_salario() == Decimal("1127.5")

    def test_filtros_combinados(self) -> None:
        self.ejemplo()
        assert [e.nombre for e in self.servicio.filtrar("rosa", "Ventas", "gerente")] == ["Rosa Cárdenas"]
        assert self.servicio.filtrar("rosa", "Soporte") == []
        assert len(self.servicio.filtrar("70123456")) == 1

    def test_configuracion_persistente(self) -> None:
        self.servicio.configurar("Mi nueva empresa")
        assert self.repositorio.cargar().razon_social == "Mi nueva empresa"

    def test_conflicto_entre_dos_ventanas(self) -> None:
        segunda = ServicioEmpleados(self.repositorio, self.catalogo)
        self.agregar()
        with pytest.raises(ValueError, match="otra ventana"):
            segunda.crear_departamento("Logística")
        assert len(self.repositorio.cargar().todos()) == 1

    def test_conflicto_repositorio(self) -> None:
        antigua = self.repositorio.cargar()
        self.agregar()
        with pytest.raises(ConflictoEdicion):
            self.repositorio.guardar(antigua, "Prueba", "No se debe guardar")
        assert len(self.repositorio.cargar().todos()) == 1

    def test_transaccion_revierte_error_sql(self) -> None:
        self.agregar()
        revision = self.servicio.empresa.revision
        with sqlite3.connect(self.ruta) as conexion:
            conexion.execute("CREATE TRIGGER bloquear BEFORE INSERT ON actividad BEGIN SELECT RAISE(ABORT,'prueba'); END")
        with pytest.raises(sqlite3.IntegrityError):
            self.servicio.crear_departamento("Nuevo")
        recargada = self.repositorio.cargar()
        assert recargada.revision == revision
        assert len(recargada.todos()) == 1
        assert all(d.nombre != "Nuevo" for d in recargada.departamentos())

    def test_copia_seguridad_recuperable(self) -> None:
        self.ejemplo()
        destino = self.carpeta / "copia.sqlite3"
        self.repositorio.respaldo(destino)
        copia = RepositorioSQLite(destino, self.catalogo)
        assert len(copia.cargar().todos()) == 4

    def test_respaldo_no_sobrescribe_base_activa(self) -> None:
        with pytest.raises(ValueError):
            self.repositorio.respaldo(self.ruta)

    def test_demo_no_sobrescribe_empleados(self) -> None:
        self.agregar()
        with pytest.raises(ValueError):
            self.servicio.cargar_demostracion()
        assert len(self.repositorio.cargar().todos()) == 1


class TestPlanillasReportes(BaseCaso):
    def test_planilla_guardada_es_inmutable(self) -> None:
        self.ejemplo()
        planilla = self.planilla()
        identificador = self.repositorio.guardar_planilla(planilla)
        self.servicio.aumentar(10)
        self.servicio.eliminar("70123456")
        historica = self.repositorio.obtener_planilla(identificador)
        assert historica.total == Decimal("12193.62")
        assert len(historica.filas) == 4
        assert historica == planilla
        with pytest.raises(FrozenInstanceError):
            historica.filas[0].neto = 1

    def test_no_archiva_vacia(self) -> None:
        with pytest.raises(ValueError, match="vacía"):
            self.repositorio.guardar_planilla(self.planilla())

    def test_no_archiva_duplicado_identico(self) -> None:
        self.ejemplo()
        self.repositorio.guardar_planilla(self.planilla())
        with pytest.raises(ValueError, match="idéntica"):
            self.repositorio.guardar_planilla(self.planilla())

    def test_no_archiva_planilla_desactualizada(self) -> None:
        self.ejemplo()
        antigua = self.planilla()
        self.servicio.aumentar(10)
        with pytest.raises(ConflictoEdicion):
            self.repositorio.guardar_planilla(antigua)

    def test_version_nueva_mismo_periodo(self) -> None:
        self.ejemplo()
        self.repositorio.guardar_planilla(self.planilla())
        self.servicio.aumentar(10)
        self.repositorio.guardar_planilla(self.planilla())
        assert len(self.repositorio.planillas()) == 2

    def test_exportar_csv_utf8_y_totales(self) -> None:
        self.ejemplo()
        ruta = self.carpeta / "planilla.csv"
        ExportadorPlanilla().csv(self.planilla(), ruta)
        with ruta.open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.reader(archivo, delimiter=";"))
        assert len(filas) == 6
        assert filas[-1][-1] == "12193.62"
        assert any("Rosa Cárdenas" in fila for fila in filas)

    def test_html_escapa_datos(self) -> None:
        self.servicio.registrar("<Área>", self.datos(nombre="<script>alert(1)</script>", sueldo_base=2500))
        ruta = self.carpeta / "planilla.html"
        ExportadorPlanilla().html(self.planilla(), ruta)
        texto = ruta.read_text(encoding="utf-8")
        assert "<script>" not in texto
        assert "&lt;script&gt;" in texto
        assert "&lt;Área&gt;" in texto
        assert "@page" in texto

    @pytest.mark.parametrize("texto", ["=1+1", "+SUM(A1)", "-1+2", "@algo", "  =1"])
    def test_csv_evade_formulas(self, texto: str) -> None:
        assert ExportadorPlanilla.celda(texto).startswith("'")

    def test_totales_cuadran_y_practicante_sin_descuento(self) -> None:
        self.ejemplo()
        planilla = self.planilla()
        assert round(planilla.bruto - planilla.descuentos, 2) == planilla.total
        practicante = next(f for f in planilla.filas if f.dni == "73456789")
        assert practicante.descuento == 0

    def test_periodo_no_altera_importes(self) -> None:
        self.ejemplo()
        assert self.servicio.planilla("2026-11").total == self.servicio.planilla("2026-12").total

    @pytest.mark.parametrize("sueldo", [0.005, 2.675, 1025.005, 12.345])
    def test_redondeo_cuadra_por_fila(self, sueldo: float) -> None:
        self.agregar(sueldo_base=sueldo)
        fila = self.planilla().filas[0]
        assert round(fila.bruto - fila.descuento, 2) == fila.neto

    def test_planilla_inexistente(self) -> None:
        with pytest.raises(ValueError):
            self.repositorio.obtener_planilla(99999)


class TestInterfaz(BaseCaso):
    def test_navegacion_dialogos_registro_y_edicion(self, raiz) -> None:
        from src.interfaz import AplicacionEscritorio, DialogoAumento, DialogoEmpleado, DialogoPlanilla

        app = raiz
        app.servicio = self.servicio
        app.ruta_datos = self.ruta
        app.mostrar("resumen")
        manejador = app.report_callback_exception
        app.withdraw()
        errores = []
        app.report_callback_exception = lambda *args: errores.append(args)
        try:
            # Validar también el espacio disponible en el tamaño mínimo admitido.
            app.geometry("1100x760")
            app.deiconify()
            app.update()
            self._validar_botones(app)
            self.ejemplo()
            for seccion in app.VISTAS:
                app.mostrar(seccion)
                app.update()
                assert app.vista.winfo_exists()
                self._validar_botones(app)
            for empleado in self.servicio.empresa.todos():
                dialogo = DialogoEmpleado(app, empleado)
                app.update()
                assert set(dialogo.parametros) == set(empleado.parametros())
                dialogo.destroy()
            for dialogo in (DialogoAumento(app), DialogoPlanilla(app, self.planilla())):
                app.update()
                dialogo.destroy()
            formulario = DialogoEmpleado(app)
            formulario.dni.set("00123456")
            formulario.nombre.set("María Pérez")
            formulario.area.set("Administración")
            formulario.parametros["sueldo_base"].set("3000")
            formulario.guardar()
            assert self.repositorio.cargar().buscar("00123456").calcular_salario() == 2610
            editar = DialogoEmpleado(app, self.servicio.empresa.buscar("00123456"))
            editar.tipo.set("Practicante")
            editar.campos_modalidad()
            editar.parametros["subvencion"].set("1100")
            editar.guardar()
            assert self.repositorio.cargar().buscar("00123456").calcular_salario() == 1100
            assert errores == []
        finally:
            app.report_callback_exception = manejador

    def _validar_botones(self, app: Any) -> None:
        pendientes = [app.vista]
        while pendientes:
            widget = pendientes.pop()
            pendientes.extend(widget.winfo_children())
            if widget.winfo_class() == "Button":
                assert widget.winfo_ismapped(), widget.cget("text")
                assert widget.winfo_rooty() + widget.winfo_height() <= app.winfo_rooty() + app.winfo_height() - 30
