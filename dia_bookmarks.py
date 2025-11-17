from __future__ import annotations
import argparse
import csv
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Tuple

# macOS Dia bookmark store (Chrome-based layout).
DIA_SUPPORT_DIR = Path.home() / "Library" / "Application Support" / "Dia" / "User Data"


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


def export_json(bookmarks: List[Bookmark], output: Path | None) -> None:
    payload = [asdict(bm) for bm in bookmarks]
    data = json.dumps(payload, ensure_ascii=False, indent=2)
    if output:
        output.write_text(data, encoding="utf-8")
    else:
        print(data)


def export_csv(bookmarks: List[Bookmark], output: Path | None) -> None:
    fieldnames = ["profile", "folder", "name", "url"]
    if output:
        fout = output.open("w", encoding="utf-8", newline="")
        close = True
    else:
        import sys
        fout = sys.stdout
        close = False
    writer = csv.DictWriter(fout, fieldnames=fieldnames)
    writer.writeheader()
    for bm in bookmarks:
        writer.writerow(asdict(bm))
    if close:
        fout.close()


def export_html(bookmarks: List[Bookmark], output: Path | None) -> None:
    # Netscape Bookmark File format (widely accepted by browsers)
    from html import escape

    lines = [
        "<!DOCTYPE NETSCAPE-Bookmark-file-1>",
        "<!-- This file was generated from Dia bookmarks. -->",
        "<META HTTP-EQUIV=\"Content-Type\" CONTENT=\"text/html; charset=UTF-8\">",
        "<TITLE>Bookmarks</TITLE>",
        "<H1>Bookmarks</H1>",
        "<DL><p>",
    ]
    for bm in bookmarks:
        title = escape(f"{bm.name} ({bm.profile})") if bm.profile else escape(bm.name)
        href = escape(bm.url)
        lines.append(f"  <DT><A HREF=\"{href}\">{title}</A>")
    lines.append("</DL><p>")

    data = "\n".join(lines)
    if output:
        output.write_text(data, encoding="utf-8")
    else:
        print(data)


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
        choices=["text", "json", "csv", "html"],
        default="text",
        help="Output format (text|json|csv|html). Default: text",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write output to file. If omitted, prints to stdout.",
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

    if args.format == "text":
        # Pretty-print grouped by profile to stdout only.
        current_profile = None
        for bm in collected:
            if bm.profile != current_profile:
                current_profile = bm.profile
                print(
                    f"=== Profile: {current_profile} ({DIA_SUPPORT_DIR / current_profile / 'Bookmarks'}) ==="
                )
            print(f"[{bm.profile}] {bm.folder} :: {bm.name} -> {bm.url}")
    elif args.format == "json":
        export_json(collected, args.output)
    elif args.format == "csv":
        export_csv(collected, args.output)
    elif args.format == "html":
        export_html(collected, args.output)

    if args.output and args.format != "text":
        print(f"Wrote {args.format} to {args.output}")


if __name__ == "__main__":
    main()
