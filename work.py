"""Repository-relative paths for evidence selection."""
import pathlib


def local_path(root, name, prefix=None):
    if not isinstance(name, str) or name.startswith('/') or any(part in ('', '.', '..') for part in name.split('/')):
        raise ValueError('Expected a literal repository-relative path')
    relative = pathlib.PurePosixPath(name)
    if prefix and (relative.parts[0] != prefix or len(relative.parts) < 2):
        raise ValueError(f'Expected a path inside {prefix}/')
    p = root
    for part in relative.parts:
        p /= part
        if p.is_symlink():
            raise ValueError('Symlink not allowed in work evidence or snapshot path')
    return p
