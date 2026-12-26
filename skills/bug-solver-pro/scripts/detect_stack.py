#!/usr/bin/env python3
"""List frameworks declared in project manifests and the bundled files to read; no writes, no network."""

import argparse
import json
import os
from pathlib import Path
import re
import sys

from core import SKILL_ROOT
from frameworks import framework_context

SKIP = {"node_modules", "vendor", "dist", "build", "target", "venv", "site-packages", "__pycache__", "bin", "obj"}
MAX_DEPTH = 4
MAX_BYTES = 2_000_000
# language -> {framework slug: dependency-name pattern matched against one declared dependency}
RULES = {
    "javascript-typescript": {
        "express": r"express", "nest": r"@nestjs/core", "react": r"react", "nextjs": r"next", "vue": r"vue",
        "nuxt": r"nuxt", "svelte": r"svelte", "sveltekit": r"@sveltejs/kit", "angular": r"@angular/core", "hono": r"hono"},
    "python": {"django": r"django", "fastapi": r"fastapi", "flask": r"flask"},
    "php": {"laravel": r"laravel/framework", "symfony": r"symfony/(?:framework-bundle|http-kernel|symfony)"},
    "java": {"spring": r"org\.springframework(?:\.[a-z.]+)?"},
    "csharp": {"aspnet-core": r"microsoft\.(?:net\.sdk\.web|aspnetcore(?:\.[a-z.]+)?)"},
    "go": {"gin": r"github\.com/gin-gonic/gin", "echo": r"github\.com/labstack/echo(?:/v\d+)?"},
    "rust": {"axum": r"axum", "actix-web": r"actix-web"},
    "ruby": {"rails": r"rails"},
}


def manifest_language(name):
    if name == "package.json":
        return "javascript-typescript"
    if name in ("pyproject.toml", "Pipfile", "setup.py", "setup.cfg") or re.fullmatch(r"requirements[\w.-]*\.(?:txt|in)", name):
        return "python"
    if name.endswith(".csproj"):
        return "csharp"
    return {"composer.json": "php", "pom.xml": "java", "build.gradle": "java", "build.gradle.kts": "java",
            "libs.versions.toml": "java", "go.mod": "go", "Cargo.toml": "rust", "Gemfile": "ruby"}.get(name)


def declared_dependencies(name, text):
    """Return dependency names only. Text formats use narrow patterns, not full parsers."""
    if name in ("package.json", "composer.json"):
        data = json.loads(text)
        keys = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies", "require", "require-dev")
        groups = [data.get(key) for key in keys] if isinstance(data, dict) else []
        return {dep.lower() for group in groups if isinstance(group, dict) for dep in group}
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    # '#' starts a comment in these formats; '//' does in Gradle and go.mod.
    marker = r"(?:^|\s)//.*$" if name.startswith("build.gradle") or name == "go.mod" else r"(?:^|\s)#.*$"
    if not name.endswith((".csproj", ".xml")):
        text = re.sub(marker, "", text, flags=re.MULTILINE)
    if name.endswith(".csproj"):
        found = re.findall(r'(?:Sdk|Include)\s*=\s*"([^"]+)"', text)
    elif name == "pom.xml":
        found = re.findall(r"<groupId>\s*([^<\s]+)\s*</groupId>", text)
    elif name == "Gemfile":
        found = re.findall(r"""^\s*gem[\s(]+["']([^"']+)["']""", text, re.MULTILINE)
    elif name == "go.mod":
        found = re.findall(r"^\s*(?:require\s+)?([\w.-]+\.[\w.-]+/[^\s]+)\s+v", text, re.MULTILINE)
    elif name.startswith("build.gradle") or name == "libs.versions.toml":
        found = re.findall(r"""["']([\w.-]+)(?::[^"']*)?["']""", text)
    elif name.startswith("requirements"):
        found = re.findall(r"^\s*([A-Za-z0-9][\w.-]*)", text, re.MULTILINE)
    else:
        # TOML/INI/setup.py: keys, table names such as [dependencies.axum], and quoted requirement strings.
        found = re.findall(r"""^\s*["']?([A-Za-z0-9][\w.-]*)["']?\s*=""", text, re.MULTILINE)
        found += re.findall(r"^\s*\[[\w.-]*dependencies\.([\w-]+)\]", text, re.MULTILINE)
        found += re.findall(r"""["']([A-Za-z0-9][\w.-]*)\s*(?:\[[^\]]*\])?\s*(?:[<>=!~;@][^"']*)?["']""", text)
        found += re.findall(r"^\s+([A-Za-z0-9][\w.-]*)\s*(?:[<>=!~].*)?$", text, re.MULTILINE) if name == "setup.cfg" else []
    return {item.lower() for item in found}


def find_manifests(project):
    def fail(error):
        raise error
    for folder, directories, files in os.walk(project, onerror=fail):
        depth = len(Path(folder).relative_to(project).parts)
        directories[:] = sorted(name for name in directories if name not in SKIP and not name.startswith(".")) if depth < MAX_DEPTH else []
        for name in sorted(files):
            language = manifest_language(name)
            if language:
                yield Path(folder) / name, language


def detect(project, root=SKILL_ROOT):
    project = Path(project).resolve()
    if not project.is_dir():
        raise ValueError(f"Project directory does not exist: {project}")
    languages, frameworks, unreadable = {}, {}, []
    for path, language in find_manifests(project):
        relative = path.relative_to(project).as_posix()
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("manifest is too large")
            names = declared_dependencies(path.name, path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            unreadable.append({"manifest": relative, "reason": type(error).__name__})
            continue
        languages.setdefault(language, []).append(relative)
        for slug, pattern in RULES[language].items():
            if any(re.fullmatch(pattern, name) for name in names):
                frameworks.setdefault(slug, []).append(relative)
    return {
        "status": "declared" if languages else "none_found",
        "languages": [{"language": name, "manifests": paths, "guide": f"references/languages/{name}/guide.md",
                       "libraries": f"references/languages/{name}/libraries.md"}
                      for name, paths in sorted(languages.items())],
        "frameworks": [{"framework": slug, "declared_in": paths, "read": framework_context(slug, root)["resources"]}
                       for slug, paths in sorted(frameworks.items())],
        "unreadable": unreadable,
        "limits": (f"Declared dependencies only, up to {MAX_DEPTH} folders deep. This does not show the installed version, "
                   "the executing process, or which framework owns the bug. Unlisted frameworks are not reported."),
    }


def render(result):
    lines = ["# Declared stack"]
    for row in result["languages"]:
        lines.append(f"- {row['language']} ({', '.join(row['manifests'])}): {row['guide']} (ORM, queue, HTTP client: {row['libraries']})")
    for row in result["frameworks"]:
        lines.append(f"- {row['framework']} ({', '.join(row['declared_in'])}): {row['read']['playbook']}")
    if not result["frameworks"]:
        lines.append("No framework with a bundled playbook was declared. Use references/14-stack-semantics.md.")
    for row in result["unreadable"]:
        lines.append(f"! Could not read {row['manifest']} ({row['reason']}); its dependencies are unknown.")
    return "\n".join(lines + ["Paths are relative to the skill folder. Read only what the failing path uses.", result["limits"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", default=".", help="Project directory (default: current directory)")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    args = parser.parse_args()
    try:
        result = detect(args.project)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True) if args.json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
