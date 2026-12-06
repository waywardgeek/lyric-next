"""Stage an independently supplied std.ryu without changing an installation.

Only invocation setup lives here. Numerical oracles stay in their graders.
The compiler and other standard-library sources come from the selected build;
stdlib/ryu comes exclusively from the candidate supplied by the caller.
"""
from pathlib import Path
import shutil
import hashlib


def stage_candidate(root: Path, compiler: Path, candidate: Path) -> Path:
    compiler = Path(compiler).resolve(strict=True)
    candidate = Path(candidate).resolve(strict=True)
    installed = compiler.parent / 'stdlib'
    if not installed.is_dir():
        raise ValueError(f'compiler standard library is missing: {installed}')
    destination = root / 'compiler-runtime'
    destination.mkdir()
    # Managed invocation needs the DLL and its runtime/dependency manifests.
    # Copy neighboring managed dependencies too, but never launch an apphost.
    for source in compiler.parent.iterdir():
        if source.is_file() and source.suffix in {'.dll', '.json', '.pdb'}:
            shutil.copy2(source, destination / source.name)
    shutil.copytree(installed, destination / 'stdlib')
    library = destination / 'stdlib' / 'ryu'
    if library.exists():
        shutil.rmtree(library)
    shutil.copytree(candidate, library)
    return destination / compiler.name


def compiler_environment_hashes(compiler: Path) -> dict[str, str]:
    """Fingerprint staging inputs, excluding the separately hashed candidate.

    Include runtime manifests and native standard-library companions as well as
    Lyric sources. Bundled ryu is replaced during staging and is not an input.
    """
    compiler = Path(compiler).resolve(strict=True)
    root = compiler.parent
    installed = root / 'stdlib'
    if not installed.is_dir():
        raise ValueError(f'compiler standard library is missing: {installed}')
    files = [path for path in root.iterdir()
             if path.is_file() and path.suffix in {'.dll', '.json', '.pdb'}]
    files.extend(path for path in installed.rglob('*')
                 if path.is_file() and path.relative_to(installed).parts[0] != 'ryu')
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(files)}
