# Aplicación de la Programación Orientada a Objetos en el sistema de empleados

**Proyecto:** Huamanga · Gestión de empleados  
**Empresa del caso:** Comercial Huamanga S.A.C.  
**Versión documentada:** aplicación de escritorio de la carpeta `Codigo`  
**Propósito:** comprender y explicar cómo se aplican los cuatro pilares de la POO, las relaciones entre objetos y la organización del proyecto.

Esta guía se basa en las clases implementadas. Los fragmentos que omiten partes del código se identifican como extractos o ejemplos didácticos. Los ejemplos de consola se ejecutan desde la carpeta principal del proyecto.

## Contenido

1. [Relación con el tema del trabajo](#1-relación-con-el-tema-del-trabajo)
2. [Conceptos básicos con ejemplos del sistema](#2-conceptos-básicos-con-ejemplos-del-sistema)
3. [Carpetas y archivos del proyecto](#3-carpetas-y-archivos-del-proyecto)
4. [Arquitectura por responsabilidades](#4-arquitectura-por-responsabilidades)
5. [Abstracción](#5-abstracción)
6. [Encapsulamiento](#6-encapsulamiento)
7. [Herencia](#7-herencia)
8. [Polimorfismo](#8-polimorfismo)
9. [Relaciones entre objetos y UML](#9-relaciones-entre-objetos-y-uml)
10. [POO en cada módulo](#10-poo-en-cada-módulo)
11. [Recorridos completos de una operación](#11-recorridos-completos-de-una-operación)
12. [Extensibilidad y principios de diseño](#12-extensibilidad-y-principios-de-diseño)
13. [Requisitos y reglas del caso](#13-requisitos-y-reglas-del-caso)
14. [Pruebas y evidencia](#14-pruebas-y-evidencia)
15. [Calidad y mantenibilidad](#15-calidad-y-mantenibilidad)
16. [Guía para estudiar y exponer](#16-guía-para-estudiar-y-exponer)
17. [Preguntas frecuentes](#17-preguntas-frecuentes)

## 1. Relación con el tema del trabajo

El tema del proyecto consiste en estudiar cómo la **abstracción, el encapsulamiento, la herencia y el polimorfismo** influyen en la organización y mantenibilidad de un sistema de gestión de empleados.

El problema del negocio es concreto: una empresa tiene trabajadores con distintas modalidades, necesita registrarlos sin repetir DNI, consultar sus datos, calcular sus remuneraciones, aplicar aumentos, organizarlos por áreas y generar planillas.

La solución orientada a objetos distribuye esas responsabilidades entre entidades que colaboran:

- Un empleado conoce cómo calcular su remuneración.
- Un departamento agrupa empleados.
- Una empresa administra departamentos e identifica a los empleados por DNI.
- Un gestor transforma los cálculos en una planilla.
- Un repositorio guarda y recupera los datos.
- Una interfaz permite que el usuario ejecute las operaciones.

La carpeta `comparativa` conserva la comparación académica entre programación procedural y POO. Esta nueva versión gráfica utiliza los mismos conceptos de dominio y los extiende al almacenamiento y a las pantallas. Las cifras de métricas obtenidas para los archivos comparativos anteriores no describen automáticamente el tamaño o la complejidad de esta aplicación ampliada.

## 2. Conceptos básicos con ejemplos del sistema

### 2.1. Clase

Una clase define la estructura y el comportamiento de una categoría de objetos. Por ejemplo, `EmpleadoPlanilla` define qué datos y operaciones necesita un trabajador con sueldo mensual.

### 2.2. Objeto o instancia

Un objeto es un ejemplar concreto de una clase:

```python
from src.modelos import EmpleadoPlanilla

ana = EmpleadoPlanilla("70123456", "Ana Quispe", 2500)
```

`EmpleadoPlanilla` es la clase; `ana` es un objeto. Otro empleado en planilla sería otro objeto, con su propia identidad y sueldo.

### 2.3. Atributos y estado

Los atributos almacenan información del objeto. En este caso, `_dni`, `_nombre` y `_sueldo_base` representan parte del estado de Ana.

Dos objetos pueden pertenecer a la misma clase y tener estados diferentes. Aumentar el sueldo de Ana no modifica automáticamente el de otro trabajador.

### 2.4. Métodos y comportamiento

Los métodos representan operaciones que el objeto ofrece:

```python
ana.calcular_salario()  # 2175.0
ana.aumentar(10)
ana.calcular_salario()  # 2392.5
```

El primer método consulta un resultado. El segundo cambia el estado económico del objeto. Los importes se muestran con dos decimales en la interfaz.

### 2.5. Inicialización con `__init__`

`__init__` inicializa el objeto después de su creación. En `EmpleadoPlanilla`, primero inicializa la identidad mediante la clase base y después valida el sueldo:

```python
def __init__(self, dni: str, nombre: str, sueldo_base: float) -> None:
    super().__init__(dni, nombre)
    self._sueldo_base = Validacion.numero(sueldo_base, "Sueldo base")
```

### 2.6. `self` y `super()`

`self` se refiere a la instancia que recibe la operación. En `ana.aumentar(10)`, el estado modificado es el de Ana.

`super()` permite reutilizar la implementación que corresponde a la siguiente clase en el orden de resolución de métodos. En la jerarquía simple del proyecto se utiliza para continuar la inicialización o el cálculo de la clase base.

### 2.7. Atributos de clase y de instancia

`Empleado.TASA_DESCUENTO` define un valor común del modelo. `EmpleadoPorHoras.JORNADA` define las 160 horas regulares. Cada empleado, en cambio, mantiene sus propios atributos de instancia, como `_horas` o `_sueldo_base`.

Las anotaciones `str`, `float`, `list[Empleado]` o `ClassVar` documentan los tipos previstos y ayudan al análisis estático. Las validaciones ejecutadas por el programa son las que comprueban las entradas en tiempo de ejecución.

## 3. Carpetas y archivos del proyecto

```text
Codigo/
├── docs/
│   └── EXPLICACION_POO.md
├── src/
│   ├── __init__.py
│   ├── modelos.py
│   ├── aplicacion.py
│   ├── repositorio.py
│   ├── planillas.py
│   ├── componentes.py      # Estilo, botones y tabla
│   ├── dialogos.py         # Formularios
│   └── interfaz.py         # Vistas y navegación
├── tests/
│   ├── __init__.py
│   ├── test_revision.py
│   └── test_sistema.py
├── datos/
│   ├── huamanga.sqlite3
│   ├── demostracion.sqlite3
│   └── aplicacion.log
├── verificar.py
├── comparativa/
│   ├── pruebas.txt
│   ├── verificacion.json
│   ├── planilla_ejemplo.csv
│   └── planilla_ejemplo.html
├── main.py
├── Iniciar.vbs
├── Iniciar.cmd
├── requirements.txt
├── .gitignore
└── README.md
```

Los archivos de `datos/` se crean según las formas de inicio utilizadas. El paquete de entrega no incluye las bases de trabajo del usuario. Python y pytest también pueden crear carpetas auxiliares como `__pycache__` y `.pytest_cache`.

| Elemento | Qué contiene | Relación con la POO |
| --- | --- | --- |
| `src/` | Código de la aplicación | Clases que representan el dominio y sus colaboradores |
| `docs/` | Explicación técnica y didáctica | Describe el diseño y sus fundamentos |
| `tests/` | Pruebas automatizadas organizadas en clases | Verifica requisitos y comportamientos de los objetos |
| `datos/` | Información persistida y errores | El repositorio transforma los registros en objetos al cargar |
| `comparativa/` | Programas de consola | Permite revisar resultados sin confundirlos con lógica de negocio |
| `main.py` | Clase `Arranque` | Construye y conecta las dependencias principales |
| `Iniciar.vbs`, `Iniciar.cmd` | Lanzadores para Windows | Abren el programa; no implementan reglas de empleados |
| `requirements.txt` | Dependencia pytest para desarrollo | Configuración del entorno de pruebas |
| `.gitignore` | Exclusiones de archivos locales | Evita incorporar bases de trabajo y archivos temporales al control de versiones |
| `README.md` | Guía de uso y arquitectura | Punto de entrada a la documentación |

Una carpeta o un archivo de datos no aplica por sí mismo los cuatro pilares. La POO se reconoce en las clases, sus contratos, su estado y sus relaciones. Los lanzadores y archivos de configuración cumplen funciones auxiliares.

## 4. Arquitectura por responsabilidades

La aplicación separa cuatro responsabilidades principales:

1. **Presentación:** ventanas, formularios, tablas y eventos del usuario.
2. **Aplicación:** coordinación de las operaciones del sistema.
3. **Dominio:** entidades y reglas de remuneración y organización.
4. **Persistencia:** almacenamiento y recuperación mediante SQLite.

```mermaid
flowchart TD
    U[Usuario] --> I[Interfaz: vistas y diálogos]
    I --> S[ServicioEmpleados]
    S --> D[Empresa, departamentos y empleados]
    S --> G[GestorPlanilla]
    G --> D
    S --> R[Contrato RepositorioEmpresa]
    R --> Q[Implementación RepositorioSQLite]
    Q --> B[(Base de datos local)]
```

Este esquema representa el recorrido principal. La implementación permite además que ciertas vistas consulten el repositorio a través de `servicio.repositorio` para acceder al historial, respaldos o planillas archivadas. Por ello conviene describirla como una separación de responsabilidades por capas, sin afirmar que toda interacción de persistencia pasa obligatoriamente por un método específico del servicio.

Las entidades del dominio no importan Tkinter ni SQLite. Esto permite comprender una regla salarial sin tener que estudiar las ventanas o las consultas SQL.

## 5. Abstracción

### 5.1. Qué significa

Abstraer consiste en identificar las características y operaciones esenciales de una entidad y ofrecer un contrato útil para sus colaboradores.

En este proyecto, el gestor necesita saber que un empleado puede calcular su salario. No necesita conocer directamente todos sus atributos económicos.

### 5.2. Aplicación en `Empleado`

Ubicación: [src/modelos.py](../src/modelos.py), clase `Empleado`.

Extracto del contrato:

```python
class Empleado(ABC):
    @abstractmethod
    def calcular_bruto(self) -> float:
        ...

    @abstractmethod
    def aumentar(self, porcentaje: float) -> None:
        ...

    @abstractmethod
    def parametros(self) -> dict[str, float | int]:
        ...
```

`ABC` y `@abstractmethod` impiden instanciar una clase que mantenga operaciones abstractas sin implementar. El siguiente ejemplo produce `TypeError`:

```python
from src.modelos import Empleado

Empleado("70123456", "Ana Quispe")
```

Debe elegirse una modalidad concreta. La clase base establece qué operaciones deben existir; las clases concretas determinan su implementación.

### 5.3. Aplicación en el repositorio

Ubicación: [src/repositorio.py](../src/repositorio.py).

`RepositorioEmpresa` declara operaciones como `cargar()`, `guardar()` y `guardar_planilla()`. `RepositorioSQLite` implementa esas operaciones usando una base local.

`ServicioEmpleados` recibe un `RepositorioEmpresa` por su constructor. La coordinación del negocio se expresa contra ese contrato. Una implementación alternativa podría usar otro almacenamiento si respeta los comportamientos esperados.

### 5.4. Beneficio para el tema

La abstracción permite identificar contratos estables y reduce los detalles que cada colaborador debe conocer. En el caso de los salarios, la planilla depende de operaciones del empleado, no de la fórmula de cada modalidad.

## 6. Encapsulamiento

### 6.1. Qué significa

Encapsular consiste en reunir el estado con las operaciones que lo administran y controlar cómo se utiliza desde otros componentes.

### 6.2. Identidad de solo lectura

En `Empleado`, el DNI se almacena en `_dni` y se consulta mediante una propiedad:

```python
@property
def dni(self) -> str:
    return self._dni
```

Se permite leerlo, pero no reasignarlo mediante la propiedad:

```python
from src.modelos import EmpleadoPlanilla

ana = EmpleadoPlanilla("70123456", "Ana Quispe", 2500)
print(ana.dni)       # 70123456
ana.dni = "99999999" # AttributeError
```

Lo mismo ocurre con `nombre`. Cuando el usuario edita el nombre desde la interfaz, el servicio construye un nuevo empleado y reemplaza el anterior mediante `Empresa.reemplazar()`, conservando el DNI. La propiedad de solo lectura no impide ese caso de uso controlado.

### 6.3. Estado económico administrado por métodos

En `EmpleadoPlanilla`, el aumento actualiza el sueldo y valida el nuevo resultado:

```python
def aumentar(self, porcentaje: float) -> None:
    self._sueldo_base = Validacion.numero(
        float(Decimal(str(self._sueldo_base)) * self.factor_aumento(porcentaje)),
        "Nuevo sueldo",
    )
```

La operación expresa una intención del negocio: aumentar el sueldo. La interfaz solicita esa operación en lugar de calcular y asignar directamente `_sueldo_base`.

### 6.4. Protección de colecciones

`Departamento.empleados()` devuelve una copia superficial:

```python
def empleados(self) -> list[Empleado]:
    return list(self._empleados)
```

Ejemplo:

```python
from src.modelos import Departamento, EmpleadoPlanilla

ventas = Departamento("Ventas")
ventas.agregar(EmpleadoPlanilla("70123456", "Ana Quispe", 2500))
copia = ventas.empleados()
copia.clear()
print(len(ventas.empleados()))  # 1
```

La copia protege la estructura de la colección. Los objetos empleado contenidos siguen siendo los mismos; no es una copia profunda ni vuelve inmutables a los empleados.

`Empresa.todos()`, `Empresa.departamentos()`, `listar_por_area()` y los métodos `parametros()` también entregan colecciones nuevas.

### 6.5. Convenciones de Python y límites

El prefijo `_` señala un atributo interno por convención. Python permite que un programador acceda directamente a él; no es una barrera de seguridad. Las propiedades sin setter sí bloquean la asignación normal a esas propiedades.

El modelo también conserva atributos públicos, como `razon_social`, `revision` o el nombre de un departamento. Por tanto, la implementación no convierte todo su estado en privado: combina propiedades de solo lectura, convenciones y operaciones controladas por el servicio.

### 6.6. Planillas inmutables

`Planilla` y `FilaPlanilla` utilizan `@dataclass(frozen=True)`. Sus campos no se pueden reasignar mediante la asignación normal. Además, las filas se almacenan en una tupla y contienen valores simples, lo que ayuda a conservar un corte de remuneraciones estable.

Modificar el sueldo de un empleado después no cambia las filas que ya fueron calculadas y archivadas.

## 7. Herencia

### 7.1. Qué significa

La herencia permite definir una clase a partir de otra, reutilizando sus operaciones y especializando los comportamientos necesarios. Representa aquí relaciones del tipo “es un”.

Un gerente es un empleado en planilla; un empleado en planilla es un empleado.

### 7.2. Jerarquía del dominio

```mermaid
classDiagram
    class Empleado {
        <<abstract>>
        +calcular_bruto() float
        +calcular_salario() float
        +aumentar(porcentaje)
    }
    Empleado <|-- EmpleadoPlanilla
    Empleado <|-- EmpleadoPorHoras
    Empleado <|-- Practicante
    EmpleadoPlanilla <|-- Gerente
```

| Forma estudiada | Aplicación |
| --- | --- |
| Herencia simple | Cada modalidad tiene una sola clase base directa |
| Herencia jerárquica | Planilla, por horas y practicante derivan de `Empleado` |
| Herencia multinivel | `Empleado → EmpleadoPlanilla → Gerente` |

No se utiliza herencia múltiple entre las modalidades del dominio.

### 7.3. Niveles de herencia

Tomando `Empleado` como raíz del dominio, la profundidad se interpreta así:

| Clase | Nivel |
| --- | ---: |
| `Empleado` | 0 |
| `EmpleadoPlanilla` | 1 |
| `EmpleadoPorHoras` | 1 |
| `Practicante` | 1 |
| `Gerente` | 2 |

Esta convención ignora `ABC` y `object`, que pertenecen a la infraestructura del lenguaje.

### 7.4. Reutilización en `Gerente`

```python
class Gerente(EmpleadoPlanilla):
    def calcular_bruto(self) -> float:
        return super().calcular_bruto() + self._bono
```

La clase reutiliza el cálculo del sueldo base y suma el bono. No vuelve a implementar toda la lógica de `EmpleadoPlanilla`.

`Gerente` no sobrescribe `aumentar()`: hereda ese método. Por eso un aumento del 10 % sobre un sueldo base de 6000 y un bono de 1500 produce un bruto de 8100, no de 8250.

### 7.5. Herencia en la interfaz

Vistas en [interfaz.py](../src/interfaz.py), formularios en [dialogos.py](../src/dialogos.py) y controles en [componentes.py](../src/componentes.py).

- `AplicacionEscritorio` hereda de `tk.Tk` para representar la ventana principal.
- `Tabla` y `Vista` heredan de `tk.Frame`.
- Las seis pantallas concretas heredan de `Vista`.
- `Dialogo` hereda de `tk.Toplevel`.
- Los formularios de empleado, aumento y planilla heredan de `Dialogo`.

La clase base `Dialogo`, por ejemplo, concentra la configuración modal, el centrado, el cierre con Escape y la presentación de errores. Sus especializaciones construyen el contenido particular de cada formulario.

## 8. Polimorfismo

### 8.1. Qué significa

El polimorfismo permite enviar el mismo mensaje a objetos de distintas clases y obtener el comportamiento que corresponde a cada objeto.

### 8.2. Un mensaje, distintas reglas salariales

```python
from src.modelos import EmpleadoPlanilla, EmpleadoPorHoras, Gerente, Practicante

empleados = [
    EmpleadoPlanilla("70123456", "Ana Quispe", 2500),
    EmpleadoPorHoras("71234567", "Luis Huamán", 170, 15),
    Gerente("72345678", "Rosa Cárdenas", 6000, 1500),
    Practicante("73456789", "José Rojas", 1025),
]

for empleado in empleados:
    print(empleado.nombre, f"{empleado.calcular_salario():.2f}")
```

Salida:

```text
Ana Quispe 2175.00
Luis Huamán 2251.12
Rosa Cárdenas 6525.00
José Rojas 1025.00
```

El ciclo no contiene una fórmula por modalidad. El comportamiento se determina mediante el objeto que recibe `calcular_salario()`.

### 8.3. Método plantilla

La implementación regular en `Empleado` es:

```python
def calcular_salario(self) -> float:
    return round(self.calcular_bruto() * (1 - self.TASA_DESCUENTO), 2)
```

Este método establece una secuencia común y delega `calcular_bruto()` a las modalidades. Así aplica el patrón **Template Method**.

`Practicante` sobrescribe `calcular_salario()` porque su regla es diferente:

```python
def calcular_salario(self) -> float:
    return round(self._subvencion, 2)
```

En planilla, por horas y gerente, parte del polimorfismo se produce dentro del método plantilla, al resolver `self.calcular_bruto()`. En practicante también se selecciona directamente su versión sobrescrita del salario.

### 8.4. Aplicación en el gestor y los aumentos

`GestorPlanilla.generar()` solicita bruto, descuento y neto a cada empleado. No contiene ramificaciones por modalidad ni consultas `isinstance` para escoger una fórmula salarial.

`ServicioEmpleados.aumentar()` selecciona el alcance y después invoca:

```python
for empleado in empleados:
    empleado.aumentar(porcentaje)
```

Cada objeto modifica lo que corresponde: sueldo base, tarifa por hora o subvención.

El sistema sí utiliza condiciones para validar datos, filtrar o elegir áreas. Eso es compatible con POO. El objetivo aquí es evitar que el gestor tenga que resolver manualmente qué fórmula pertenece a cada clase.

## 9. Relaciones entre objetos y UML

### 9.1. Agregación: departamento y empleados

Un departamento mantiene referencias a empleados que pueden existir independientemente de él. Un traslado cambia la agrupación del empleado sin requerir una nueva identidad.

Por eso `Departamento` y `Empleado` se modelan mediante agregación. El servicio y la empresa coordinan el registro y traslado; `Departamento.agregar()` por sí mismo no comprueba la unicidad del DNI en toda la empresa.

### 9.2. Composición: empresa y departamentos

La empresa crea y contiene sus departamentos mediante `crear_departamento()`. Esto expresa propiedad dentro del modelo.

Una empresa puede comenzar sin departamentos. El diseño de la aplicación ampliada utiliza la multiplicidad `0..*` durante esa configuración inicial.

La composición no equivale a una instrucción automática de destrucción en Python. Un objeto puede seguir existiendo si otra referencia lo conserva. Tampoco significa que deba borrarse la base SQLite al cerrar la ventana.

### 9.3. Asociación y dependencia

- `ServicioEmpleados` mantiene una asociación con el repositorio y el catálogo porque guarda referencias a esos objetos.
- `GestorPlanilla` tiene una dependencia de uso de los empleados porque solicita sus cálculos al generar filas.
- `ExportadorPlanilla` utiliza una planilla para producir archivos.

### 9.4. Diagrama de colaboración del dominio

```mermaid
classDiagram
    Empresa "1" *-- "0..*" Departamento : crea y contiene
    Departamento "0..1" o-- "0..*" Empleado : agrupa
    Empleado <|-- EmpleadoPlanilla
    Empleado <|-- EmpleadoPorHoras
    EmpleadoPlanilla <|-- Gerente
    Empleado <|-- Practicante
    GestorPlanilla ..> Empleado : solicita cálculos
    GestorPlanilla ..> Planilla : genera
    Planilla "1" *-- "0..*" FilaPlanilla : contiene
    ServicioEmpleados --> Empresa
    ServicioEmpleados --> CatalogoModalidades
    ServicioEmpleados --> RepositorioEmpresa
    RepositorioEmpresa <|-- RepositorioSQLite
```

La flecha de generalización identifica herencia; el rombo blanco expresa agregación; el rombo sólido expresa composición; una flecha discontinua representa dependencia de uso.

## 10. POO en cada módulo

### 10.1. `modelos.py`: entidades, validación y modalidades

| Clase | Responsabilidad |
| --- | --- |
| `Validacion` | Normalizar y comprobar texto, DNI y números |
| `CampoRemuneracion` | Representar metadatos de un campo económico del formulario |
| `Empleado` | Definir identidad y contrato común de remuneración |
| `EmpleadoPlanilla` | Calcular sueldo mensual y su aumento |
| `EmpleadoPorHoras` | Calcular horas regulares, extras y aumento de tarifa |
| `Gerente` | Especializar planilla mediante un bono fijo |
| `Practicante` | Calcular subvención sin descuento |
| `CatalogoModalidades` | Registrar clases de modalidad y construir empleados |
| `Departamento` | Agrupar referencias a empleados |
| `Empresa` | Administrar departamentos y garantizar DNI únicos por su operación de registro |

El catálogo guarda referencias a clases, no una lista global de trabajadores. En `crear()`, selecciona la clase registrada y utiliza los campos declarados por ella para construir la instancia.

`Validacion` reúne métodos estáticos: no necesita conservar un estado por instancia. Es una utilidad organizada en una clase; los ejemplos más claros de objetos con estado y comportamiento siguen siendo los empleados y la empresa.

### 10.2. `aplicacion.py`: coordinación de casos de uso

Ubicación: [src/aplicacion.py](../src/aplicacion.py).

`ServicioEmpleados` organiza registrar, editar, eliminar, filtrar, aumentar y configurar. Conoce qué objetos deben participar para completar cada operación.

Su método interno `_ejecutar()` carga una copia del agregado empresarial, comprueba la revisión, aplica la operación y guarda. La referencia activa del servicio se sustituye después del guardado exitoso. Una operación fallida no debe dejar el servicio apuntando a un agregado parcialmente modificado.

Las funciones internas y expresiones `lambda` utilizadas como operaciones son mecanismos de colaboración dentro de métodos de la clase. Usarlas no convierte automáticamente el diseño en procedural: la responsabilidad y el estado siguen coordinados por el servicio.

### 10.3. `repositorio.py`: persistencia intercambiable

`RepositorioEmpresa` establece el contrato. `RepositorioSQLite` concentra SQL, transacciones, recuperación, historial y respaldos.

El sistema no utiliza un ORM: la reconstrucción de objetos es explícita. `cargar()` lee registros, decodifica parámetros JSON y utiliza el catálogo para crear empleados de las clases correspondientes.

El guardado del agregado reemplaza los registros actuales de empleados y departamentos dentro de una transacción. Las planillas archivadas y el historial están en tablas separadas y se conservan. Esta estrategia es apropiada para el tamaño académico del caso; no equivale a una arquitectura optimizada para grandes volúmenes de datos.

`ConflictoEdicion` especializa `ValueError` para representar una escritura basada en una revisión desactualizada. Las transacciones aportan atomicidad; ese beneficio corresponde también a SQLite y al diseño de persistencia, no exclusivamente a la POO.

### 10.4. `planillas.py`: cálculo, valores y exportación

Ubicación: [src/planillas.py](../src/planillas.py).

| Clase | Responsabilidad |
| --- | --- |
| `Reloj` | Proporcionar fecha y período con referencia horaria de Perú |
| `FilaPlanilla` | Representar los valores calculados para una persona |
| `Planilla` | Representar el corte y obtener totales a partir de sus filas |
| `GestorPlanilla` | Crear una planilla utilizando el contrato de empleados |
| `ExportadorPlanilla` | Generar CSV y HTML a partir de una planilla |

Una `dataclass` también es una clase. Python genera parte de su inicialización y comparación; no deja de ser un objeto por utilizar ese decorador.

`Planilla` combina datos con propiedades calculadas como `total`, `bruto` y `descuentos`. `ExportadorPlanilla` recibe el corte ya calculado; no necesita repetir las fórmulas salariales.

### 10.5. `interfaz.py`: objetos gráficos reutilizables

| Clase o familia | Responsabilidad |
| --- | --- |
| `Tema` | Configurar colores, tipografías y estilos |
| `Componentes` | Reutilizar construcción de textos, botones, tarjetas y formato monetario |
| `Tabla` | Encapsular tabla, barras de desplazamiento, selección y ordenación |
| `Vista` | Definir comportamiento compartido por pantallas |
| `VistaResumen` | Presentar indicadores y accesos |
| `VistaEmpleados` | Mostrar filtros y operaciones sobre trabajadores |
| `VistaDepartamentos` | Administrar áreas |
| `VistaPlanillas` | Preparar, archivar y exportar cortes |
| `VistaHistorial` | Consultar cortes y actividad |
| `VistaConfiguracion` | Editar razón social y crear respaldos |
| `Dialogo` | Centralizar comportamiento de ventanas modales |
| `DialogoEmpleado` | Registrar o editar una persona |
| `DialogoAumento` | Definir y confirmar un aumento |
| `DialogoPlanilla` | Consultar y exportar un corte archivado |
| `AplicacionEscritorio` | Mantener la ventana principal y coordinar la navegación |

El formulario consulta `campos` de la modalidad seleccionada. Por ejemplo, `Gerente.campos` reutiliza los campos de `EmpleadoPlanilla` y añade el bono. Los datos necesarios para construir cada formulario se declaran junto a la modalidad.

Tkinter funciona con eventos. Un botón conserva un callback que invoca una operación cuando el usuario pulsa. Esa llamada enlaza el objeto gráfico con el caso de uso correspondiente.

### 10.6. `main.py`: composición inicial

Ubicación: [main.py](../main.py).

La clase `Arranque` construye estos objetos:

```python
catalogo = CatalogoModalidades()
repositorio = RepositorioSQLite(ruta, catalogo)
servicio = ServicioEmpleados(repositorio, catalogo)
app = AplicacionEscritorio(servicio, ruta.resolve(), opciones.demo)
app.mainloop()
```

Este es el punto donde se eligen las implementaciones concretas y se conectan sus dependencias. La línea final del archivo crea `Arranque` y ejecuta su método de inicio.

## 11. Recorridos completos de una operación

### 11.1. Registrar un trabajador

1. `DialogoEmpleado` obtiene DNI, nombre, departamento, modalidad y parámetros.
2. Llama a `ServicioEmpleados.registrar()`.
3. `CatalogoModalidades.crear()` construye la clase concreta.
4. La inicialización del empleado valida sus datos.
5. `_ejecutar()` carga el agregado empresarial para modificarlo.
6. `Empresa.registrar()` comprueba la unicidad del DNI.
7. La empresa crea u obtiene el departamento y agrega al empleado.
8. El repositorio guarda el agregado y registra la actividad en una transacción.
9. La interfaz actualiza la tabla y muestra el resultado.

```mermaid
sequenceDiagram
    actor Usuario
    participant D as DialogoEmpleado
    participant S as ServicioEmpleados
    participant C as CatalogoModalidades
    participant E as Empresa
    participant R as RepositorioSQLite
    Usuario->>D: Completa el formulario y guarda
    D->>S: registrar(area, datos)
    S->>C: crear(datos)
    C-->>S: Empleado concreto validado
    S->>R: cargar()
    R-->>S: Agregado empresarial
    S->>E: registrar(area, empleado)
    E-->>S: True o False por DNI duplicado
    S->>R: guardar(empresa, accion, detalle)
    R-->>S: Guardado confirmado
    S-->>D: Operación completada
    D-->>Usuario: Tabla actualizada
```

El diagrama muestra el recorrido exitoso. Si el DNI está duplicado, el servicio informa el error y no continúa con el guardado.

### 11.2. Aplicar un aumento

El diálogo obtiene el porcentaje y el alcance. El servicio selecciona los empleados y llama a `aumentar()` en cada uno. Los objetos actualizan su propio parámetro económico y el repositorio guarda el resultado con un evento de actividad.

La interfaz restringe los aumentos a porcentajes mayores que cero y hasta 100. Los métodos del dominio también admiten el aumento nulo de la matriz original. Son controles de distintos niveles del sistema.

### 11.3. Generar y archivar una planilla

`VistaPlanillas` solicita la actualización de los datos y llama al servicio. `GestorPlanilla` obtiene los empleados del alcance, solicita sus cálculos y construye filas inmutables. La vista presenta los importes.

Preparar y archivar son pasos diferentes: el usuario puede revisar antes de guardar el corte. El repositorio rechaza un corte vacío o desactualizado y comprueba si el último corte del mismo período y alcance ya es idéntico. Una nueva versión con datos diferentes puede archivarse.

El período `AAAA-MM` etiqueta la fotografía de los parámetros actuales. El programa no reconstruye horas trabajadas ni sueldos históricos a partir de esa fecha. Para consultar un corte pasado se utiliza la planilla que ya fue archivada.

## 12. Extensibilidad y principios de diseño

### 12.1. Abierto/Cerrado

El principio Abierto/Cerrado propone permitir extensiones reduciendo las modificaciones de componentes existentes.

El caso del practicante lo ilustra: ofrece su propia regla salarial y el gestor continúa utilizando `calcular_salario()`. La prueba de extensión define una clase adicional derivada de `Practicante` y la registra en el catálogo:

```python
from src.modelos import CatalogoModalidades, Practicante

class Becario(Practicante):
    codigo = "becario"
    etiqueta = "Becario externo"

catalogo = CatalogoModalidades()
catalogo.registrar(Becario)
```

Este ejemplo reutiliza el comportamiento y los campos de `Practicante`. Una modalidad con otra regla debe proporcionar las operaciones y metadatos apropiados.

Para conservar empleados de una modalidad nueva entre reinicios, hay que registrar su clase durante el arranque de la aplicación antes de cargar la base. El registro realizado en una sesión de prueba no se guarda automáticamente como código ejecutable en SQLite.

La extensión evita modificar el cálculo del gestor, pero no significa que nunca deba tocarse ningún archivo: hay que incorporar la clase y conectarla al catálogo del arranque.

### 12.2. Responsabilidad única

Las reglas salariales viven en las modalidades; el SQL, en el repositorio; los controles visuales, en la interfaz. Cambiar el aspecto de una tabla no requiere cambiar la fórmula de horas extra.

Esta división facilita identificar las razones de cambio de cada componente. Algunas clases coordinadoras, como `ServicioEmpleados` y `AplicacionEscritorio`, agrupan varios métodos dentro de su responsabilidad general; no se afirma que cada clase solo pueda tener un método.

### 12.3. Inyección de dependencias

El repositorio y el catálogo se entregan al servicio mediante su inicializador:

```python
def __init__(self, repositorio: RepositorioEmpresa,
             catalogo: CatalogoModalidades) -> None:
    self.repositorio = repositorio
    self.catalogo = catalogo
    self.empresa = repositorio.cargar()
```

El servicio no crea directamente un repositorio SQLite en cada operación. El arranque elige ese colaborador y se lo proporciona.

### 12.4. Cohesión y acoplamiento

La cohesión describe qué tan relacionadas están las responsabilidades dentro de un componente. Las operaciones de una modalidad se relacionan con su remuneración; las del repositorio, con el almacenamiento.

El acoplamiento describe las dependencias entre componentes. El proyecto mantiene dependencias necesarias, pero evita que los modelos dependan de ventanas o consultas SQL. El servicio se comunica con una abstracción de repositorio.

## 13. Requisitos y reglas del caso

### 13.1. Relación entre requisitos y objetos

| Requisito | Operaciones principales | Participación de POO |
| --- | --- | --- |
| RF01 Registrar | `ServicioEmpleados.registrar()`, `Empresa.registrar()` | Creación de objetos concretos y coordinación de agregados |
| RF02 Buscar | `Empresa.buscar()`, `ServicioEmpleados.filtrar()` | Consulta de objetos que conservan identidad |
| RF03 Calcular salario | `Empleado.calcular_salario()` y especializaciones | Abstracción, herencia y polimorfismo |
| RF04 Aplicar aumento | `ServicioEmpleados.aumentar()`, `Empleado.aumentar()` | Cada modalidad administra su estado económico |
| RF05 Listar por área | `Empresa.listar_por_area()`, `Departamento.empleados()` | Agregación y copias de colecciones |
| RF06 Generar planilla | `GestorPlanilla.generar()`, `Planilla` | Uso del contrato común y creación de un corte de valores |

La versión gráfica adapta las interfaces: el registro del dominio devuelve un booleano, mientras el servicio comunica errores al formulario mediante excepciones. La planilla gráfica devuelve un objeto `Planilla` cuyo atributo calculado `total` proporciona el importe consolidado, en lugar de limitarse a imprimir y retornar un número como la demostración inicial.

### 13.2. Reglas por modalidad

| Modalidad | Regla del bruto | Regla del neto |
| --- | --- | --- |
| Planilla | Sueldo base | Bruto con descuento del 13 % |
| Por horas | Hasta 160 horas regulares; extras con recargo del 25 % | Bruto con descuento del 13 % |
| Gerente | Sueldo base más bono fijo | Bruto con descuento del 13 % |
| Practicante | Subvención mensual | Subvención sin descuento |

Estas fórmulas son supuestos académicos del trabajo. La POO organiza su implementación; no transforma esos supuestos en una liquidación laboral completa.

### 13.3. Ejemplo de cálculo

Luis trabaja 170 horas a S/ 15:

```text
Horas regulares: 160 × 15       = 2400.00
Horas adicionales: 10 × 15 × 1.25 = 187.50
Bruto:                          = 2587.50
Neto: round(2587.50 × 0.87, 2)  = 2251.12
```

Se utiliza el `round()` nativo de Python, con sus reglas de redondeo y la representación binaria de `float`. En este caso produce 2251.12. La planilla suma importes mediante `math.fsum` y redondea el total a dos decimales. El descuento mostrado se calcula por diferencia entre bruto presentado y neto para cuadrar cada fila.

## 14. Pruebas y evidencia

Ubicación: [tests/test_sistema.py](../tests/test_sistema.py).

| Clase de pruebas | Qué verifica |
| --- | --- |
| `TestRequisitos` | Casos funcionales P01-P20 |
| `TestPilares` | Abstracción, propiedades, copias, herencia y extensibilidad |
| `TestValidacion` | DNI, importes, horas, períodos y límites de aumento |
| `TestGestionPersistencia` | Edición, traslados, filtros, guardado, conflictos, transacciones y respaldo |
| `TestPlanillasReportes` | Cortes inmutables, versiones, CSV, HTML y redondeo |
| `TestInterfaz` | Pantallas, diálogos, registro y edición desde formularios |

`BaseCaso` centraliza la preparación de los colaboradores y bases temporales. Las clases concretas de pruebas heredan esa preparación, lo que también permite reutilizar código.

Ejemplos de evidencia de los pilares:

- `test_clase_abstracta`: intenta crear directamente `Empleado` y espera `TypeError`.
- `test_propiedades_solo_lectura`: intenta asignar DNI o nombre y espera `AttributeError`.
- `test_colecciones_son_copias`: modifica listas devueltas y comprueba que se conserve la colección interna.
- `test_gerente_hereda_aumento_y_conserva_bono`: verifica que el método se herede y el bono permanezca fijo.
- `test_modalidad_nueva_sin_cambiar_gestor`: registra `Becario` y comprueba que el gestor y la recuperación funcionen.
- `test_planilla_guardada_es_inmutable`: modifica empleados después del archivo y comprueba que el corte anterior se conserve.

La evidencia entregada registra **93 ejecuciones aprobadas** para la versión gráfica. El número incluye casos parametrizados; no equivale a 93 requisitos diferentes. Las 119 ejecuciones de la entrega anterior pertenecen a otro conjunto de pruebas y no deben mezclarse con este resultado.

Para ejecutar la suite desde la carpeta del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
```

Las verificaciones gráficas necesitan un entorno de escritorio con Tkinter disponible. Las bases temporales de pruebas no sustituyen ni borran la base habitual del usuario.

## 15. Calidad y mantenibilidad

La relación con el tema de calidad del software puede justificarse mediante decisiones observables:

| Aspecto de calidad discutido | Decisión concreta del proyecto | Efecto esperado |
| --- | --- | --- |
| Modularidad | Separación de modelos, coordinación, persistencia y presentación | Localizar cambios por responsabilidad |
| Reusabilidad | Método plantilla, herencia del gerente, vistas y diálogos base | Reutilizar comportamientos comunes |
| Analizabilidad | Clases con nombres del negocio y pruebas identificables | Comprender dónde se implementa cada regla |
| Modificabilidad | Catálogo de modalidades y contrato de repositorio | Ampliar comportamientos con cambios localizados |
| Capacidad de prueba | Casos de uso separados y bases temporales | Verificar reglas sin depender exclusivamente de la operación manual |

Esta discusión conecta el diseño con las dimensiones de mantenibilidad tratadas en el trabajo. No constituye una certificación de cumplimiento de ISO/IEC 25010 ni demuestra que cualquier solución POO sea superior a cualquier solución procedural.

También existen límites: el programa es académico, el guardado del agregado está pensado para pocos registros y la interfaz reúne varias clases en un mismo módulo. Una evolución con mayor volumen podría dividir las vistas en módulos e implementar otra estrategia de persistencia.

Para realizar una nueva comparación cuantitativa de esta versión se necesitaría definir nuevamente el alcance y medir sus fuentes. Las métricas de los cuatro programas comparativos previos conservan validez para esos archivos, no para toda la aplicación gráfica.

## 16. Guía para estudiar y exponer

### 16.1. Orden sugerido de lectura

1. Leer `Empleado` y reconocer sus propiedades y métodos abstractos.
2. Revisar las cuatro modalidades y comparar bruto, salario y aumento.
3. Revisar `Gerente` para identificar `super()` y el aumento heredado.
4. Revisar `Departamento` y `Empresa` para comprender agregación, composición y DNI único.
5. Revisar `GestorPlanilla` para observar el uso del polimorfismo.
6. Revisar `ServicioEmpleados` para seguir la coordinación de operaciones.
7. Revisar el contrato del repositorio y su implementación SQLite.
8. Revisar las familias de vistas y diálogos de la interfaz.
9. Revisar `Arranque` para ver cómo se construyen y conectan los objetos.
10. Leer las pruebas de pilares para comprobar las afirmaciones de la explicación.

### 16.2. Guion breve de exposición

> El sistema representa a la empresa y a sus empleados mediante objetos. La abstracción se aplica en la clase Empleado y en el contrato de persistencia. El encapsulamiento permite consultar la identidad mediante propiedades y administrar remuneraciones mediante métodos. La herencia reutiliza las características comunes y especializa al gerente. El polimorfismo permite que el gestor calcule una planilla utilizando el mismo mensaje para todas las modalidades. Estos conceptos se extienden a la interfaz mediante familias de vistas y diálogos. Las pruebas comprueban tanto las reglas funcionales como los comportamientos que evidencian los pilares.

### 16.3. Demostración frente al docente

| Paso | Acción | Concepto que puedes explicar |
| --- | --- | --- |
| 1 | Abrir el programa | `Arranque` construye y conecta objetos |
| 2 | Seleccionar modalidades en el formulario | Catálogo y metadatos declarados por las clases |
| 3 | Registrar trabajadores distintos | Objetos concretos con identidad y estado propio |
| 4 | Consultar una planilla | Polimorfismo en el cálculo salarial |
| 5 | Aumentar al gerente | Herencia del aumento y conservación del bono |
| 6 | Cambiar un empleado de departamento | Agregación y operaciones coordinadas por la empresa |
| 7 | Archivar un corte y cambiar un sueldo | Separación entre entidades modificables y valores históricos |
| 8 | Mostrar las pruebas de pilares | Evidencia automatizada de las decisiones de diseño |

## 17. Preguntas frecuentes

**¿Crear muchas clases significa aplicar bien POO?**  
No necesariamente. Las clases deben representar responsabilidades coherentes y colaborar mediante contratos claros. Los ejemplos centrales del proyecto son las entidades del negocio y sus comportamientos, no solamente las clases de utilidades.

**¿Abstracción y encapsulamiento son lo mismo?**  
No. La abstracción determina qué operaciones relevantes se ofrecen. El encapsulamiento organiza y controla el estado que sostiene esas operaciones. `Empleado` define el contrato y, al mismo tiempo, ofrece propiedades de solo lectura para su identidad.

**¿Herencia y polimorfismo son lo mismo?**  
No. La herencia establece relaciones y reutiliza características. El polimorfismo permite usar una operación común con comportamientos diferentes. En este sistema la jerarquía de empleados permite ilustrar ambos conceptos juntos.

**¿Sobrescribir es lo mismo que sobrecargar?**  
No. `Gerente.calcular_bruto()` sobrescribe un método heredado. El sistema no utiliza sobrecarga clásica por firma: definir varias veces el mismo nombre dentro de una clase de Python no crea automáticamente versiones seleccionadas por sus parámetros.

**¿Los diccionarios o las funciones lambda hacen que deje de ser POO?**  
No. Los objetos pueden utilizar diccionarios y funciones internamente. Los parámetros y registros se representan con diccionarios en los límites de persistencia y formularios; los empleados del dominio se representan con instancias de sus clases.

**¿SQLite es un pilar de POO?**  
No. Es una tecnología de almacenamiento. La aplicación de POO está en el contrato `RepositorioEmpresa`, su implementación `RepositorioSQLite` y la forma de conectar ese colaborador con el servicio.

**¿Toda clase aplica los cuatro pilares simultáneamente?**  
No. `Empleado` evidencia abstracción y encapsulamiento; sus subclases evidencian herencia y especialización; el gestor muestra el uso del polimorfismo. Los pilares se observan en el diseño conjunto.

**¿Qué evidencia el principio Abierto/Cerrado?**  
Que una modalidad registrada puede participar en el cálculo sin agregar una fórmula específica en `GestorPlanilla`. La clase nueva debe cumplir el contrato, definir sus metadatos y registrarse antes de cargar los datos que la utilizan.

**¿Dónde puedo comprobar esta explicación en el código?**  
Comienza en [modelos.py](../src/modelos.py), continúa con [planillas.py](../src/planillas.py) y [aplicacion.py](../src/aplicacion.py), y contrasta el comportamiento con [test_sistema.py](../tests/test_sistema.py). La [guía de uso](../README.md) explica cómo abrir y operar la aplicación.
