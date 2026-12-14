# Sistema de gestión de empleados - versión CON POO
from abc import ABC, abstractmethod

TASA_DESCUENTO = 0.13  # valor ilustrativo de descuento previsional


class Empleado(ABC):
    """Clase abstracta: define lo común a todo empleado."""

    def __init__(self, dni: str, nombre: str):
        self._dni = dni
        self._nombre = nombre

    @property
    def dni(self) -> str:
        return self._dni

    @property
    def nombre(self) -> str:
        return self._nombre

    @abstractmethod
    def calcular_bruto(self) -> float:
        ...

    @abstractmethod
    def aumentar(self, porcentaje: float) -> None:
        ...

    def calcular_salario(self) -> float:
        return round(self.calcular_bruto() * (1 - TASA_DESCUENTO), 2)

    def tipo(self) -> str:
        return self.__class__.__name__


class EmpleadoPlanilla(Empleado):
    def __init__(self, dni, nombre, sueldo_base: float):
        super().__init__(dni, nombre)
        self._sueldo_base = sueldo_base

    def calcular_bruto(self) -> float:
        return self._sueldo_base

    def aumentar(self, porcentaje: float) -> None:
        self._sueldo_base *= (1 + porcentaje / 100)


class EmpleadoPorHoras(Empleado):
    JORNADA = 160

    def __init__(self, dni, nombre, horas: int, tarifa_hora: float):
        super().__init__(dni, nombre)
        self._horas = horas
        self._tarifa_hora = tarifa_hora

    def calcular_bruto(self) -> float:
        normales = min(self._horas, self.JORNADA)
        extras = max(self._horas - self.JORNADA, 0)
        return (normales + extras * 1.25) * self._tarifa_hora

    def aumentar(self, porcentaje: float) -> None:
        self._tarifa_hora *= (1 + porcentaje / 100)


class Gerente(EmpleadoPlanilla):
    def __init__(self, dni, nombre, sueldo_base: float, bono: float):
        super().__init__(dni, nombre, sueldo_base)
        self._bono = bono

    def calcular_bruto(self) -> float:
        return super().calcular_bruto() + self._bono


class Practicante(Empleado):
    def __init__(self, dni, nombre, subvencion: float):
        super().__init__(dni, nombre)
        self._subvencion = subvencion

    def calcular_bruto(self) -> float:
        return self._subvencion

    def calcular_salario(self) -> float:  # sobrescritura: sin descuento
        return round(self._subvencion, 2)

    def aumentar(self, porcentaje: float) -> None:
        self._subvencion *= (1 + porcentaje / 100)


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
        return self._departamentos.setdefault(nombre, Departamento(nombre))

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

    def generar(self, empleados: list[Empleado]) -> float:
        total = 0.0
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
    GestorPlanilla().generar(empresa.todos())
