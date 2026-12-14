"""Entidades del dominio, validaciones y modalidades extensibles de remuneración."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
from decimal import InvalidOperation
from enum import Enum


class Alcance(Enum):
    GLOBAL = 'global'


Destino = Alcance | str
from typing import Any, ClassVar


class Validacion:
    """Reglas compartidas por la interfaz, la persistencia y el dominio."""

    @staticmethod
    def texto(valor: str, etiqueta: str, maximo: int = 100) -> str:
        texto = " ".join(str(valor).split())
        if not texto or len(texto) > maximo:
            raise ValueError(f"{etiqueta}: escribe entre 1 y {maximo} caracteres.")
        return texto

    @staticmethod
    def dni(valor: str) -> str:
        texto = str(valor).strip()
        if len(texto) != 8 or not texto.isascii() or not texto.isdigit():
            raise ValueError("El DNI debe contener exactamente 8 dígitos.")
        return texto

    @staticmethod
    def numero(valor: Any, etiqueta: str, entero: bool = False) -> Decimal:
        try:
            numero = Decimal(str(valor).strip().replace(",", "."))
        except (TypeError, ValueError, InvalidOperation):
            raise ValueError(f"{etiqueta}: ingresa un número válido.") from None
        if not numero.is_finite() or numero < 0 or numero > 1_000_000_000:
            raise ValueError(f"{etiqueta}: usa un valor entre 0 y 1 000 000 000.")
        if entero and numero != numero.to_integral_value():
            raise ValueError(f"{etiqueta}: usa un número entero.")
        return numero


@dataclass(frozen=True)
class CampoRemuneracion:
    """Metadatos del formulario; cada modalidad declara sus propios campos."""

    clave: str
    etiqueta: str
    ayuda: str
    entero: bool = False


class Empleado(ABC):
    """Identidad encapsulada y contrato polimórfico de remuneración."""

    TASA_DESCUENTO: ClassVar[Decimal] = Decimal("0.13")
    codigo: ClassVar[str]
    etiqueta: ClassVar[str]
    campos: ClassVar[tuple[CampoRemuneracion, ...]]

    def __init__(self, dni: str, nombre: str) -> None:
        self._dni = Validacion.dni(dni)
        self._nombre = Validacion.texto(nombre, "Nombre")

    @property
    def dni(self) -> str:
        return self._dni

    @property
    def nombre(self) -> str:
        return self._nombre

    @abstractmethod
    def calcular_bruto(self) -> Decimal:
        """Calcula la remuneración antes del descuento."""
        ...

    @abstractmethod
    def aumentar(self, porcentaje: Decimal) -> None:
        """Modifica la base remunerativa de esta modalidad."""
        ...

    @abstractmethod
    def parametros(self) -> dict[str, Decimal | int]:
        """Expone una copia de los parámetros para edición y persistencia."""
        ...

    @staticmethod
    def centimos(valor: Decimal | int) -> Decimal:
        return Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)

    def calcular_salario(self) -> Decimal:
        return self.centimos(self.calcular_bruto() * (1 - self.TASA_DESCUENTO))

    def descuento(self) -> Decimal:
        return self.centimos(self.calcular_bruto()) - self.calcular_salario()

    def tipo(self) -> str:
        return self.etiqueta

    def exportar(self) -> dict[str, Any]:
        return {"dni": self.dni, "nombre": self.nombre, "tipo": self.codigo,
                "parametros": self.parametros()}

    def factor_aumento(self, porcentaje: Decimal) -> Decimal:
        return 1 + Validacion.numero(porcentaje, "Porcentaje") / 100


class EmpleadoPlanilla(Empleado):
    codigo = "planilla"
    etiqueta = "En planilla"
    campos = (CampoRemuneracion("sueldo_base", "Sueldo base (S/)", "Remuneración mensual antes del descuento."),)

    def __init__(self, dni: str, nombre: str, sueldo_base: Decimal) -> None:
        super().__init__(dni, nombre)
        self._sueldo_base = Validacion.numero(sueldo_base, "Sueldo base")

    def calcular_bruto(self) -> Decimal:
        return self._sueldo_base

    def aumentar(self, porcentaje: Decimal) -> None:
        self._sueldo_base = Validacion.numero(self.centimos(self._sueldo_base * self.factor_aumento(porcentaje)), "Nuevo sueldo")

    def parametros(self) -> dict[str, Decimal | int]:
        return {"sueldo_base": self._sueldo_base}


class EmpleadoPorHoras(Empleado):
    codigo = "por_horas"
    etiqueta = "Por horas"
    JORNADA = 160
    campos = (
        CampoRemuneracion("horas", "Horas del mes", "Desde la hora 161 se aplica un recargo del 25 %.", True),
        CampoRemuneracion("tarifa_hora", "Tarifa por hora (S/)", "Importe de una hora regular."),
    )

    def __init__(self, dni: str, nombre: str, horas: int, tarifa_hora: Decimal) -> None:
        super().__init__(dni, nombre)
        self._horas = int(Validacion.numero(horas, "Horas", entero=True))
        self._tarifa_hora = Validacion.numero(tarifa_hora, "Tarifa por hora")

    def calcular_bruto(self) -> Decimal:
        ordinarias = min(self._horas, self.JORNADA)
        extras = max(self._horas - self.JORNADA, 0)
        return (ordinarias + Decimal("1.25") * extras) * self._tarifa_hora

    def aumentar(self, porcentaje: Decimal) -> None:
        self._tarifa_hora = Validacion.numero(self.centimos(self._tarifa_hora * self.factor_aumento(porcentaje)), "Nueva tarifa")

    def parametros(self) -> dict[str, Decimal | int]:
        return {"horas": self._horas, "tarifa_hora": self._tarifa_hora}


class Gerente(EmpleadoPlanilla):
    codigo = "gerente"
    etiqueta = "Gerente"
    campos = EmpleadoPlanilla.campos + (CampoRemuneracion("bono", "Bono fijo (S/)", "El aumento no modifica este bono."),)

    def __init__(self, dni: str, nombre: str, sueldo_base: Decimal, bono: Decimal) -> None:
        super().__init__(dni, nombre, sueldo_base)
        self._bono = Validacion.numero(bono, "Bono")

    def calcular_bruto(self) -> Decimal:
        return super().calcular_bruto() + self._bono

    def parametros(self) -> dict[str, Decimal | int]:
        return {**super().parametros(), "bono": self._bono}


class Practicante(Empleado):
    codigo = "practicante"
    etiqueta = "Practicante"
    campos = (CampoRemuneracion("subvencion", "Subvención mensual (S/)", "No se aplica el descuento previsional del 13 %."),)

    def __init__(self, dni: str, nombre: str, subvencion: Decimal) -> None:
        super().__init__(dni, nombre)
        self._subvencion = Validacion.numero(subvencion, "Subvención")

    def calcular_bruto(self) -> Decimal:
        return self._subvencion

    def calcular_salario(self) -> Decimal:
        return self.centimos(self._subvencion)

    def aumentar(self, porcentaje: Decimal) -> None:
        self._subvencion = Validacion.numero(self.centimos(self._subvencion * self.factor_aumento(porcentaje)), "Nueva subvención")

    def parametros(self) -> dict[str, Decimal | int]:
        return {"subvencion": self._subvencion}


class CatalogoModalidades:
    """Registro extensible: evita ramificaciones por tipo en servicios y vistas."""

    def __init__(self) -> None:
        self._clases: dict[str, type[Empleado]] = {}
        for clase in (EmpleadoPlanilla, EmpleadoPorHoras, Gerente, Practicante):
            self.registrar(clase)

    def registrar(self, clase: type[Empleado]) -> None:
        if clase.codigo in self._clases:
            raise ValueError("La modalidad ya está registrada.")
        self._clases[clase.codigo] = clase

    def modalidades(self) -> tuple[type[Empleado], ...]:
        return tuple(self._clases.values())

    def obtener(self, codigo: str) -> type[Empleado]:
        try:
            return self._clases[codigo]
        except KeyError:
            raise ValueError(f"Modalidad desconocida: {codigo}") from None

    def crear(self, datos: dict[str, Any]) -> Empleado:
        clase = self.obtener(datos["tipo"])
        parametros = {campo.clave: datos["parametros"][campo.clave] for campo in clase.campos}
        return clase(datos["dni"], datos["nombre"], **parametros)


class Departamento:
    """Agregación de empleados con colección protegida."""

    def __init__(self, nombre: str) -> None:
        self.nombre = Validacion.texto(nombre, "Departamento", 60)
        self._empleados: list[Empleado] = []

    def agregar(self, empleado: Empleado) -> None:
        self._empleados.append(empleado)

    def empleados(self) -> list[Empleado]:
        return list(self._empleados)

    def retirar(self, dni: str) -> Empleado | None:
        for empleado in self._empleados:
            if empleado.dni == dni:
                self._empleados.remove(empleado)
                return empleado
        return None


class Empresa:
    """Raíz del agregado: departamentos propios e identidad única por DNI."""

    def __init__(self, razon_social: str = "Comercial Huamanga S.A.C.", revision: int = 0) -> None:
        self.razon_social = Validacion.texto(razon_social, "Razón social", 120)
        self.revision = revision
        self._departamentos: dict[str, Departamento] = {}

    def crear_departamento(self, nombre: str) -> Departamento:
        nombre = Validacion.texto(nombre, "Departamento", 60)
        clave = nombre.casefold()
        if clave not in self._departamentos:
            self._departamentos[clave] = Departamento(nombre)
        return self._departamentos[clave]

    def departamentos(self) -> list[Departamento]:
        return list(self._departamentos.values())

    def registrar(self, area: str, empleado: Empleado) -> bool:
        if self.buscar(empleado.dni) is not None:
            return False
        self.crear_departamento(area).agregar(empleado)
        return True

    def todos(self) -> list[Empleado]:
        return [e for d in self.departamentos() for e in d.empleados()]

    def buscar(self, dni: str) -> Empleado | None:
        return next((e for e in self.todos() if e.dni == dni), None)

    def aumentar_sueldo(self, dni: str, porcentaje: Decimal) -> bool:
        empleado = self.buscar(dni)
        if empleado is None:
            return False
        empleado.aumentar(porcentaje)
        return True

    def area_de(self, dni: str) -> str:
        return next((d.nombre for d in self.departamentos() if any(e.dni == dni for e in d.empleados())), "")

    def grupos(self, destino: Destino = Alcance.GLOBAL):
        for departamento in self.departamentos():
            if destino is Alcance.GLOBAL or not destino or departamento.nombre.casefold() == destino.casefold():
                yield departamento.nombre, departamento.empleados()

    def listar_por_area(self, area: str) -> list[Empleado]:
        departamento = self._departamentos.get(area.casefold())
        return departamento.empleados() if departamento else []

    def eliminar(self, dni: str) -> bool:
        return any(d.retirar(dni) is not None for d in self.departamentos())

    def reemplazar(self, dni: str, area: str, empleado: Empleado) -> None:
        if empleado.dni != dni or self.buscar(dni) is None:
            raise ValueError("No se puede cambiar el DNI ni editar un empleado inexistente.")
        destino = self.crear_departamento(area)
        self.eliminar(dni)
        destino.agregar(empleado)

    def renombrar_departamento(self, actual: str, nuevo: str) -> None:
        nuevo = Validacion.texto(nuevo, "Departamento", 60)
        clave = actual.casefold()
        if clave not in self._departamentos:
            raise ValueError("El departamento ya no existe.")
        if nuevo.casefold() != clave and nuevo.casefold() in self._departamentos:
            raise ValueError("Ya existe un departamento con ese nombre.")
        departamento = self._departamentos.pop(clave)
        departamento.nombre = nuevo
        self._departamentos[nuevo.casefold()] = departamento

    def eliminar_departamento(self, nombre: str) -> None:
        departamento = self._departamentos.get(nombre.casefold())
        if departamento is None:
            raise ValueError("El departamento ya no existe.")
        if departamento.empleados():
            raise ValueError("Traslada o elimina a sus empleados antes de eliminar el departamento.")
        del self._departamentos[nombre.casefold()]
