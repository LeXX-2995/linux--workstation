#!/usr/bin/env python3
"""Set VS Code's runtime keyring without rewriting its JSONC preferences."""
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/|\s+|[^\s"{}\[\],:/]+|.', re.DOTALL)
KEY = "password-store"
VALUE = "kwallet6"


def update(source):
    tokens = [
        m for m in TOKEN.finditer(source)
        if not m.group().isspace() and not m.group().startswith(("//", "/*"))
    ]
    # Validate JSONC, allowing comments and trailing commas.
    parsed = json.loads(" ".join(
        t.group() for i, t in enumerate(tokens)
        if not (t.group() == "," and i + 1 < len(tokens)
                and tokens[i + 1].group() in ("}", "]"))
    ))
    if not isinstance(parsed, dict):
        raise ValueError("argv.json must contain an object")

    matches = []
    depth = 0
    for i, token in enumerate(tokens):
        value = token.group()
        if (depth == 1 and value.startswith('"') and
                tokens[i - 1].group() in ("{", ",") and
                i + 2 < len(tokens) and tokens[i + 1].group() == ":" and
                json.loads(value) == KEY):
            matches.append(tokens[i + 2])
        if value in ("{", "["):
            depth += 1
        elif value in ("}", "]"):
            depth -= 1
    if len(matches) > 1:
        raise ValueError("Duplicate password-store entries; resolve manually")
    if matches:
        target = matches[0]
        if not target.group().startswith('"'):
            raise ValueError("password-store must be a string")
        if json.loads(target.group()) == VALUE:
            return source
        return source[:target.start()] + json.dumps(VALUE) + source[target.end():]

    start = tokens[0].end()
    newline = "\r\n" if "\r\n" in source else "\n"
    entry = f'{newline}    "{KEY}": "{VALUE}"'
    if parsed:
        entry += ","
    if not source[start:].startswith(("\n", "\r")):
        entry += newline
    return source[:start] + entry + source[start:]


def main():
    path = Path(sys.argv[1])
    if path.is_symlink():
        raise ValueError("Refusing to replace a symlinked argv.json")
    source = path.read_bytes().decode("utf-8-sig") if path.exists() else "{}\n"
    result = update(source)
    if result == source:
        print("unchanged")
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            os.fchmod(tmp.fileno(), mode)
            tmp.write(result.encode("utf-8"))
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    print("changed")


if __name__ == "__main__":
    main()
