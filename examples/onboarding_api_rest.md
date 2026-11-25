# Onboarding de Ingeniería: Diseño de APIs REST Seguras e Idempotentes

## Autenticación, Autorización y Contratos de Entrada

Toda API REST de producción debe validar identidad y esquema antes de ejecutar lógica de negocio.

- Todo endpoint privado debe exigir un token Bearer válido (`Authorization: Bearer <jwt>`) y rechazar solicitudes sin credenciales con HTTP `401`.
- Si el token es válido pero el rol no tiene permiso sobre el recurso, entonces responder con HTTP `403` sin filtrar detalles internos.
- Si una solicitud excede la cuota asignada, aplicar [DATO REQUERIDO: límite exacto de requests por minuto por plan] y devolver HTTP `429` con cabecera `Retry-After`.
- Nunca retornar trazas de excepción o secretos internos en respuestas HTTP `4xx` o `5xx`.

## Idempotencia y Manejo de Errores en Escrituras

Las operaciones de creación o cobro (`POST`) deben soportar reintentos seguros ante fallas de red.

- Todo endpoint mutante crítico debe aceptar la cabecera `Idempotency-Key` y devolver exactamente el mismo resultado ante reintentos con la misma clave.
- Invariante de contrato: cada respuesta de error debe incluir `code`, `message` y `request_id` único para trazabilidad.

## Procedimiento de Despliegue y Verificación de Endpoint

1. Definir el contrato OpenAPI/JSON Schema con tipos estrictos y códigos de estado explícitos.
2. Validar autenticación (`401`), autorización (`403`) e idempotencia (`Idempotency-Key`) mediante pruebas automatizadas.
3. Configurar observabilidad estructurada con `request_id`, latencia y tasa de errores por endpoint.
4. Ejecutar pruebas de carga y verificar respuestas `429` bajo límite de cuota antes de liberar a producción.
