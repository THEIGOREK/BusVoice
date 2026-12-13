"""Печатает версию программы (нужно скриптам сборки)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import version
print(version.VERSION)
