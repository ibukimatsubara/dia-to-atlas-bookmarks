from __future__ import annotations
import argparse
import json
from dataclasses import dataclass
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


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Inspect Dia browser bookmarks on macOS (Chrome-style store).",
    )
    parser.add_argument(
        "--profile",
        help="Restrict to a single profile directory name (e.g. 'Default').",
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

    for profile, bookmark_path in selected:
        bookmarks = load_bookmarks(bookmark_path, profile)
        print(f"=== Profile: {profile} ({bookmark_path}) ===")
        if not bookmarks:
            print("(no bookmarks found)\n")
            continue
        for bm in bookmarks:
            print(f"[{bm.profile}] {bm.folder} :: {bm.name} -> {bm.url}")
        print()


if __name__ == "__main__":
    main()
