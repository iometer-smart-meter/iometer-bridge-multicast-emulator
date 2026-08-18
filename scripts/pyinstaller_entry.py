"""PyInstaller entry point.

Not part of the iometer_emulator package: PyInstaller runs its target
script as a top-level module, which breaks the package's relative imports
if pointed at src/iometer_emulator/__main__.py directly. This wrapper uses
an absolute import instead, which PyInstaller's analysis follows correctly.
"""

from iometer_emulator.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
