from __future__ import annotations
import argparse
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Tuple

# macOS Dia bookmark store (Chrome-based layout).
DIA_SUPPORT_DIR = Path.home() / "Library" / "Application Support" / "Dia" / "User Data"
DEFAULT_OUTPUT_DIR = Path("output")


@dataclass
class Bookmark:
    profile: str
    folder: str
    name: str
    url: str


def find_bookmark_files(base: Path = DIA_SUPPORT_DIR) -> List[Tuple[str, Path]]:
    """Locate Dia bookmark files by profile directory."""
    if not base.exists():
        raise FileNotFoundError(
            f"Dia profile directory not found: {base}. Is Dia installed for this user?"
        )

    bookmark_files: List[Tuple[str, Path]] = []
    for profile_dir in sorted(base.iterdir()):
        if not profile_dir.is_dir():
            continue
        candidate = profile_dir / "Bookmarks"
        if candidate.is_file():
            bookmark_files.append((profile_dir.name, candidate))

    if not bookmark_files:
        raise FileNotFoundError(
            f"No bookmark files found under {base}. Tried each profile directory."
        )

    return bookmark_files


def _iter_bookmarks(node: Dict, folder: str) -> Iterator[Bookmark]:
    """Depth-first traversal of a Chrome-style bookmark subtree."""
    node_type = node.get("type")
    if node_type == "url":
        yield Bookmark(profile="", folder=folder, name=node.get("name", ""), url=node.get("url", ""))
    elif node_type == "folder":
        folder_name = node.get("name", "")
        folder_path = f"{folder}/{folder_name}" if folder else folder_name
        for child in node.get("children", []):
            yield from _iter_bookmarks(child, folder_path)


def load_bookmarks(path: Path, profile: str) -> List[Bookmark]:
    """Load and flatten all bookmarks for a single profile."""
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    roots: Dict = data.get("roots", {})
    bookmarks: List[Bookmark] = []
    for root_key in (
        "bookmark_bar",
        "other",
        "synced",
        "mobile",
        "managed",
    ):
        root = roots.get(root_key)
        if not isinstance(root, dict):
            continue
        for bm in _iter_bookmarks(root, folder=root.get("name", root_key)):
            bm.profile = profile  # type: ignore[attr-defined]
            bookmarks.append(bm)
    return bookmarks


def collect_all_bookmarks() -> List[Bookmark]:
    bookmarks: List[Bookmark] = []
    for profile, bookmark_path in find_bookmark_files():
        bookmarks.extend(load_bookmarks(bookmark_path, profile))
    return bookmarks


def export_html(bookmarks: List[Bookmark], output: Path | None) -> None:
    # Netscape Bookmark File format with folder nesting preserved
    from html import escape

    @dataclass
    class FolderNode:
        name: str
        children: Dict[str, "FolderNode"]
        links: List[Bookmark]

    root = FolderNode(name="root", children={}, links=[])

    def add_bookmark(node: FolderNode, path_parts: List[str], bm: Bookmark) -> None:
        if not path_parts:
            node.links.append(bm)
            return
        head, *tail = path_parts
        if head not in node.children:
            node.children[head] = FolderNode(name=head, children={}, links=[])
        add_bookmark(node.children[head], tail, bm)

    for bm in bookmarks:
        parts = [p for p in bm.folder.split("/") if p]
        # Deduplicate consecutive identical parts (e.g., "Bookmarks Bar/Bookmarks Bar")
        deduped: List[str] = []
        for part in parts:
            if deduped and deduped[-1] == part:
                continue
            deduped.append(part)
        add_bookmark(root, deduped, bm)

    lines = [
        "<!DOCTYPE NETSCAPE-Bookmark-file-1>",
        "<!-- This file was generated from Dia bookmarks. -->",
        "<META HTTP-EQUIV=\"Content-Type\" CONTENT=\"text/html; charset=UTF-8\">",
        "<TITLE>Bookmarks</TITLE>",
        "<H1>Bookmarks</H1>",
        "<DL><p>",
    ]

    def emit_folder(node: FolderNode, indent: int = 1) -> None:
        indent_str = "    " * indent
        for child in node.children.values():
            lines.append(f"{indent_str}<DT><H3>{escape(child.name)}</H3>")
            lines.append(f"{indent_str}<DL><p>")
            # links directly under this folder
            for bm in child.links:
                title = escape(bm.name or bm.url)
                href = escape(bm.url)
                lines.append(f"{indent_str}    <DT><A HREF=\"{href}\">{title}</A>")
            # nested folders
            emit_folder(child, indent + 1)
            lines.append(f"{indent_str}</DL><p>")

    # emit links at root (no folder). Keep grouped at top.
    for bm in root.links:
        title = escape(bm.name or bm.url)
        href = escape(bm.url)
        lines.append(f"    <DT><A HREF=\"{href}\">{title}</A>")

    emit_folder(root, indent=1)
    lines.append("</DL><p>")

    data = "\n".join(lines)
    if output:
        output.write_text(data, encoding="utf-8")
    else:
        print(data)


def export_text(bookmarks: List[Bookmark], output: Path | None) -> None:
    # Pretty-print grouped by profile
    lines: List[str] = []
    current_profile = None
    for bm in bookmarks:
        if bm.profile != current_profile:
            current_profile = bm.profile
            lines.append(
                f"=== Profile: {current_profile} ({DIA_SUPPORT_DIR / current_profile / 'Bookmarks'}) ==="
            )
        lines.append(f"[{bm.profile}] {bm.folder} :: {bm.name} -> {bm.url}")

    text = "\n".join(lines)
    if output:
        output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Inspect Dia browser bookmarks on macOS (Chrome-style store).",
    )
    parser.add_argument(
        "--profile",
        help="Restrict to a single profile directory name (e.g. 'Default').",
    )
    parser.add_argument(
        "--format",
        choices=["html", "text"],
        default="html",
        help="Output format (html|text). Default: html",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write output to file. If omitted, html goes to output/bookmarks.html, text to stdout.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Base directory for html output when -o is not provided (default: output).",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        files = find_bookmark_files()
    except FileNotFoundError as exc:
        parser.error(str(exc))

    selected = [item for item in files if not args.profile or item[0] == args.profile]
    if not selected:
        parser.error(
            f"Profile '{args.profile}' not found. Available profiles: {[p for p, _ in files]}"
        )

    collected: List[Bookmark] = []
    for profile, bookmark_path in selected:
        collected.extend(load_bookmarks(bookmark_path, profile))

    if args.format == "html":
        out_path = args.output
        if out_path is None:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            out_path = args.output_dir / "bookmarks.html"
        else:
            out_path.parent.mkdir(parents=True, exist_ok=True)
        export_html(collected, out_path)
        print(f"Wrote html to {out_path}")
    elif args.format == "text":
        export_text(collected, args.output)
        if args.output:
            print(f"Wrote text to {args.output}")


if __name__ == "__main__":
    main()
