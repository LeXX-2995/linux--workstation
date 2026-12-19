#!/usr/bin/env python3
"""Set one top-level VS Code JSONC setting, preserving all unrelated text."""
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

KEY = "dotnet.build.useBuildX"
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/|\s+|[{}\[\]:,]|[^{}\[\]:,/"\s]+')

def tokens(text):
    result = []
    end = 0
    for match in TOKEN.finditer(text):
        if match.start() != end:
            raise ValueError("Unsupported JSONC syntax")
        end = match.end()
        value = match.group()
        if not (value.isspace() or value.startswith(("//", "/*"))):
            result.append(match)
    if end != len(text):
        raise ValueError("Unsupported JSONC syntax")
    return result

def normalized(items):
    return " ".join(
        m.group() for i, m in enumerate(items)
        if not (m.group() == "," and i+1 < len(items)
                and items[i+1].group() in ("}", "]"))
    )

def change(text):
    items = tokens(text)
    data = json.loads(normalized(items))
    if not isinstance(data, dict):
        raise ValueError("VS Code settings must be a JSONC object")
    if KEY in data and data[KEY] is False:
        return text
    depth = 0
    for i, token in enumerate(items):
        value = token.group()
        if value in ("{", "["):
            depth += 1
        elif value in ("}", "]"):
            depth -= 1
        elif depth == 1 and value.startswith('"') and json.loads(value) == KEY:
            if i+2 >= len(items) or items[i+1].group() != ":":
                continue
            old = items[i+2]
            if old.group() not in ("true", "false", "null"):
                raise ValueError("Unexpected BuildX setting type; edit it manually")
            if old.group() == "false":
                continue
            new = text[:old.start()] + "false" + text[old.end():]
            if json.loads(normalized(tokens(new))).get(KEY) is not False:
                raise ValueError("Duplicate BuildX setting; edit it manually")
            return new
    if KEY in data:
        raise ValueError("Could not safely locate BuildX setting")
    pos = items[0].end()
    suffix = "," if len(items) > 2 else ""
    return text[:pos] + '\n    "' + KEY + '": false' + suffix + text[pos:]

def main():
    path = Path.home() / ".config/Code/User/settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("VS Code settings is a symlink; configure BuildX manually")
    exists = path.exists()
    text = path.read_text(encoding="utf-8-sig") if exists else "{}\n"
    new = change(text)
    if exists and new == text:
        print("UNCHANGED")
        return
    if exists:
        with tempfile.NamedTemporaryFile(prefix="settings.json.before-buildx-", dir=path.parent, delete=False) as backup:
            backup_path = Path(backup.name)
        shutil.copy2(path, backup_path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as dest:
        dest.write(new)
        temp = Path(dest.name)
    try:
        if exists:
            shutil.copymode(path, temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    print("CHANGED")

if __name__ == "__main__":
    main()
