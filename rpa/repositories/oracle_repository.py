import threading
from typing import Any

from django.conf import settings


class OracleRepositoryError(Exception):
    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


class OracleRepositoryTimeoutError(OracleRepositoryError):
    pass


def _load_oracle_driver():
    preferred = settings.ORACLE_DRIVER

    if preferred in {"auto", "oracledb"}:
        try:
            import oracledb

            return oracledb
        except Exception:
            if preferred == "oracledb":
                raise

    if preferred in {"auto", "cx_oracle", "cx_Oracle"}:
        try:
            import cx_Oracle

            return cx_Oracle
        except Exception:
            if preferred in {"cx_oracle", "cx_Oracle"}:
                raise

    raise RuntimeError("No Oracle driver available. Install python-oracledb or cx_Oracle.")


class OracleRepository:
    _pool = None
    _lock = threading.Lock()

    def __init__(self):
        self.dbapi = _load_oracle_driver()

    def _build_dsn(self) -> str:
        if settings.ORACLE_DSN:
            return settings.ORACLE_DSN

        if settings.ORACLE_HOST and settings.ORACLE_NAME:
            return f"{settings.ORACLE_HOST}:{settings.ORACLE_PORT}/{settings.ORACLE_NAME}"

        if settings.ORACLE_HOST and (settings.ORACLE_SERVICE_NAME or settings.ORACLE_SID):
            kwargs = {}
            if settings.ORACLE_SERVICE_NAME:
                kwargs["service_name"] = settings.ORACLE_SERVICE_NAME
            if settings.ORACLE_SID:
                kwargs["sid"] = settings.ORACLE_SID
            return self.dbapi.makedsn(settings.ORACLE_HOST, settings.ORACLE_PORT, **kwargs)

        raise RuntimeError("Missing ORACLE connection data. Use ORACLE_DSN or ORACLE_HOST+ORACLE_SERVICE_NAME/ORACLE_SID")

    def _create_pool(self):
        dsn = self._build_dsn()
        pool_min = settings.ORACLE_POOL_MIN
        pool_max = settings.ORACLE_POOL_MAX
        pool_increment = settings.ORACLE_POOL_INCREMENT

        if hasattr(self.dbapi, "SessionPool"):
            return self.dbapi.SessionPool(
                user=settings.ORACLE_USER,
                password=settings.ORACLE_PASSWORD,
                dsn=dsn,
                min=pool_min,
                max=pool_max,
                increment=pool_increment,
                threaded=True,
                encoding=settings.ORACLE_ENCODING,
            )

        getmode = getattr(self.dbapi, "POOL_GETMODE_WAIT", None)
        kwargs = {
            "user": settings.ORACLE_USER,
            "password": settings.ORACLE_PASSWORD,
            "dsn": dsn,
            "min": pool_min,
            "max": pool_max,
            "increment": pool_increment,
            "timeout": settings.ORACLE_POOL_TIMEOUT,
        }
        if getmode is not None:
            kwargs["getmode"] = getmode
        return self.dbapi.create_pool(**kwargs)

    def _connect(self):
        dsn = self._build_dsn()
        if hasattr(self.dbapi, "connect"):
            module_name = getattr(self.dbapi, "__name__", "").lower()
            if module_name.startswith("cx_oracle"):
                return self.dbapi.connect(
                    settings.ORACLE_USER,
                    settings.ORACLE_PASSWORD,
                    dsn,
                    encoding=settings.ORACLE_ENCODING,
                )
            return self.dbapi.connect(
                user=settings.ORACLE_USER,
                password=settings.ORACLE_PASSWORD,
                dsn=dsn,
            )
        raise RuntimeError("Oracle driver does not expose connect()")

    def _acquire_connection(self):
        if settings.ORACLE_USE_POOL:
            pool = self._get_pool()
            connection = pool.acquire()
            return connection, pool
        return self._connect(), None

    def _release_connection(self, connection, pool):
        if pool is not None:
            try:
                pool.release(connection)
            except Exception:
                try:
                    connection.close()
                except Exception:
                    pass
            return
        try:
            connection.close()
        except Exception:
            pass

    def _get_pool(self):
        if self.__class__._pool is not None:
            return self.__class__._pool

        with self.__class__._lock:
            if self.__class__._pool is None:
                self.__class__._pool = self._create_pool()
        return self.__class__._pool

    def execute_procedure(self, procedure_name: str, cedula: str, valor: str) -> list[dict[str, Any]]:
        connection, pool = self._acquire_connection()
        try:
            self._set_call_timeout(connection)
            return self._call_with_fallback_strategies(connection, procedure_name, cedula, valor)
        except self.dbapi.DatabaseError as exc:
            error_obj = exc.args[0] if exc.args else None
            message = getattr(error_obj, "message", str(exc))
            code = getattr(error_obj, "code", None)
            lowered = str(message).lower()
            if "timeout" in lowered or "dpi-1067" in lowered or "ora-01013" in lowered:
                raise OracleRepositoryTimeoutError(str(message), code=code) from exc
            raise OracleRepositoryError(str(message), code=code) from exc
        finally:
            self._release_connection(connection, pool)

    def _call_with_fallback_strategies(self, connection, procedure_name: str, cedula: str, valor: str) -> list[dict[str, Any]]:
        attempts = (
            self._call_with_cursor_var,
            self._call_with_output_cursor,
            self._call_with_implicit_results,
        )

        last_error = None
        for call_strategy in attempts:
            try:
                rows = call_strategy(connection, procedure_name, cedula, valor)
                return rows
            except self.dbapi.DatabaseError as exc:
                if self._looks_like_signature_mismatch(exc):
                    last_error = exc
                    continue
                raise

        if last_error:
            raise last_error
        return []

    def _call_with_cursor_var(self, connection, procedure_name: str, cedula: str, valor: str) -> list[dict[str, Any]]:
        cursor = connection.cursor()
        try:
            out_cursor_var = cursor.var(self.dbapi.CURSOR)
            cursor.callproc(procedure_name, [cedula, valor, out_cursor_var])
            proc_cursor = out_cursor_var.getvalue()
            rows = self._extract_rows(proc_cursor)
            if rows:
                return rows
            return self._extract_implicit_results(cursor)
        finally:
            cursor.close()

    def _call_with_output_cursor(self, connection, procedure_name: str, cedula: str, valor: str) -> list[dict[str, Any]]:
        cursor = connection.cursor()
        output_cursor = connection.cursor()
        try:
            cursor.callproc(procedure_name, [cedula, valor, output_cursor])
            rows = self._extract_rows(output_cursor)
            if rows:
                return rows
            return self._extract_implicit_results(cursor)
        finally:
            try:
                output_cursor.close()
            except Exception:
                pass
            cursor.close()

    def _call_with_implicit_results(self, connection, procedure_name: str, cedula: str, valor: str) -> list[dict[str, Any]]:
        cursor = connection.cursor()
        try:
            cursor.callproc(procedure_name, [cedula, valor])
            return self._extract_implicit_results(cursor)
        finally:
            cursor.close()

    def _extract_implicit_results(self, cursor) -> list[dict[str, Any]]:
        getter = getattr(cursor, "getimplicitresults", None)
        if getter is None:
            return []

        implicit_results = getter() or []
        if not implicit_results:
            return []

        try:
            return self._extract_rows(implicit_results[0])
        finally:
            for ir_cursor in implicit_results:
                try:
                    ir_cursor.close()
                except Exception:
                    pass

    @staticmethod
    def _extract_rows(cursor) -> list[dict[str, Any]]:
        if cursor is None:
            return []

        description = cursor.description or []
        columns = [col[0].lower() for col in description]
        data = []
        for row in cursor.fetchall():
            parsed = {}
            for idx, value in enumerate(row):
                key = columns[idx] if idx < len(columns) else f"col_{idx}"
                parsed[key] = "" if value is None else str(value)
            data.append(parsed)

        return data

    @staticmethod
    def _looks_like_signature_mismatch(exc: Exception) -> bool:
        text = str(exc).lower()
        return "pls-00306" in text or "ora-06550" in text or "wrong number or types of arguments" in text

    @staticmethod
    def _set_call_timeout(connection) -> None:
        timeout_ms = settings.ORACLE_CALL_TIMEOUT_MS
        try:
            setattr(connection, "call_timeout", timeout_ms)
        except Exception:
            try:
                setattr(connection, "callTimeout", timeout_ms)
            except Exception:
                pass
