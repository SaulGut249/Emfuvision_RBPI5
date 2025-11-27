from pathlib import Path


def valid_Rute(path: Path, base: Path) -> bool:
    try:
        return path.is_relative_to(base)  # py>=3.9
    except AttributeError:
        try:
            path.relative_to(base)
            return True
        except ValueError:
            return False