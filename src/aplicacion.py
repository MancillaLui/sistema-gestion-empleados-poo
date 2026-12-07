"""Casos de uso; la interfaz depende de este servicio, no de SQL."""

from collections.abc import Callable
from typing import Any

from .modelos import CatalogoModalidades, Empleado, Empresa, Validacion
from .planillas import GestorPlanilla, Planilla
from .repositorio import RepositorioEmpresa


class ServicioEmpleados:
    """Coordina operaciones atómicas mediante un repositorio intercambiable."""

    def __init__(self, repositorio: RepositorioEmpresa, catalogo: CatalogoModalidades) -> None:
        self.repositorio = repositorio
        self.catalogo = catalogo
        self.empresa = repositorio.cargar()

    def actualizar(self) -> None:
        self.empresa = self.repositorio.cargar()

    def _ejecutar(self, accion: str, detalle: str, operacion: Callable[[Empresa], None]) -> None:
        # Una copia del agregado permite descartar cambios si la operación falla.
        empresa = self.repositorio.cargar()
        if empresa.revision != self.empresa.revision:
            self.actualizar()
            raise ValueError("Los datos cambiaron en otra ventana. Revisa los datos e inténtalo de nuevo.")
        operacion(empresa)
        self.repositorio.guardar(empresa, accion, detalle)
        self.empresa = empresa

    def registrar(self, area: str, datos: dict[str, Any]) -> None:
        empleado = self.catalogo.crear(datos)

        def operacion(empresa: Empresa) -> None:
            if not empresa.registrar(area, empleado):
                raise ValueError("Ese DNI ya está registrado en la empresa.")

        self._ejecutar("Empleado registrado", f"{empleado.dni} · {empleado.nombre}", operacion)

    def editar(self, dni: str, area: str, datos: dict[str, Any]) -> None:
        empleado = self.catalogo.crear(datos)
        self._ejecutar("Empleado actualizado", f"{dni} · {empleado.nombre}",
                       lambda empresa: empresa.reemplazar(dni, area, empleado))

    def eliminar(self, dni: str) -> None:
        def operacion(empresa: Empresa) -> None:
            if not empresa.eliminar(dni):
                raise ValueError("El empleado ya no existe.")

        self._ejecutar("Empleado eliminado", dni, operacion)

    def crear_departamento(self, nombre: str) -> None:
        nombre = Validacion.texto(nombre, "Departamento", 60)

        def operacion(empresa: Empresa) -> None:
            if any(d.nombre.casefold() == nombre.casefold() for d in empresa.departamentos()):
                raise ValueError("Ya existe un departamento con ese nombre.")
            empresa.crear_departamento(nombre)

        self._ejecutar("Departamento creado", nombre, operacion)

    def renombrar_departamento(self, actual: str, nuevo: str) -> None:
        self._ejecutar("Departamento renombrado", f"{actual} → {nuevo}",
                       lambda empresa: empresa.renombrar_departamento(actual, nuevo))

    def eliminar_departamento(self, nombre: str) -> None:
        self._ejecutar("Departamento eliminado", nombre, lambda empresa: empresa.eliminar_departamento(nombre))

    def configurar(self, razon_social: str) -> None:
        razon_social = Validacion.texto(razon_social, "Razón social", 120)

        def operacion(empresa: Empresa) -> None:
            empresa.razon_social = razon_social

        self._ejecutar("Empresa actualizada", razon_social, operacion)

    def filtrar(self, texto: str = "", area: str = "", modalidad: str = "") -> list[Empleado]:
        consulta = texto.strip().casefold()
        empleados = self.empresa.listar_por_area(area) if area else self.empresa.todos()
        return sorted((e for e in empleados if (not modalidad or e.codigo == modalidad)
                       and (consulta in e.dni or consulta in e.nombre.casefold())), key=lambda e: e.nombre.casefold())

    def aumentar(self, porcentaje: float, dni: str = "", area: str = "") -> int:
        porcentaje = Validacion.numero(porcentaje, "Porcentaje")
        if porcentaje <= 0 or porcentaje > 100:
            raise ValueError("Para registrar un aumento usa un porcentaje mayor que 0 y hasta 100.")
        cantidad = 0

        def operacion(empresa: Empresa) -> None:
            nonlocal cantidad
            empleados = [empresa.buscar(dni)] if dni else (empresa.listar_por_area(area) if area else empresa.todos())
            if not empleados or empleados == [None]:
                raise ValueError("No hay empleados en el alcance seleccionado.")
            for empleado in empleados:
                empleado.aumentar(porcentaje)
            cantidad = len(empleados)

        self._ejecutar("Aumento aplicado", f"{porcentaje:g} % · {dni or area or 'Toda la empresa'}", operacion)
        return cantidad

    def planilla(self, periodo: str, area: str = "") -> Planilla:
        return GestorPlanilla().generar(self.empresa, periodo, area)

    def cargar_demostracion(self) -> None:
        def operacion(empresa: Empresa) -> None:
            if empresa.todos():
                raise ValueError("La demostración solo puede cargarse en una empresa sin empleados.")
            for area, datos in self.datos_demostracion():
                empresa.registrar(area, self.catalogo.crear(datos))

        self._ejecutar("Demostración cargada", "Cuatro empleados ficticios; Ana incluye aumento del 10 %.", operacion)

    def datos_demostracion(self) -> tuple[tuple[str, dict[str, Any]], ...]:
        return (
            ("Ventas", {"dni": "70123456", "nombre": "Ana Quispe", "tipo": "planilla", "parametros": {"sueldo_base": 2750}}),
            ("Soporte", {"dni": "71234567", "nombre": "Luis Huamán", "tipo": "por_horas", "parametros": {"horas": 170, "tarifa_hora": 15}}),
            ("Ventas", {"dni": "72345678", "nombre": "Rosa Cárdenas", "tipo": "gerente", "parametros": {"sueldo_base": 6000, "bono": 1500}}),
            ("Soporte", {"dni": "73456789", "nombre": "José Rojas", "tipo": "practicante", "parametros": {"subvencion": 1025}}),
        )
