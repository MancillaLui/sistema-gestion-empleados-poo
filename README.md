# Huamanga · Gestión de empleados

Aplicación de escritorio en **Python, Tkinter y SQLite**, organizada completamente en clases. Incluye gestión de empleados, departamentos, remuneraciones, planillas e historial. La carpeta comparativa incluye los cuatro archivos del estudio. Ejecute python verificar.py para reproducir las cifras.

Para estudiar los cuatro pilares, las clases, las carpetas y los recorridos de las operaciones, consulta la [explicación detallada de POO](docs/EXPLICACION_POO.md).

## Abrir la aplicación

1. Abre esta carpeta en el Explorador de archivos.
2. Haz doble clic en **Iniciar.vbs** para abrir la interfaz sin consola.
3. Si no se abre, ejecuta **Iniciar.cmd**, que permite ver los errores de inicio.

También puedes usar PowerShell:

```powershell
# Ejecute desde la carpeta que contiene main.py
python main.py
```

Para probarla con cuatro trabajadores ficticios:

```powershell
python main.py --demo
```

La demostración usa `datos/demostracion.sqlite3`. El inicio normal usa `datos/huamanga.sqlite3` y comienza sin empleados. Ambas bases son independientes. También puedes cargar ejemplos desde el Resumen de una empresa vacía.

La aplicación requiere **Python 3.10 o posterior con Tkinter**. No requiere instalar paquetes para funcionar. Ventana mínima: 1100 × 760; se recomienda una pantalla de 1280 × 900 o mayor. La instalación de Python para Windows utilizada en este equipo ya incluye Tkinter.

## Qué puedes hacer

| Sección | Funciones |
| --- | --- |
| Resumen | Indicadores de trabajadores, planilla neta y departamentos; distribución por modalidad y accesos rápidos |
| Empleados | Registro, búsqueda por nombre/DNI, filtros combinados, edición, cambio de modalidad, traslado de área, eliminación y aumento individual |
| Departamentos | Creación, renombrado, cantidad de trabajadores y remuneración por área; eliminación de áreas vacías |
| Planillas | Preparación por período y departamento, bruto/descuento/neto, archivo de cortes, CSV, reporte imprimible y aumentos colectivos |
| Historial | Planillas archivadas, consulta de sus filas originales, exportación y registro de las últimas 500 operaciones |
| Configuración | Razón social, ubicación de la base y creación de copias de seguridad |

Atajos: **Ctrl+N** abre el registro de empleados, **F5** actualiza la vista y **Esc** cierra los formularios. Los encabezados de las tablas permiten ordenar las filas; el doble clic abre la edición de empleados o el detalle de una planilla archivada.

## Uso habitual

1. En **Empleados → Nuevo empleado**, escribe DNI, nombre, departamento y modalidad. El formulario muestra los campos correspondientes a esa modalidad. Puedes escribir un departamento nuevo.
2. Para editar o trasladar, selecciona la fila y pulsa **Editar seleccionado**. El DNI es de solo lectura; la modalidad, el nombre y las condiciones económicas son editables.
3. Para aumentar una remuneración, usa **Aplicar aumento** sobre una persona. Para un área o toda la empresa, usa **Planillas → Aumento por área / global**. Se presenta una confirmación con porcentaje y cantidad de afectados.
4. En **Planillas**, indica el período `AAAA-MM` y el alcance, luego pulsa **Preparar planilla**. Revisa las filas antes de **Archivar planilla**.
5. Usa **Exportar CSV** para una hoja de cálculo o **Reporte para imprimir** para generar un HTML local que se abre en tu navegador. Desde el navegador puedes imprimir o guardar como PDF.
6. En **Historial** puedes abrir los cortes ya guardados. Sus importes permanecen intactos aunque después edites o elimines empleados.

**El período es una etiqueta del corte:** la planilla usa las horas, tarifas y sueldos registrados en ese momento. No reconstruye asistencia ni salarios de meses anteriores. Los cortes archivados son las fotografías históricas disponibles. Cambiar los filtros requiere preparar nuevamente antes de archivar o exportar. El sistema rechaza el archivo repetido de una planilla idéntica; admite una nueva versión del mismo período cuando cambian los datos.

## Reglas de remuneración

| Modalidad | Bruto | Aumento |
| --- | --- | --- |
| En planilla | Sueldo base mensual | Sobre el sueldo base |
| Por horas | Hasta 160 h a tarifa regular; adicionales a tarifa × 1.25 | Sobre la tarifa por hora |
| Gerente | Sueldo base + bono fijo | Sobre el sueldo base; conserva el bono |
| Practicante | Subvención mensual | Sobre la subvención |

Se aplica el descuento ilustrativo del **13 %** a las modalidades regulares. El practicante no tiene descuento. El escritorio utiliza Decimal y redondeo al par para fijar los céntimos. Los prototipos de consola conservan round para mantener la línea base. Los totales de la planilla usan `math.fsum` y se redondean a dos decimales. El descuento mostrado es la diferencia entre el bruto presentado y el neto para cuadrar cada fila.

Los datos de demostración incluyen el aumento del 10 % de Ana: Ana **2392.50**, Luis **2251.12**, Rosa **6525.00** y José, practicante, **1025.00**. Total: **S/ 12 193.62**; sin el practicante: **S/ 11 168.62**.

Validaciones: DNI de ocho dígitos ASCII y único en toda la empresa; nombres y áreas obligatorios; importes finitos no negativos; horas enteras. La interfaz admite coma o punto como separador decimal, sin separadores de miles. Por seguridad ante errores de digitación, cada valor numérico de entrada tiene un máximo de 1 000 000 000 y los aumentos de la interfaz deben ser mayores que cero y hasta 100 %. El método del dominio también admite el aumento nulo de la matriz original.

## Arquitectura POO

```text
Codigo/
├── main.py                 # Arranque: composición de las dependencias
├── Iniciar.vbs             # Lanzador gráfico de Windows
├── Iniciar.cmd             # Lanzador alternativo con consola
├── src/
│   ├── modelos.py          # Entidades, ABC, validación y catálogo de modalidades
│   ├── aplicacion.py       # ServicioEmpleados: casos de uso
│   ├── repositorio.py      # RepositorioEmpresa (ABC) y RepositorioSQLite
│   ├── planillas.py        # Gestor, fotografía inmutable y exportador
│   ├── componentes.py      # Estilo, botones y tabla
│   ├── dialogos.py         # Formularios
│   └── interfaz.py         # Vistas y navegación
├── tests/test_sistema.py   # Pruebas organizadas en clases
├── verificar.py
├── comparativa/
├── datos/                  # Se crea en el primer inicio; bases y registro de errores
└── requirements.txt        # Solo pytest para desarrollo
```

**Abstracción:** `Empleado` define bruto, aumento y parámetros; `RepositorioEmpresa` define persistencia. La lógica de aplicación recibe el repositorio por el constructor.

**Encapsulamiento:** DNI y nombre son propiedades sin setter; los importes y colecciones se mantienen protegidos. Los métodos de consulta devuelven copias de las colecciones y parámetros. Los atributos con `_` usan la convención de Python, no restricciones de seguridad del lenguaje.

**Herencia:** las modalidades derivan de `Empleado`; `Gerente` especializa `EmpleadoPlanilla` y reutiliza su aumento. Las seis vistas heredan de `Vista`; los formularios heredan de `Dialogo`.

**Polimorfismo:** el gestor genera filas llamando a las operaciones de `Empleado`. No consulta modalidades concretas. El catálogo construye objetos y suministra metadatos de formularios; agregar una modalidad registrada no exige cambiar la generación de planillas.

**Responsabilidades:** los modelos conocen las reglas salariales; el servicio coordina operaciones; el repositorio conoce SQL; las vistas conocen widgets. Las entidades no importan Tkinter ni SQLite. No hay listas globales de empleados ni implementaciones procedurales en esta nueva aplicación.

```mermaid
classDiagram
    class Empleado {
        <<abstract>>
        +dni str
        +nombre str
        +calcular_bruto() float
        +calcular_salario() float
        +aumentar(porcentaje)
        +parametros() dict
    }
    Empleado <|-- EmpleadoPlanilla
    Empleado <|-- EmpleadoPorHoras
    EmpleadoPlanilla <|-- Gerente
    Empleado <|-- Practicante
    Empresa "1" *-- "0..*" Departamento
    Departamento "0..1" o-- "0..*" Empleado
    CatalogoModalidades ..> Empleado : construye
    GestorPlanilla ..> Empleado : usa contrato
    GestorPlanilla ..> Planilla : genera
    Planilla "1" *-- "0..*" FilaPlanilla
    class RepositorioEmpresa {
        <<abstract>>
        +cargar() Empresa
        +guardar(empresa, accion, detalle)
        +guardar_planilla(planilla) int
    }
    RepositorioEmpresa <|-- RepositorioSQLite
    ServicioEmpleados --> RepositorioEmpresa
    ServicioEmpleados --> CatalogoModalidades
    ServicioEmpleados --> Empresa
    AplicacionEscritorio --> ServicioEmpleados
    Vista <|-- VistaResumen
    Vista <|-- VistaEmpleados
    Vista <|-- VistaDepartamentos
    Vista <|-- VistaPlanillas
    Vista <|-- VistaHistorial
    Vista <|-- VistaConfiguracion
    Dialogo <|-- DialogoEmpleado
    Dialogo <|-- DialogoAumento
    Dialogo <|-- DialogoPlanilla
    ExportadorPlanilla ..> Planilla
```

## Guardado, historial y respaldo

Cada modificación se guarda inmediatamente junto a su evento de actividad, dentro de una transacción SQLite. Si falla una operación o el guardado, se descartan sus cambios. El control por revisiones rechaza escrituras desde otra ventana con datos antiguos. Para continuar, actualiza con F5 y revisa los datos.

Los empleados se identifican por DNI, almacenado como texto para conservar ceros iniciales. Las planillas archivadas guardan su propia copia de todas las filas y no dependen de que el empleado siga registrado. Los reportes HTML escapan los textos y el CSV protege celdas que podrían interpretarse como fórmulas.

Para crear un respaldo, usa **Configuración → Crear copia de seguridad**. Usa la API de copia de SQLite para generar un archivo consistente. Puedes abrir una copia como base de trabajo sin reemplazar la actual:

```powershell
python main.py --datos "C:\ruta\respaldo.sqlite3"
```

Si deseas restaurar la ubicación predeterminada, cierra todas las ventanas del sistema, conserva una copia de `datos/huamanga.sqlite3` y copia el respaldo sobre ese archivo. Abrir con `--datos` modifica la copia seleccionada al guardar. El registro de errores está en `datos/aplicacion.log`.

## Pruebas

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
```

La suite verifica P01-P20, los cuatro pilares, validaciones, todas las modalidades, edición y traslado, aumentos por ámbito, filtros, persistencia al reabrir, conflictos entre ventanas, reversión de transacciones fallidas, respaldos recuperables, planillas inmutables, duplicados de cortes y exportaciones. La integración gráfica recorre las seis vistas en el tamaño mínimo y registra y edita un empleado desde los formularios.

Las pruebas se ejecutan con bases temporales; no modifican la base habitual ni la demostración del usuario. La aplicación funciona sin conexión y mantiene el alcance de un sistema académico local. Las fórmulas siguen los supuestos del trabajo original y no incorporan asistencia, pagos bancarios ni obligaciones de un sistema laboral real.

## Verificación reproducible

Con Python 3.14 y Tk 8.6, desde la raíz del código y con el entorno activado:

```powershell
python -m pip install -r requirements.txt
python verificar.py
python -m coverage run --timid --source=. --omit="tests/*,comparativa/*,verificar.py" -m pytest -q
python -m coverage report
```

La interfaz requiere una sesión gráfica. Los 93 casos de test_sistema.py y los 16 de test_revision.py usan bases temporales. Los seis ensayos de integridad comprueban las filas y la revisión, y el repositorio de prueba en memoria solo implementa las operaciones necesarias para el ensayo. El verificador compara netos por DNI y totales en los dos programas de consola y sus extensiones. También imprime métricas de Radon en este orden: archivo, bloques, complejidad media, máxima, MI, SLOC y esfuerzo de Halstead.

Las referencias a resultados anteriores en la carpeta resultados del repositorio corresponden a la versión de partida. Para esta rama regenere las cifras con los comandos anteriores.
