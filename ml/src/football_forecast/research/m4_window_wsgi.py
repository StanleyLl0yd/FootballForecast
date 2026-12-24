"""Private no-cache WSGI transport for the shared window admission function."""
from collections.abc import Callable, Mapping

from football_forecast.research.m4_window_http import admit_http

_STATUS = {200: "OK", 403: "Forbidden", 405: "Method Not Allowed",
           409: "Conflict", 503: "Service Unavailable"}


def window_application(
    execute: Callable,
    runtime_env: Mapping[str, str],
    *,
    path: str = "/api/m4-window",
):
    """Build the WSGI app without connecting to the DB or starting a worker."""
    def application(environ, start_response):
        if environ.get("PATH_INFO") != path:
            status, marker = 403, "M4_DISPATCH_REFUSED"
        else:
            status, marker = admit_http(
                method=environ.get("REQUEST_METHOD", ""),
                query=environ.get("QUERY_STRING", ""),
                content_type=environ.get("CONTENT_TYPE", ""),
                content_length=environ.get("CONTENT_LENGTH", ""),
                transfer_encoding=environ.get("HTTP_TRANSFER_ENCODING", ""),
                signature=environ.get("HTTP_X_M4_SIGNATURE", ""),
                read_body=lambda size: environ["wsgi.input"].read(size),
                env=runtime_env,
                execute=execute,
            )
        body = marker.encode("ascii")
        headers = [
            ("Content-Type", "text/plain; charset=utf-8"),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("Content-Length", str(len(body))),
        ]
        if status == 405:
            headers.append(("Allow", "POST"))
        start_response(f"{status} {_STATUS[status]}", headers)
        return [b"" if environ.get("REQUEST_METHOD") == "HEAD" else body]

    return application
