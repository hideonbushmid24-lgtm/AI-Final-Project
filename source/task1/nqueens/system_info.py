"""Portable helpers for recording benchmark environment details."""

import platform
import subprocess


def get_processor_name() -> str:
    """Return a human-readable CPU model name when available."""
    system = platform.system()

    if system == "Windows":
        try:
            import winreg

            registry_path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registry_path) as key:
                value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            if isinstance(value, str) and value.strip():
                return value.strip()
        except (ImportError, OSError):
            pass

    elif system == "Linux":
        try:
            with open("/proc/cpuinfo", encoding="utf-8") as cpuinfo:
                for line in cpuinfo:
                    key, separator, value = line.partition(":")
                    if separator and key.strip().lower() in {"model name", "hardware"}:
                        if value.strip():
                            return value.strip()
        except OSError:
            pass

    elif system == "Darwin":
        try:
            result = subprocess.run(
                ["sysctl", "-n", "machdep.cpu.brand_string"],
                check=True, capture_output=True, text=True, timeout=3,
            )
            if result.stdout.strip():
                return result.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass

    return platform.processor().strip() or "Unknown"


def get_physical_core_count() -> int | None:
    """Return physical CPU core count when the OS exposes it."""
    system = platform.system()

    if system == "Windows":
        try:
            result = subprocess.run(
                [
                    "powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_Processor | "
                    "Measure-Object -Property NumberOfCores -Sum).Sum",
                ],
                check=True, capture_output=True, text=True, timeout=5,
            )
            value = int(result.stdout.strip())
            return value if value > 0 else None
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    if system == "Linux":
        try:
            core_ids = set()
            block: dict[str, str] = {}

            def record_block() -> None:
                if "core id" in block:
                    core_ids.add((block.get("physical id", "0"), block["core id"]))

            with open("/proc/cpuinfo", encoding="utf-8") as cpuinfo:
                for line in cpuinfo:
                    if not line.strip():
                        record_block()
                        block = {}
                        continue
                    key, separator, value = line.partition(":")
                    if separator:
                        block[key.strip().lower()] = value.strip()
            record_block()
            return len(core_ids) or None
        except OSError:
            return None

    if system == "Darwin":
        try:
            result = subprocess.run(
                ["sysctl", "-n", "hw.physicalcpu"],
                check=True, capture_output=True, text=True, timeout=3,
            )
            value = int(result.stdout.strip())
            return value if value > 0 else None
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    return None
