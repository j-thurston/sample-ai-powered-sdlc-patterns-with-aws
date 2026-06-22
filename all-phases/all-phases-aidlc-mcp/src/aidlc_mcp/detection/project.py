"""Project type, language, and framework detection."""

import os
from pathlib import Path

CODE_EXTENSIONS = {'.js', '.ts', '.py', '.java', '.go', '.rs', '.cpp', '.c', '.cs', '.php', '.rb', '.swift', '.kt'}
SKIP_DIRS = {'node_modules', '__pycache__', 'target', '.git', '.aidlc', 'dist', 'build', '.venv', 'venv'}

CONFIG_MAP = {
    'package.json': (['typescript', 'javascript'], []),
    'tsconfig.json': (['typescript'], []),
    'pyproject.toml': (['python'], []),
    'requirements.txt': (['python'], []),
    'setup.py': (['python'], []),
    'Cargo.toml': (['rust'], []),
    'go.mod': (['go'], []),
    'pom.xml': (['java'], ['maven']),
    'build.gradle': (['java'], ['gradle']),
    'Gemfile': (['ruby'], []),
    'composer.json': (['php'], []),
}

FRAMEWORK_INDICATORS = {
    'next.config.js': 'nextjs', 'next.config.ts': 'nextjs', 'next.config.mjs': 'nextjs',
    'nuxt.config.ts': 'nuxt', 'astro.config.mjs': 'astro',
    'vite.config.ts': 'vite', 'vite.config.js': 'vite',
    'angular.json': 'angular',
}


def has_existing_code(project_path: str) -> bool:
    scanned = 0
    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.')]
        for f in files:
            scanned += 1
            if scanned > 10000:
                return False
            if os.path.splitext(f)[1] in CODE_EXTENSIONS:
                return True
    return False


def detect_languages(project_path: str) -> list[str]:
    langs = set()
    p = Path(project_path)
    for config, (lang_list, _) in CONFIG_MAP.items():
        if (p / config).exists():
            langs.update(lang_list)
    return sorted(langs) or ["unknown"]


def detect_frameworks(project_path: str) -> list[str]:
    frameworks = set()
    p = Path(project_path)
    for config, (_, fw_list) in CONFIG_MAP.items():
        if (p / config).exists():
            frameworks.update(fw_list)
    for indicator, fw in FRAMEWORK_INDICATORS.items():
        if (p / indicator).exists():
            frameworks.add(fw)
    # Check package.json dependencies for common frameworks
    pkg = p / "package.json"
    if pkg.exists():
        try:
            import json
            data = json.loads(pkg.read_text())
            all_deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            if "express" in all_deps: frameworks.add("express")
            if "fastify" in all_deps: frameworks.add("fastify")
            if "react" in all_deps: frameworks.add("react")
            if "vue" in all_deps: frameworks.add("vue")
            if "@aws-blocks/core" in all_deps: frameworks.add("aws-blocks")
        except Exception:
            pass
    # Python frameworks
    for req_file in ["requirements.txt", "pyproject.toml"]:
        rf = p / req_file
        if rf.exists():
            try:
                content = rf.read_text().lower()
                if "fastapi" in content: frameworks.add("fastapi")
                if "flask" in content: frameworks.add("flask")
                if "django" in content: frameworks.add("django")
            except Exception:
                pass
    return sorted(frameworks)


def detect_project_type(project_path: str) -> str:
    """Returns 'greenfield' or 'brownfield'."""
    return "brownfield" if has_existing_code(project_path) else "greenfield"
