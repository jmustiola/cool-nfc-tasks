#!/usr/bin/env python3
"""Chequeo paralelo de servicios LAN desde profiles/<alias>.txt.

Formato por linea:
    nombre | tipo | destino | esperado

Tipos:
    http, https  -> URL local; esperado: codigos (ej. 200,302) y opcional ;insecure
    tcp          -> host:puerto
    icmp         -> ipv4_rfc1918
"""
import ipaddress
import re
import socket
import urllib
import urllib.request
import urllib.error
from urllib.parse import urlparse
import ssl
import time
import subprocess
from pathlib import Path
import os
import sys
from concurrent.futures import ThreadPoolExecutor

ALIAS_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,31}$")
HOST_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
)
LOCAL_SUFFIXES = (".lan", ".local", ".internal", ".home.arpa")
RFC1918 = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)
MAX_FILE_BYTES = 16384
MAX_SERVICES = 20
TIMEOUT_S = 3.0
MAX_WORKERS = 8

def is_rfc1918_ipv4(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    return isinstance(ip, ipaddress.IPv4Address) and any(ip in net for net in RFC1918)

def is_allowed_host(host: str) -> bool:
    h = host.lower().rstrip(".")
    if is_rfc1918_ipv4(h):
        return True
    if not HOST_RE.match(h):
        return False
    return any(h.endswith(suffix) for suffix in LOCAL_SUFFIXES)

def resolve_lan_ipv4(host: str) -> str:
    h = host.lower().rstrip(".")
    if is_rfc1918_ipv4(h):
        return h
    if not is_allowed_host():
        raise ValueError("Host fuera de LAN")

    infos = socket.getaddrinfo(h, None, family=socket.AF_INET, type=socket.SOCK_STREAM)
    if not infos:
        raise ValueError("Sin registro A")
    ip = infos[0][4][0]
    if not is_rfc1918_ipv4(ip):
        raise ValueError(f"IP resuelta no es privada ({ip})")
    return ip

def parse_host_port(target: str, default_port: int | None = None) -> tuple[str, int]:
    if ":" in target:
        host, port_str = target.split(":")
        if not port_str.isdigit():
            raise ValueError("Puerto no valido")
        port = int(port_str)
    elif default_port is not None:
        host, port = target, default_port
    else:
        raise ValueError("Falta puerto")

    if not (1 <= port <= 65535):
        raise ValueError("Puerto fuera de rango")
    if not is_allowed_host(host):
        raise ValueError("Host no permitido")
    return host, port

def parse_http_expected(raw: str) -> tuple[set[int], bool]:
    codes: set[int] = set()
    insecure = False
    for token in (t.strip().lower() for t in raw.replace(";", ",").split(",") if t.strip()):
        if token == "insecure":
            insecure = True
        elif token.isdigit() and 100 <= int(token) <= 599:
            codes.add(int(token))
        else:
            raise ValueError(f"Esperado invalido ({token})")
    return (codes or {200}), insecure

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def check_http(target: str, expected: str) -> tuple[bool, str]:
    parsed = urlparse(target)
    if parsed.scheme not in ("http", "https"):
        return False, "esquema invalido"
    if parsed.username or parsed.password:
        return False, "no se permiten credenciales en url"
    host = parsed.hostname
    if not host or not is_allowed_host(host):
        return False, "host no valido"
    codes, insecure = parse_http_expected(expected)
    resolve_lan_ipv4(host)

    handlers: list[urllib.request.BaseHandler] = [
        urllib.request.ProxyHandler({}),
        NoRedirect()
    ]

    if parsed.scheme == "https":
        ctx = ssl.create_default_context()
        if insecure:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        handlers.append(urllib.request.HTTPSHandler(context=ctx))

    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(
        target,
        method="GET",
        headers={"User-Agent": "nfc-lan-healthcheck/0.1"}
    )
    t0 = time.monotonic()
    try:
        with opener.open(req, timeout=TIMEOUT_S) as resp:
            code = resp.status
    except urllib.error.HTTPError as exc:
        code = exc.code
    except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        return False, f"HTTP err ({type(reason).__name__})"
    ms = int((time.monotonic() - t0) * 1000)
    if code in codes:
        return True, f"HTTP {code} {ms}ms"
    return False, f"HTTP {code} (esp {','.join(map(str, sorted(codes)))})"

def check_tcp(target: str) -> tuple[bool, str]:
    host, port = parse_host_port(target)
    ip = resolve_lan_ipv4(host)
    t0 = time.monotonic()
    try:
        with socket.create_connection((ip, port), timeout=TIMEOUT_S):
            ms = int((time.monotonic() - t0) * 1000)
            return True, f"TCP {ms}ms"
    except (TimeoutError, socket.timeout):
        return False, "TCP timeout"
    except OSError as exc:
        return False, f"TCP err ({exc.errno or type(exc).__name__})"

def check_icmp(target: str) -> tuple[bool, str]:
    if not is_rfc1918_ipv4(target):
        return False, "ICMP requiere IPv4 RFC1918"
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            ["ping", "-c", "1", "-W", str(int(TIMEOUT_S)), target],
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=TIMEOUT_S + 1.5,
            check=False
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False, "ICMP timeout/no disp"
    ms = int((time.monotonic() - t0) * 1000)
    return (True, f"ICMP {ms}ms") if proc.returncode == 0 else (False, "ICMP sin resp")

def run_entry(entry: tuple[str, str, str, str]) -> tuple[str, bool, str]:
    name, kind, target, expected = entry
    try:
        if kind in ("http", "https"):
            ok, detail = check_http(target, expected)
        elif kind == "tcp":
            ok, detail = check_tcp(target)
        elif kind == "icmp":
            ok, detail = check_icmp(target)
        else:
            ok, detail = False, f"tipo invalido ({kind})"
    except (ValueError, socket.gaierror, OSError) as exc:
        ok, detail = False, str(exc) or type(exc).__name__
    return name, ok, detail

def load_profile(profiles_dir: Path, alias: str) -> list[tuple[str, str, str, str]]:
    if not ALIAS_RE.match(alias):
        raise ValueError("alias invalido")
    base = profiles_dir.resolve(strict=True)
    candidate = (base / f"{alias}.txt").resolve(strict=True)
    if not candidate.is_relative_to(base) or not candidate.is_file():
        raise ValueError("ruta de perfil no permitida")
    if candidate.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("perfil excede 16KB")

    entries: list[tuple[str, str, str, str]] = []
    for lineno, raw_line in enumerate(candidate.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3 or len(parts) > 4:
            raise ValueError(f"linea {lineno}: formato invalido")
        name, kind, target = parts[0], parts[1].lower(), parts[2]
        expected = parts[3] if len(parts) == 4 else ""
        if not NAME_RE.match(name):
            raise ValueError(f"linea {lineno}: nombre invalido")
        if kind not in ("http", "https", "tcp", "icmp"):
            raise ValueError(f"linea {lineno}: tipo no soportado")
        if not target:
            raise ValueError(f"linea {lineno}: destino vacio")
        entries.append((name, kind, target, expected))
        if len(entries) > MAX_SERVICES:
            raise ValueError(f"maximo {MAX_SERVICES} servicios por perfil")
    if not entries:
        raise ValueError("perfil vacio")

    return entries

def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("ERR: uso check.py <alias> [carpeta_perfiles]")
        return 2
    alias = argv[1].strip().lower()
    if alias.startswith("health:"):
        alias = alias.split(":", 1)[1].strip()
    env_dir = os.environ.get("LAN_HEALTH_PROFILES")
    if len(argv) >= 3:
        profiles_dir = Path(argv[2])
    elif env_dir:
        profiles_dir = Path(env_dir)
    else:
        profiles_dir = Path(__file__).parent / "profiles"
    try:
        entries = load_profile(profiles_dir, alias)
    except FileNotFoundError:
        print(f"ERR: no existe perfil '{alias}'")
        return 2
    except ValueError as exc:
        print(f"ERR: {exc}")
        return 2

    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(entries))) as pool:
        results = list(pool.map(run_entry, entries))

    ok_count = sum(1 for _, ok, _ in results if ok)
    fails = [f"{name} ({detail})" for name, ok, detail in results if not ok]
    total = len(results)

    if not fails:
        print(f"[{alias}] {ok_count}/{total} OK")
    else:
        print(f"[{alias}] {ok_count}/{total} OK | FAIL: {', '.join(fails)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))