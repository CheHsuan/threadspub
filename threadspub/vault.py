import os
from pathlib import Path

import frontmatter


VAULT_PATH = Path(os.getenv("VAULT_PATH", "/vault"))


def get_all_notes() -> list[dict]:
    """Scan vault and return list of {file_path, title} for all .md files."""
    notes = []
    for md_file in VAULT_PATH.rglob("*.md"):
        relative_path = str(md_file.relative_to(VAULT_PATH))
        try:
            post = frontmatter.load(md_file)
            title = post.get("title") or md_file.stem
        except Exception:
            title = md_file.stem
        notes.append({"file_path": relative_path, "title": title})
    return notes


def read_note_content(file_path: str) -> str:
    """Read raw markdown content (without frontmatter) for a given relative path."""
    full_path = VAULT_PATH / file_path
    post = frontmatter.load(full_path)
    return post.content
