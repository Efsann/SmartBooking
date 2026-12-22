"""One-shot public SmartBooking availability check."""
import argparse
import json
import ssl
import sys
import time
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def check(base, path, timeout):
    started = time.monotonic()
    status = None
    detail = ""
    ok = False
    try:
        request = Request(base.rstrip("/") + path, method="GET")
        with urlopen(request, timeout=timeout, context=ssl.create_default_context()) as response:
            status = response.status
            ok = status == 200
            if path in ("/api/health", "/api/ready") and ok:
                raw = response.read(4097)
                if len(raw) > 4096:
                    raise ValueError("JSON response too large")
                data = json.loads(raw)
                expected = "ready" if path == "/api/ready" else "ok"
                ok = isinstance(data, dict) and data.get("status") == expected
                if not ok:
                    detail = "unexpected JSON status"
    except HTTPError as exc:
        status = exc.code
        ok = False
        detail = "HTTP error"
    except (URLError, OSError, HTTPException, ValueError) as exc:
        ok = False
        detail = type(exc).__name__
    elapsed = (time.monotonic() - started) * 1000
    return ok, status, elapsed, detail


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="https://smartbooking.dpdns.org")
    parser.add_argument("--timeout", type=float, default=5)
    args = parser.parse_args(argv)
    try:
        url = urlsplit(args.base_url)
        valid = (url.scheme in ("http", "https") and url.hostname and
                 not url.username and not url.password and not url.query and
                 not url.fragment and url.path in ("", "/"))
        if not valid or not 0 < args.timeout < float("inf"):
            raise ValueError
        _ = url.port
    except ValueError:
        parser.error("provide a base HTTP(S) origin without credentials and a positive timeout")
    success = True
    for path in ("/", "/api/health", "/api/ready"):
        ok, status, elapsed, detail = check(args.base_url, path, args.timeout)
        print(f"{'PASS' if ok else 'FAIL'} {path} HTTP {status or '-'} {elapsed:.0f} ms {detail}".rstrip())
        success = success and ok
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
