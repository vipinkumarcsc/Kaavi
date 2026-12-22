#!/usr/bin/env python3
"""KAAVI - DARK OPS: defensive, authorized security assessment toolkit."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
import platform
import socket
import ssl
import sys
import time
from pathlib import Path
from typing import Any

VERSION = "0.1.0"
BANNER = r"""
 _  __   _    _   _ _____
| |/ /  / \  | | | |_   _|
| ' /  / _ \ | | | | | |
| . \ / ___ \| |_| | | |
|_|\_/_/   \_\\___/  |_|
       D A R K   O P S
"""


def color(text: str, code: str) -> str:
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{code}m{text}\033[0m"


def heading(text: str) -> None:
    print(color(f"\n[+] {text}", "1;33"))


def valid_host(host: str) -> str:
    host = host.strip()
    if not host or any(c.isspace() for c in host):
        raise ValueError("Enter a valid hostname or IP address.")
    return host


def parse_ports(value: str) -> list[int]:
    ports: set[int] = set()
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start, end = int(a), int(b)
            if start > end:
                raise ValueError(f"Invalid port range: {part}")
            ports.update(range(start, end + 1))
        else:
            ports.add(int(part))
    if not ports or min(ports) < 1 or max(ports) > 65535:
        raise ValueError("Ports must be between 1 and 65535.")
    if len(ports) > 256:
        raise ValueError("Maximum 256 ports per scan in this version.")
    return sorted(ports)


def scan_ports(host: str, ports: list[int], timeout: float) -> dict[str, Any]:
    results = []
    try:
        addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        resolved = sorted({item[4][0] for item in addresses})
    except socket.gaierror as exc:
        raise RuntimeError(f"Could not resolve {host}: {exc}") from exc
    target_ip = resolved[0]
    heading(f"TCP inventory: {host} ({target_ip})")
    print(color("This performs TCP connect checks only; no exploitation or credential attempts.", "90"))
    for port in ports:
        sock = socket.socket(socket.AF_INET6 if ":" in target_ip else socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            result = sock.connect_ex((target_ip, port))
            if result == 0:
                try:
                    service = socket.getservbyport(port, "tcp")
                except OSError:
                    service = "unknown"
                row = {"port": port, "state": "open", "service_hint": service}
                results.append(row)
                print(color(f"  OPEN  {port:<5} {service}", "32"))
        except OSError:
            pass
        finally:
            sock.close()
    print(f"\nOpen ports: {len(results)} / {len(ports)} checked")
    return {"target": host, "resolved_ip": target_ip, "checked_ports": ports, "open_ports": results}


def inspect_tls(host: str, port: int, timeout: float) -> dict[str, Any]:
    heading(f"TLS certificate inspection: {host}:{port}")
    context = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as raw:
        with context.wrap_socket(raw, server_hostname=host) as conn:
            cert = conn.getpeercert()
            cipher = conn.cipher()
            not_after = cert.get("notAfter")
            expires = None
            days_left = None
            if not_after:
                expiry = dt.datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=dt.timezone.utc)
                expires = expiry.isoformat()
                days_left = (expiry - dt.datetime.now(dt.timezone.utc)).days
            subject = ", ".join("=".join(x) for group in cert.get("subject", []) for x in group)
            issuer = ", ".join("=".join(x) for group in cert.get("issuer", []) for x in group)
            data = {"host": host, "port": port, "tls_version": conn.version(), "cipher": cipher[0] if cipher else None,
                    "certificate_subject": subject, "certificate_issuer": issuer, "expires_at": expires, "days_until_expiry": days_left}
    for key, value in data.items():
        print(f"  {key}: {value}")
    if days_left is not None and days_left < 0:
        print(color("  WARNING: certificate is expired", "1;31"))
    elif days_left is not None and days_left < 30:
        print(color("  WARNING: certificate expires in under 30 days", "1;33"))
    return data


def read_meminfo() -> tuple[int | None, int | None]:
    try:
        values = {}
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                key, val = line.split(":", 1)
                values[key] = int(val.strip().split()[0])
        total = values.get("MemTotal")
        available = values.get("MemAvailable")
        if total is not None and available is not None:
            return total // 1024, (total - available) // 1024
    except (OSError, ValueError):
        pass
    return None, None


def system_status() -> dict[str, Any]:
    heading("Local system status")
    load = None
    try:
        load = list(os.getloadavg())
    except (AttributeError, OSError):
        pass
    total_mb, used_mb = read_meminfo()
    data = {"timestamp": dt.datetime.now(dt.timezone.utc).isoformat(), "hostname": socket.gethostname(),
            "platform": platform.platform(), "python": platform.python_version(), "cpu_count": os.cpu_count(),
            "load_average_1_5_15": load, "memory_total_mb": total_mb, "memory_used_mb": used_mb}
    for key, value in data.items():
        print(f"  {key}: {value}")
    if total_mb and used_mb is not None:
        pct = used_mb / total_mb * 100
        print(f"  memory_usage_percent: {pct:.1f}%")
        if pct >= 90:
            print(color("  ALERT: high memory usage", "1;31"))
    if load and os.cpu_count() and load[0] > os.cpu_count() * 1.5:
        print(color("  ALERT: elevated system load", "1;33"))
    return data


def save_report(data: dict[str, Any], output: str) -> Path:
    path = Path(output).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    print(color(f"[+] Report saved: {path}", "32"))
    return path


def interactive() -> int:
    print(color(BANNER, "1;33"))
    print(color(f"KAAVI {VERSION} | Defensive Security Toolkit", "1;36"))
    print("Use only on systems and networks you own or are explicitly authorized to assess.\n")
    while True:
        print("  1) Local system status")
        print("  2) Authorized TCP port inventory")
        print("  3) TLS certificate inspection")
        print("  4) Exit")
        choice = input("\nkaavi> ").strip()
        try:
            if choice == "1":
                system_status()
            elif choice == "2":
                host = valid_host(input("Target hostname/IP (authorized only): "))
                ports = parse_ports(input("Ports (e.g. 22,80,443 or 1-100): "))
                ack = input("Confirm you have authorization (type YES): ").strip()
                if ack != "YES":
                    print("Scan cancelled: authorization not confirmed.")
                    continue
                result = scan_ports(host, ports, 0.5)
                if input("Save JSON report? [y/N]: ").strip().lower() == "y":
                    save_report({"tool": "KAAVI", "version": VERSION, "scan": result}, "kaavi-report.json")
            elif choice == "3":
                host = valid_host(input("TLS hostname: "))
                port = int(input("Port [443]: ").strip() or "443")
                if not 1 <= port <= 65535:
                    raise ValueError("Port must be between 1 and 65535.")
                inspect_tls(host, port, 5.0)
            elif choice in {"4", "q", "quit", "exit"}:
                print("KAAVI closed.")
                return 0
            else:
                print("Choose 1, 2, 3, or 4.")
        except (ValueError, RuntimeError, OSError) as exc:
            print(color(f"[!] {exc}", "1;31"))
        print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kaavi", description="KAAVI - DARK OPS defensive security toolkit")
    parser.add_argument("--version", action="version", version=f"KAAVI {VERSION}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="show local system status")
    scan = sub.add_parser("scan", help="perform authorized TCP port inventory")
    scan.add_argument("host")
    scan.add_argument("--ports", default="22,80,443", help="ports/ranges, maximum 256 ports")
    scan.add_argument("--timeout", type=float, default=0.5)
    scan.add_argument("--authorized", action="store_true", help="confirm authorization to scan this target")
    scan.add_argument("--output", help="write JSON report to this path")
    tls = sub.add_parser("tls", help="inspect a TLS certificate")
    tls.add_argument("host")
    tls.add_argument("--port", type=int, default=443)
    tls.add_argument("--timeout", type=float, default=5.0)
    tls.add_argument("--output", help="write JSON report to this path")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command is None:
            return interactive()
        if args.command == "status":
            data = system_status()
            return 0
        if args.command == "scan":
            if not args.authorized:
                parser.error("scan requires --authorized; scan only systems you own or have permission to assess")
            if not 0.1 <= args.timeout <= 5:
                parser.error("--timeout must be between 0.1 and 5 seconds")
            data = scan_ports(valid_host(args.host), parse_ports(args.ports), args.timeout)
        elif args.command == "tls":
            if not 1 <= args.port <= 65535 or not 0.5 <= args.timeout <= 30:
                parser.error("invalid TLS port or timeout")
            data = inspect_tls(valid_host(args.host), args.port, args.timeout)
        else:
            parser.print_help()
            return 0
        if args.output:
            save_report({"tool": "KAAVI", "version": VERSION, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(), "result": data}, args.output)
        return 0
    except (ValueError, RuntimeError, OSError) as exc:
        print(color(f"[!] {exc}", "1;31"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
