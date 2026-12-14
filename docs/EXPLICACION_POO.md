# Cómo seguir un pago en el código

En src/modelos.py, Empresa registra cada DNI una vez. El constructor inicializa los atributos internos y las propiedades permiten leer la identidad. Los nombres que comienzan con guion bajo son una convención. El servicio constituye la vía de escritura prevista.

Empleado define calcular_bruto, aumentar y parametros como operaciones abstractas. Gerente conserva el aumento de EmpleadoPlanilla, añade su bono al bruto y deja que Empleado calcule el neto. Practicante redefine el neto. En src/planillas.py el gestor envía el mismo mensaje a cada objeto. El cálculo de Luis es (160 + 10 × 1,25) × 15 = 2 587,50. Su neto sin redondear es 2 251,125 y se conserva 2 251,12 por redondeo al par. El descuento mostrado se obtiene por diferencia.

ServicioEmpleados usa el contrato RepositorioPersonal. Los cortes y el historial se consultan a través de RepositorioPlanillas y RepositorioAuditoria. El repositorio SQLite implementa los tres contratos. En tests/test_revision.py, Memoria implementa únicamente cargar y guardar. La revisión y la escritura conjunta de personal y actividad protegen los cambios.

La vista de aumentos calcula las variaciones sobre copias. Las bases se expresan por hora o por mes. El importe acumulado corresponde al cambio de neto mensual. Ante una revisión desactualizada, cierre el diálogo, actualice la vista y simule otra vez.

## Límites del estudio

Los dos programas de consola se comparan respecto a seis operaciones comunes y pagos por DNI. La prueba de área comprueba la independencia de la lista, sin prometer que cada objeto sea inmutable. El programa de escritorio añade persistencia y presentación. Por eso su tamaño se informa aparte.

verificar.py compara el árbol sintáctico de funciones y clases de nivel superior. Una clase con varios métodos editados cuenta una vez. Los cambios de constantes se consignan aparte. SequenceMatcher empareja reemplazos de líneas y separa altas y bajas, incluidos los espacios y el ejemplo de ejecución. Radon calcula SLOC, complejidad por función o método e índice de mantenibilidad. La estimación del esfuerzo humano requiere otras mediciones.
