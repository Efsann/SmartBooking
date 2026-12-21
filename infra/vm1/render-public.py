"""Render the named tunnel and host checks from a reviewed SmartBooking release."""
import os
import re
import sys
from pathlib import Path
from uuid import UUID


def render(release: Path, state: Path, hostname: str, tunnel: str):
    if len(hostname) > 253 or len(hostname.split(".")) < 2 or any(
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
        for part in hostname.split(".")
    ):
        raise ValueError("Expected an exact lowercase DNS hostname")
    ingress = (release / "infra/vm1/cloudflared.example.yml").read_text()
    ingress = ingress.replace("REPLACE_WITH_TUNNEL_UUID", str(UUID(tunnel)))
    ingress = ingress.replace("booking.example.invalid", hostname)
    nginx = (release / "frontend/nginx.conf").read_text()
    if "set_real_ip_from 172.30.243.2;" not in nginx or nginx.count("listen 8080;") != 1:
        raise ValueError("Review the trusted connector and listen directives first")
    # realip_remote_addr is the TCP peer before Nginx applies CF-Connecting-IP.
    # Accept local health checks only on internal connections. Fail closed on a
    # missing or unexpected scheme from the connector.
    checks = """
    map "$realip_remote_addr:$http_x_forwarded_proto" $redirect_https {
        default 0;
        "172.30.243.2:https" 0;
        ~^172[.]30[.]243[.]2: 1;
    }
    map "$realip_remote_addr:$host" $invalid_tunnel_host {
        default 0;
        "172.30.243.2:PUBLIC_DOMAIN" 0;
        ~^172[.]30[.]243[.]2: 1;
    }
    server {
        listen 8080 default_server;
        server_name _;
        return 421;
    }
    server {
        listen 8080;
        server_name PUBLIC_DOMAIN localhost 127.0.0.1 web;
        if ($invalid_tunnel_host) { return 421; }
        if ($redirect_https) { return 308 https://PUBLIC_DOMAIN$request_uri; }"""
    marker = "    server {\n        listen 8080;"
    if marker not in nginx or f"hostname: {hostname}" not in ingress or "http_status:404" not in ingress:
        raise ValueError("Unrecognized public ingress templates")
    nginx = nginx.replace(marker, checks.replace("PUBLIC_DOMAIN", hostname))
    for filename, data in (("cloudflared.yml", ingress), ("nginx.public.conf", nginx)):
        target = state / filename
        tmp = state / (filename + ".next")
        tmp.write_text(data)
        tmp.chmod(0o444)
        tmp.replace(target)


if __name__ == "__main__":
    os.umask(0o077)
    render(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
