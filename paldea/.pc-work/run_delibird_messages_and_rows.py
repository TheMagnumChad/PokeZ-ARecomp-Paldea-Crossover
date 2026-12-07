"""Validate native stone messages and inspect retained registration rows serially."""
from pathlib import Path
import runpy

folder=Path(__file__).resolve().parent
for name in ('inspect_delibird_catalogue_rows.py','add_delibitite_messages.py'):
    runpy.run_path(str(folder/name),run_name='__main__')
