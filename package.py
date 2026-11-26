"""Build the standalone source distribution and Windows launchers."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent


def build():
    version = (ROOT / 'VERSION').read_text().strip()
    output = ROOT / 'dist' / f'PhasJournal_{version}.zip'
    output.parent.mkdir(exist_ok=True)
    suffixes = {'.py', '.bat', '.json', '.md', '.txt', '.js', '.cjs', '.css', '.html'}
    special = {'.gitignore', '.gitattributes', 'VERSION'}
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob('*')):
            relative = path.relative_to(ROOT)
            if (not path.is_file() or
                    any(part in {'.git', '__pycache__', 'dist', 'build', '.venv', 'venv'} for part in relative.parts)):
                continue
            if path.suffix in suffixes or relative.as_posix() in special:
                archive.write(path, 'PhasJournal/' + relative.as_posix())
    print(output)
    return output


if __name__ == '__main__':
    build()
