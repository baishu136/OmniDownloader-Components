#!/usr/bin/env python3
"""OmniDownloader 组件仓库清单校验（registry.json v1）。

用法：python scripts/validate_registry.py [registry.json 路径]

校验内容：
1. 顶层必填字段与 schemaVersion == 1
2. 组件必填字段类型与取值范围
3. 可下载项（status == available）必须具备 https:// 地址与 64 位十六进制 SHA-256
4. 占位项（status == unpublished）必须为空 urls / 空 sha256，避免产生虚假下载失败
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HEX64 = re.compile(r"^[0-9a-f]{64}$")
KINDS = {"binary", "python", "extension", "asset"}
STATUSES = {"available", "unpublished"}

REQUIRED_TOP = ("schemaVersion", "repoId", "repoName", "description", "updatedAt", "components")
REQUIRED_COMPONENT = (
    "id",
    "name",
    "description",
    "kind",
    "version",
    "minAppVersion",
    "arch",
    "glyph",
    "entryPoint",
    "sizeBytes",
    "sha256",
    "urls",
)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def is_https(url: str) -> bool:
    return isinstance(url, str) and url.startswith("https://") and len(url) > len("https://")


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"无法解析 JSON: {exc}"]

    if not isinstance(data, dict):
        return ["registry.json 顶层必须是对象"]

    for key in REQUIRED_TOP:
        if key not in data:
            fail(errors, f"缺少顶层字段 {key}")

    if data.get("schemaVersion") != 1:
        fail(errors, "schemaVersion 必须为 1")
    for key in ("repoId", "repoName", "description", "updatedAt"):
        if key in data and not str(data.get(key) or "").strip():
            fail(errors, f"{key} 不能为空")

    components = data.get("components")
    if not isinstance(components, list) or not components:
        return errors + ["components 必须是非空数组"]

    seen: set[str] = set()
    for index, item in enumerate(components):
        where = f"components[{index}]"
        if not isinstance(item, dict):
            fail(errors, f"{where} 必须是对象")
            continue
        for key in REQUIRED_COMPONENT:
            if key not in item:
                fail(errors, f"{where} 缺少字段 {key}")

        comp_id = str(item.get("id") or "").strip()
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,63}", comp_id):
            fail(errors, f"{where}.id 非法（小写字母/数字/._-，2-64 位）")
        elif comp_id in seen:
            fail(errors, f"{where}.id 重复: {comp_id}")
        else:
            seen.add(comp_id)

        kind = item.get("kind")
        if kind not in KINDS:
            fail(errors, f"{where}.kind 非法: {kind}")

        status = item.get("status", "available")
        if status not in STATUSES:
            fail(errors, f"{where}.status 非法: {status}")

        urls = item.get("urls", [])
        if not isinstance(urls, list):
            fail(errors, f"{where}.urls 必须是数组")
            urls = []
        sha = str(item.get("sha256") or "").strip().lower()

        if status == "available":
            if not urls:
                fail(errors, f"{where} 已标记 available，但 urls 为空")
            for url in urls:
                if not is_https(url):
                    fail(errors, f"{where}.urls 仅允许 https:// 地址: {url}")
            if not HEX64.fullmatch(sha):
                fail(errors, f"{where}.sha256 必须是 64 位十六进制")
            if not isinstance(item.get("sizeBytes"), int) or item.get("sizeBytes") <= 0:
                fail(errors, f"{where}.sizeBytes 必须为正整数")
        else:
            if urls:
                fail(errors, f"{where} 为 unpublished，urls 必须为空")
            if sha:
                fail(errors, f"{where} 为 unpublished，sha256 必须为空")
            if item.get("sizeBytes") not in (0, None):
                fail(errors, f"{where} 为 unpublished，sizeBytes 必须为 0")

        if item.get("minAppVersion") and not re.fullmatch(r"\d+\.\d+\.\d+", str(item.get("minAppVersion"))):
            fail(errors, f"{where}.minAppVersion 必须形如 1.7.65")

    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "registry.json"
    if not path.is_file():
        print(f"[validate] 找不到文件: {path}")
        return 2
    errors = validate(path)
    if errors:
        print(f"[validate] {path.name} 校验失败，共 {len(errors)} 项：")
        for err in errors:
            print("  - " + err)
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))
    print(f"[validate] OK · repoId={data['repoId']} · components={len(data['components'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
