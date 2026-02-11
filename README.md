# LINIX RPA Oracle Backend (Django)

Backend API para centralizar Oracle para el RPA de desembolso LINIX.

## Arquitectura

```text
RPA (Python + LINIX)
  -> HTTP Bearer
Django DRF API
  -> Services (contratos estables)
  -> Repository Oracle (SP)
Oracle DB
```

Capas:
- `rpa/api/`: endpoints + serializers.
- `rpa/services/`: negocio + auditoria.
- `rpa/repositories/`: Oracle (drivers + cursores + SP).
- `linix_rpa_backend/`: settings, auth, errores, logging.

## Modo recomendado en tu VM (sin BD local Django)

Configura en `.env`:
- `USE_LOCAL_DATABASE=False`
- `USE_DB_TOKEN_AUTH=False`
- `AUDIT_TO_DB=False`
- `API_BEARER_TOKENS=<token_rpa>`

Con esto:
- No requiere `migrate` para operar API.
- La autenticacion Bearer se valida desde `.env`.
- Auditoria queda en logs estructurados JSON (no en tabla).

## Soporte de drivers Oracle

`ORACLE_DRIVER`:
- `auto` (default): prueba `python-oracledb`, luego `cx_Oracle`.
- `oracledb`
- `cx_oracle`

La ejecucion SP incluye fallback de firma para compatibilidad:
1. `callproc(sp, [cedula, valor, out_cursor_var])`
2. `callproc(sp, [cedula, valor, output_cursor])`
3. `callproc(sp, [cedula, valor])` + implicit results

## Endpoints

Base: `/api/rpa/`

### `POST /documentos-soporte/`
```json
{
  "cedula": "72156512",
  "valor": "3963000"
}
```

Respuesta:
```json
{
  "meta": {
    "api_version": "v1",
    "request_id": "...",
    "duration_ms": 24
  },
  "rows": [
    {
      "ds": "108",
      "k_numdoc": "26106000004",
      "valor": "3963000",
      "cr": "0"
    }
  ]
}
```

### `POST /ahorros/`
```json
{
  "cedula": "72156512",
  "valor": "3963000"
}
```

Respuesta:
```json
{
  "meta": {
    "api_version": "v1",
    "request_id": "...",
    "duration_ms": 19
  },
  "rows": [
    {
      "a_numcta": "106102002715",
      "db": "0",
      "valor": "3963000"
    }
  ]
}
```

### `POST /lote/`
```json
{
  "items": [
    {"cedula": "72156512", "valor": "3963000"},
    {"cedula": "40411313", "valor": "10000000"}
  ]
}
```

## Error estable

```json
{
  "meta": {
    "api_version": "v1",
    "request_id": "...",
    "timestamp": "2026-02-10T19:30:00+00:00"
  },
  "error": {
    "code": "oracle_error",
    "message": "Oracle execution failed",
    "details": {
      "procedure": "SP_DOCUMENTOSOPO",
      "ora_code": 20001
    }
  }
}
```

## Levantar servicio

1. Dependencias:
```powershell
python -m pip install -r requirements.txt
```

2. Configura `.env` (desde `.env.example`).

3. Ejecuta:
```powershell
python manage.py runserver 0.0.0.0:8000
```

## cURL

```bash
curl -X POST "http://localhost:8000/api/rpa/documentos-soporte/" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"cedula":"72156512","valor":"3963000"}'
```

```bash
curl -X POST "http://localhost:8000/api/rpa/ahorros/" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"cedula":"72156512","valor":"3963000"}'
```

```bash
curl -X POST "http://localhost:8000/api/rpa/lote/" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"items":[{"cedula":"72156512","valor":"3963000"},{"cedula":"40411313","valor":"10000000"}]}'
```

## OpenAPI

- `/api/schema/`
- `/api/docs/` (si `drf-spectacular` esta disponible)

## Tests

```powershell
python manage.py test
```

En `USE_LOCAL_DATABASE=False` los tests usan modo simple sin crear usuarios/token en DB.

## Hardening

- `DEBUG=False`
- token Bearer fuerte y rotacion
- HTTPS + allowlist origen RPA
- usuario Oracle con permisos minimos (solo SP requeridos)
- timeouts/retries controlados
- sanitizar logs
