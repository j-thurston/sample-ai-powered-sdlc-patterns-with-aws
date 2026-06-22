"""AWS Blocks tools: discover, recommend, scaffold, spec, dev_status."""

import json
from pathlib import Path
from mcp.types import TextContent

from ..security import validate_project_path
from .catalog import get_all_blocks, get_block, search_blocks, filter_by_category


async def blocks_discover(args: dict) -> list[TextContent]:
    category = args.get("category")
    search = args.get("search")

    if search:
        blocks = search_blocks(search)
    elif category:
        blocks = filter_by_category(category)
    else:
        blocks = get_all_blocks()

    items = [{"name": b["name"], "package": b["package"], "category": b["category"],
              "description": b["description"], "awsService": b.get("awsService", ""),
              "localMock": b.get("localMock", "")} for b in blocks]

    return [TextContent(type="text", text=json.dumps({"blocks": items, "totalCount": len(items)}, indent=2))]


async def blocks_recommend(args: dict) -> list[TextContent]:
    requirements = args.get("requirements", "")
    existing = args.get("existingBlocks", [])
    req_lower = requirements.lower()

    scored = []
    for b in get_all_blocks():
        if b["name"] in existing:
            continue
        score = 0
        for kw in b.get("keywords", []):
            if kw in req_lower:
                score += 2
        for use in b.get("whenToUse", []):
            if any(w in req_lower for w in use.lower().split()):
                score += 1
        if score > 0:
            scored.append((score, b))

    scored.sort(key=lambda x: -x[0])
    recommended = [{"block": b["name"], "priority": "required" if s >= 4 else "recommended",
                    "rationale": b["description"], "composesWell": b.get("composesWell", [])}
                   for s, b in scored[:5]]

    return [TextContent(type="text", text=json.dumps({"recommended": recommended}, indent=2))]


async def blocks_scaffold(args: dict) -> list[TextContent]:
    validate_project_path(args.get("projectPath", "."), must_exist=False)
    blocks = args.get("blocks", [])
    scope_name = args.get("scopeName", "app")

    if not blocks:
        raise ValueError("blocks must be a non-empty list")

    imports = ["import { Scope } from '@aws-blocks/core';"]
    inits = [f"const scope = new Scope('{scope_name}');"]
    deps = {"@aws-blocks/core": "^0.1.0"}

    for name in blocks:
        b = get_block(name)
        if not b:
            raise ValueError(f"Unknown block: {name}")
        pkg = b["package"]
        imports.append(f"import {{ {name} }} from '{pkg}';")
        var = name[0].lower() + name[1:]
        inits.append(f"const {var} = new {name}(scope, '{name.lower()}');")
        deps[pkg] = "^0.1.0"

    content = "\n".join(imports) + "\n\n" + "\n".join(inits) + "\n\nexport { scope };\n"
    files = [{"path": "src/blocks.ts", "content": content, "action": "create"}]

    return [TextContent(type="text", text=json.dumps({"files": files, "dependencies": deps, "devCommand": "npm run dev"}, indent=2))]


async def blocks_spec(args: dict) -> list[TextContent]:
    name = args.get("block", "")
    sections = args.get("sections", ["api", "config", "examples"])

    b = get_block(name)
    if not b:
        raise ValueError(f"Unknown block: {name}")

    result = {"name": b["name"], "package": b["package"]}
    if "api" in sections:
        result["api"] = b.get("api", {})
    if "config" in sections:
        result["config"] = b.get("config", {})
    if "examples" in sections:
        result["examples"] = b.get("examples", [])
    if "types" in sections:
        result["types"] = b.get("types", {})

    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def blocks_dev_status(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    p = Path(project_path)

    installed = []
    pkg_json = p / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text())
            all_deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            for name, version in all_deps.items():
                if name.startswith("@aws-blocks/bb-"):
                    block_name = name.replace("@aws-blocks/bb-", "").replace("-", " ").title().replace(" ", "")
                    installed.append({"name": block_name, "package": name, "version": version})
        except Exception:
            pass

    bb_data = p / ".bb-data"
    stores = []
    if bb_data.exists():
        for item in bb_data.iterdir():
            if item.is_dir():
                stores.append({"scope": item.name, "path": str(item.relative_to(p))})

    return [TextContent(type="text", text=json.dumps({"blocksInstalled": installed, "mockData": {"path": ".bb-data/", "stores": stores}}, indent=2))]
