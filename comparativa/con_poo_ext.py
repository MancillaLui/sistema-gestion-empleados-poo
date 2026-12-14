# Sistema de gestión de empleados - versión CON POO
from abc import ABC, abstractmethod

from decimal import Decimal, ROUND_HALF_EVEN, InvalidOperation

TASA_DESCUENTO = Decimal("0.13")  # valor ilustrativo de descuento previsional


def importe(valor):
    try:
        x = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError("Número inválido") from None
    if not x.is_finite() or not 0 <= x <= 1_000_000_000:
        raise ValueError("Fuera de intervalo")
    return x


def centimos(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


def incrementar(base, porcentaje):
    tasa = importe(porcentaje)
    if not 0 < tasa <= 100:
        raise ValueError("Porcentaje inválido")
    return importe(centimos(base * (1 + tasa / 100)))


def identidad(dni, nombre):
    if len(dni) != 8 or not dni.isascii() or not dni.isdigit() or not nombre.strip():
        raise ValueError("Identidad inválida")


def jornada(horas):
    valor = importe(horas)
    if valor != int(valor):
        raise ValueError("Horas inválidas")
    return int(valor)


class Empleado(ABC):
    """Clase abstracta: define lo común a todo empleado."""

    def __init__(self, dni: str, nombre: str):
        identidad(dni, nombre)
        self._dni = dni
        self._nombre = nombre

    @property
    def dni(self) -> str:
        return self._dni

    @property
    def nombre(self) -> str:
        return self._nombre

    @abstractmethod
    def calcular_bruto(self) -> Decimal:
        ...

    @abstractmethod
    def aumentar(self, porcentaje: Decimal) -> None:
        ...

    def calcular_salario(self) -> Decimal:
        return centimos(self.calcular_bruto() * (1 - TASA_DESCUENTO))

    def tipo(self) -> str:
        return self.__class__.__name__


class EmpleadoPlanilla(Empleado):
    def __init__(self, dni, nombre, sueldo_base: Decimal):
        super().__init__(dni, nombre)
        self._sueldo_base = importe(sueldo_base)

    def calcular_bruto(self) -> Decimal:
        return self._sueldo_base

    def aumentar(self, porcentaje: Decimal) -> None:
        self._sueldo_base = incrementar(self._sueldo_base, porcentaje)


class EmpleadoPorHoras(Empleado):
    JORNADA = 160

    def __init__(self, dni, nombre, horas: int, tarifa_hora: Decimal):
        super().__init__(dni, nombre)
        self._horas = jornada(horas)
        self._tarifa_hora = importe(tarifa_hora)

    def calcular_bruto(self) -> Decimal:
        normales = min(self._horas, self.JORNADA)
        extras = max(self._horas - self.JORNADA, 0)
        return (normales + extras * Decimal("1.25")) * self._tarifa_hora

    def aumentar(self, porcentaje: Decimal) -> None:
        self._tarifa_hora = incrementar(self._tarifa_hora, porcentaje)


class Gerente(EmpleadoPlanilla):
    def __init__(self, dni, nombre, sueldo_base: Decimal, bono: Decimal):
        super().__init__(dni, nombre, sueldo_base)
        self._bono = importe(bono)

    def calcular_bruto(self) -> Decimal:
        return super().calcular_bruto() + self._bono


class Practicante(Empleado):
    def __init__(self, dni, nombre, subvencion):
        super().__init__(dni, nombre)
        self._subvencion = importe(subvencion)

    def calcular_bruto(self):
        return self._subvencion

    def calcular_salario(self):
        return centimos(self._subvencion)

    def aumentar(self, porcentaje):
        self._subvencion = incrementar(self._subvencion, porcentaje)


class Departamento:
    """Agrupa empleados (agregación)."""

    def __init__(self, nombre: str):
        self.nombre = nombre
        self._empleados: list[Empleado] = []

    def agregar(self, empleado: Empleado) -> None:
        self._empleados.append(empleado)

    def empleados(self) -> list[Empleado]:
        return list(self._empleados)


class Empresa:
    """Crea y contiene sus departamentos (composición)."""

    def __init__(self, razon_social: str):
        self.razon_social = razon_social
        self._departamentos: dict[str, Departamento] = {}

    def crear_departamento(self, nombre: str) -> Departamento:
        if not nombre.strip():
            raise ValueError("Área vacía")
        return self._departamentos.setdefault(nombre.strip().casefold(), Departamento(nombre))

    def listar_por_area(self, area: str) -> list[Empleado]:
        departamento = self._departamentos.get(area.strip().casefold())
        return departamento.empleados() if departamento else []

    def registrar(self, area: str, empleado: Empleado) -> bool:
        if self.buscar(empleado.dni):
            return False
        self.crear_departamento(area).agregar(empleado)
        return True

    def todos(self) -> list[Empleado]:
        return [e for d in self._departamentos.values() for e in d.empleados()]

    def buscar(self, dni: str):
        return next((e for e in self.todos() if e.dni == dni), None)


class GestorPlanilla:
    """Usa empleados de forma temporal (dependencia)."""

    def generar(self, empleados: list[Empleado]) -> Decimal:
        total = Decimal("0.00")
        for e in empleados:
            neto = e.calcular_salario()  # polimorfismo
            print(f"{e.dni} | {e.nombre:<16} | {e.tipo():<16} | S/ {neto:>9.2f}")
            total += neto
        print(f"Total planilla: S/ {total:.2f}")
        return total


if __name__ == "__main__":
    empresa = Empresa("Comercial Huamanga S.A.C.")
    empresa.registrar("Ventas", EmpleadoPlanilla("70123456", "Ana Quispe", 2500))
    empresa.registrar("Soporte", EmpleadoPorHoras("71234567", "Luis Huamán", 170, 15))
    empresa.registrar("Ventas", Gerente("72345678", "Rosa Cárdenas", 6000, 1500))
    empresa.buscar("70123456").aumentar(10)
    empresa.registrar("Soporte", Practicante("73456789", "José Rojas", 1025))
    GestorPlanilla().generar(empresa.todos())
