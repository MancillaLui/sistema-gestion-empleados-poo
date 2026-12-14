CREATE TABLE configuracion (
                    id INTEGER PRIMARY KEY CHECK(id=1), razon_social TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE departamentos (nombre TEXT PRIMARY KEY);
CREATE TABLE empleados (
                    dni TEXT PRIMARY KEY, nombre TEXT NOT NULL, tipo TEXT NOT NULL,
                    area TEXT NOT NULL REFERENCES departamentos(nombre), parametros TEXT NOT NULL);
CREATE TABLE actividad (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL,
                    accion TEXT NOT NULL, detalle TEXT NOT NULL);
CREATE TABLE planillas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, periodo TEXT NOT NULL,
                    alcance TEXT NOT NULL, fecha TEXT NOT NULL, trabajadores INTEGER NOT NULL,
                    total TEXT NOT NULL, datos TEXT NOT NULL,
                    clase TEXT NOT NULL CHECK(clase IN ('global','area','legado')));
INSERT INTO configuracion VALUES(1, 'Comercial Huamanga S.A.C.', 0);
PRAGMA user_version=2;
