"""Create a new edit project:  python new_project.py ~/Videos/my-trip [--no-install]"""
import shutil, subprocess, sys
from pathlib import Path
from vlogkit import SKILL

args = [a for a in sys.argv[1:] if not a.startswith('--')]
if len(args) != 1: sys.exit(__doc__)
dst = Path(args[0]).expanduser().resolve()
if dst.exists() and any(dst.iterdir()): sys.exit(f'{dst} already exists and is not empty')
shutil.copytree(SKILL / 'template', dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns('node_modules', '.DS_Store'))
subprocess.run([sys.executable, SKILL / 'scripts/make_sfx.py', dst / 'remotion/public/sfx'], check=True)
if '--no-install' not in sys.argv:
    subprocess.run([shutil.which('npm') or 'npm', 'install', '--no-fund', '--no-audit'], cwd=dst / 'remotion', check=True)
print(f'Project ready: {dst}\nNext: fill STYLE.md with the person, then  cd "{dst}" && python {SKILL}/scripts/ingest.py <footage folder>')
