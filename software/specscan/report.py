"""JSON and self-contained HTML report helpers."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any


def _jsonable(value: Any) -> Any:
    try:
        import numpy as np

        if isinstance(value, np.ndarray):
            return value.tolist()
        if isinstance(value, (np.floating, np.integer)):
            return value.item()
        if isinstance(value, np.bool_):
            return bool(value)
    except Exception:
        pass
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


def write_json(path: str | Path, data: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(_jsonable(data), indent=2, ensure_ascii=False), encoding="utf-8")


def _image_src(src: str | Path, embed: bool) -> str:
    path = Path(src)
    if embed and path.exists():
        suffix = path.suffix.lower().lstrip(".")
        mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "svg": "svg+xml"}.get(suffix, "png")
        payload = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/{mime};base64,{payload}"
    return str(path)


def write_html_report(
    path: str | Path,
    title: str,
    intro: str,
    tables: list[dict],
    images: list[dict] | None = None,
    notes: list[str] | None = None,
    *,
    embed_images: bool = True,
) -> None:
    images = images or []
    notes = notes or []
    parts = [
        "<!doctype html>",
        "<html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>{title}</title>",
        "<style>",
        "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin:0;background:#f5f6f8;color:#20242a;line-height:1.5}",
        ".page{max-width:1100px;margin:0 auto;padding:28px 22px 48px;background:white}",
        "h1{font-size:26px;border-bottom:3px solid #1f5f8b;padding-bottom:10px}",
        "h2{font-size:19px;margin-top:28px;color:#1f5f8b}",
        "p{margin:8px 0}",
        "table{border-collapse:collapse;width:100%;margin:10px 0 18px;font-size:14px}",
        "th,td{border:1px solid #cfd6dd;padding:7px 9px;text-align:left;vertical-align:top}",
        "th{background:#e8f0f6}",
        "figure{margin:18px 0;break-inside:avoid}",
        "figure img{max-width:100%;height:auto;border:1px solid #d4d9df}",
        "figcaption{color:#4b5563;font-size:13px;margin-top:5px}",
        ".note{background:#fff8e6;border-left:4px solid #e0a800;padding:10px 14px;margin:16px 0}",
        "code{background:#eef2f5;padding:1px 4px;border-radius:3px}",
        "</style></head><body><div class='page'>",
        f"<h1>{title}</h1>",
        f"<p>{intro}</p>",
    ]
    for table in tables:
        parts.append(f"<h2>{table.get('heading', '')}</h2>")
        headers = table.get("headers", [])
        rows = table.get("rows", [])
        parts.append("<table>")
        if headers:
            parts.append("<tr>" + "".join(f"<th>{cell}</th>" for cell in headers) + "</tr>")
        for row in rows:
            parts.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>")
        parts.append("</table>")
    for image in images:
        src = _image_src(image["src"], embed_images)
        parts.append(
            f"<figure><img src='{src}' alt='{image.get('caption', '')}'>"
            f"<figcaption>{image.get('caption', '')}</figcaption></figure>"
        )
    for note in notes:
        parts.append(f"<div class='note'>{note}</div>")
    parts.append("</div></body></html>")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(parts), encoding="utf-8")


def write_markdown_summary(path: str | Path, lines: list[str]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")

