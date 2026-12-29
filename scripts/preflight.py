#!/usr/bin/env python3
"""Validate the approved Ubuntu package set with APT, without installing it."""

import argparse
import ast
import pathlib
import re
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
# The roles below configure their own external, signed repositories first.
EXTERNAL_REPOSITORY_ROLES = {"ide", "anydesk", "daily_apps"}


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def resolve_package_template(template, variables):
    # Only the two explicitly used list-template forms are supported.
    # Fail closed if a future role introduces an unrecognised expression.
    direct = re.fullmatch(r"\{\{\s*([a-zA-Z_][a-zA-Z_0-9]*)\s*\}\}", template)
    if direct:
        return variables[direct[1]]
    combined = re.fullmatch(
        r"\{\{\s*(\[.*\])\s*\+\s*\(([a-zA-Z_][a-zA-Z_0-9]*)\s*\|\s*default\(\[\]\)\)\s*\}\}",
        template,
    )
    if combined:
        return ast.literal_eval(combined[1]) + variables.get(combined[2], [])
    raise ValueError(f"Unsupported approved-package expression: {template!r}")


def apt_names(tasks, variables):
    if not isinstance(tasks, list):
        return
    for task in tasks:
        if not isinstance(task, dict):
            continue
        apt = task.get("ansible.builtin.apt")
        if isinstance(apt, dict) and "name" in apt:
            names = apt["name"]
            if isinstance(names, str) and "{{" in names:
                names = resolve_package_template(names, variables)
            if isinstance(names, str):
                names = [names]
            if not isinstance(names, list):
                raise ValueError(f"Invalid package list: {names!r}")
            for name in names:
                if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", name):
                    raise ValueError(f"Unexpected package name: {name!r}")
                yield name
        for key in ("block", "rescue", "always"):
            yield from apt_names(task.get(key), variables)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="elitebook")
    parser.add_argument("--tags", default="all")
    parser.add_argument("--print-only", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.profile):
        parser.error("Invalid profile name")

    profile = read_yaml(ROOT / "profiles" / f"{args.profile}.yml")
    play = read_yaml(ROOT / "playbook.yml")[0]
    available = {role["role"] for role in play["roles"]}
    selected = set(args.tags.split(","))
    if selected == {"all"}:
        selected = {role['role'] for role in play['roles']
                    if 'never' not in role.get('tags', [])}
    elif not selected <= available:
        parser.error(f"Unknown roles: {', '.join(sorted(selected - available))}")

    names = set()
    for role in play["roles"]:
        name = role["role"]
        if name not in selected or name in EXTERNAL_REPOSITORY_ROLES:
            continue
        if name == 'postgresql_server' and not profile.get('workstation_postgresql_server_enabled', False):
            continue
        path = ROOT / "roles" / name / "tasks" / "main.yml"
        names.update(apt_names(read_yaml(path), profile))

    packages = sorted(names)
    print(f"Ubuntu packages selected for preflight: {len(packages)}")
    print(" ".join(packages))
    if args.print_only or not packages:
        return 0

    command = ["apt-get", "-s", "--no-remove", "install", "--no-install-recommends", *packages]
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        print(result.stdout, file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        print("APT preflight failed. Check official Ubuntu sources, including universe and updates.", file=sys.stderr)
        return result.returncode
    print("APT simulation passed without package removals.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
