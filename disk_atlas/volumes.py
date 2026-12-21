"""Erkennung der eingehängten Laufwerke."""
from __future__ import annotations

import os
from dataclasses import dataclass

from PySide6.QtCore import QStorageInfo

_PSEUDO_FS = {"tmpfs", "devtmpfs", "proc", "sysfs", "cgroup", "cgroup2", "overlay", "squashfs",
              "devpts", "securityfs", "debugfs", "tracefs", "fusectl", "configfs", "pstore",
              "bpf", "autofs", "mqueue", "hugetlbfs", "ramfs", "efivarfs", "binfmt_misc"}
_PSEUDO_PREFIX = ("/proc", "/sys", "/dev", "/run", "/snap", "/boot/efi")


@dataclass
class VolumeInfo:
    path: str
    name: str
    fs: str
    total: int
    free: int

    @property
    def used(self) -> int:
        return max(0, self.total - self.free)


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(path)).rstrip("\\/") or os.sep


def list_volumes() -> list[VolumeInfo]:
    out: list[VolumeInfo] = []
    for v in QStorageInfo.mountedVolumes():
        try:
            if not v.isValid() or not v.isReady():
                continue
            total = v.bytesTotal()
            if total <= 0:
                continue
            fs = bytes(v.fileSystemType()).decode(errors="ignore")
            root = v.rootPath()
            if os.name != "nt" and (fs in _PSEUDO_FS or root.startswith(_PSEUDO_PREFIX)):
                continue
            name = v.displayName() or v.name() or root
            out.append(VolumeInfo(os.path.abspath(root), name, fs, total, v.bytesAvailable()))
        except Exception:
            continue
    out.sort(key=lambda x: x.path.lower())
    return out


def match_volume(path: str) -> VolumeInfo | None:
    """Gibt das Laufwerk zurück, wenn path genau dessen Wurzel ist."""
    target = _norm(path)
    for v in list_volumes():
        if _norm(v.path) == target:
            return v
    return None
