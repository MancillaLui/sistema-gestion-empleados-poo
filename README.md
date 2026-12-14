# Gestión de empleados de Comercial Huamanga S.A.C.

Proyecto académico de escritorio. Python 3.14.0, Tk 8.6 y SQLite 3.50.4 en Windows 11 fueron el entorno de prueba. El programa usa la biblioteca estándar. Los importes y los trabajadores son ficticios.

## Ejecución

Desde la carpeta del código, con Python y Tk instalados, ejecute `python main.py --demo`. También se puede usar Demostracion.cmd. La primera apertura crea cuatro fichas de ejemplo. Para una base vacía use `python main.py` o Iniciar.cmd. La opción `--datos ruta.db` permite escoger un archivo. Para una prueba aislada use una ruta nueva, por ejemplo `python main.py --demo --datos muestra.db`.

Cada modo conserva sus cambios. Por defecto se usan datos/demostracion.sqlite3 y datos/huamanga.sqlite3. Guarde la carpeta en una ubicación con permisos de escritura. En Configuración puede crear un respaldo y después abrirlo con --datos. Al migrar de v1 a v2 se crea una copia .bak junto al archivo original. Los cortes v1 se distinguen como históricos y conservan sus importes. El archivo esquema.sql permite revisar o crear la estructura desde cero. El programa ya inicializa su base.

## Recorrido comprobable

1. En una demostración nueva compruebe el neto de S/ 12 193,62.
2. En Planillas seleccione Ventas, prepare el corte y abra Aumento colectivo. Un 10 % debe afectar solo a dos personas e incrementar su neto conjunto en S/ 761,25. Cancele para conservar los valores.
3. Archive un corte y ábralo en Historial. Exporte a CSV o HTML. En el navegador puede imprimirlo.
4. Edite una ficha y verifique que el corte anterior permanece intacto. Use Ctrl+N para crear, Ctrl+F para buscar en Empleados y F5 para actualizar.

## Reproducción de resultados

```powershell
python -m pip install -r requirements.txt
python -m coverage run --timid --source=. --omit='tests/*,comparativa/*,verificar.py' -m pytest -q -p no:cacheprovider
python -m coverage report -m
python -X utf8 verificar.py
```

Las pruebas de Tk requieren una sesión de escritorio. La cobertura de sentencias incluye main.py y src. Los ensayos de consola sí integran la suite de regresión. El cronómetro solo incluye la generación de la planilla en memoria. Los tiempos varían entre ejecuciones.

La carpeta comparativa contiene dos líneas base y seis variantes independientes. Los sufijos _ext, _tasa y _bono representan respectivamente la incorporación del practicante, el 15 % y la bonificación de S/ 200. La aplicación conserva el 13 % ilustrativo. Para compilar en Windows con el mismo empaquetador use `python -m pip install pyinstaller==6.22.3` y `python -m PyInstaller --onefile --windowed --name Personal_IS282 main.py`.

Consulte [el diseño y los ensayos](docs/EXPLICACION_POO.md). La aplicación es local y carece de autenticación, cifrado y reglas laborales de producción. Use únicamente datos ficticios.
