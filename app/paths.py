"""Пути к ресурсам: работает и из исходников, и из собранного .exe (PyInstaller)."""
import os
import sys


def resource(*parts):
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)
