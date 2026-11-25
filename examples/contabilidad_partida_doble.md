# Contabilidad General: Partida Doble, Libro Diario y Balance de Comprobación

## Ecuación Contable y Naturaleza de Cuentas

La contabilidad financiera registra operaciones económicas manteniendo siempre el equilibrio patrimonial.

- Ecuación patrimonial fundamental: `Activo == Pasivo + Patrimonio`
- Si una cuenta es de Activo o Gasto, entonces su saldo normal es Deudor (aumenta en el Debe y disminuye en el Haber).
- Si una cuenta es de Pasivo, Patrimonio o Ingreso, entonces su saldo normal es Acreedor (aumenta en el Haber y disminuye en el Debe).

## Principio de Partida Doble en el Asiento Contable

Todo hecho económico debe afectar al menos dos cuentas contables manteniendo la igualdad matemática del asiento.

- Todo asiento contable debe cumplir la invariante `sum(debe) == sum(haber)` antes de ser contabilizado en el Libro Diario.
- Si se registra una venta afecta a impuesto, aplicar [DATO REQUERIDO: tasa de IVA local vigente] antes de calcular el total de la factura.
- Nunca se debe guardar un asiento con montos negativos o sin fecha y glosa descriptiva.

## Procedimiento de Registro en Libro Diario y Balance de Comprobación

1. Identificar el documento fuente (factura, boleta, comprobante de egreso) y validar su fecha y monto neto.
2. Clasificar cada cuenta involucrada según su naturaleza (Activo, Pasivo, Patrimonio, Ingreso o Gasto).
3. Determinar los cargos en el Debe y los abonos en el Haber verificando que `sum(debe) == sum(haber)`.
4. Mayorizar los movimientos en Cuentas T para obtener saldo deudor o acreedor de cada cuenta.
5. Construir el Balance de Comprobación de Sumas y Saldos verificando igualdad entre columnas Deudor y Acreedor.
