import glob
import os
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from urllib.parse import quote

VAULT_DIR = os.environ.get("VAULT_DIR") or os.path.expanduser(
    "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/Vault"
)
VAULT_NAME = "Vault"

DATE_RE = re.compile(r"(\d+)年(\d+)月(\d+)日(?:[ \t]+(\d+):(\d+))?")


@dataclass
class NoteRecord:
    stem: str
    path: str
    meta: dict
    obsidian_url: str


def _normalize(value):
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, list):
        return [_normalize(v) for v in value]
    if isinstance(value, dict):
        return {k: _normalize(v) for k, v in value.items()}
    return value


def build_obsidian_url(folder_relpath: str, stem: str) -> str:
    segments = [quote(part) for part in folder_relpath.split("/")] + [quote(stem)]
    return f"obsidian://open?vault={quote(VAULT_NAME)}&file=" + "%2F".join(segments)


def parse_flexible_date(value) -> datetime:
    if value is None:
        return datetime.min
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    m = DATE_RE.search(str(value))
    if not m:
        return datetime.min
    y, mo, d, h, mi = m.groups()
    return datetime(int(y), int(mo), int(d), int(h or 0), int(mi or 0))


def load_folder(folder_relpath: str, *, exclude_names: frozenset[str] = frozenset()) -> list[NoteRecord]:
    import frontmatter

    records = []
    folder_path = os.path.join(VAULT_DIR, *folder_relpath.split("/"))
    for path in sorted(glob.glob(os.path.join(folder_path, "*.md"))):
        if os.path.basename(path) in exclude_names:
            continue
        post = frontmatter.load(path)
        meta = _normalize(post.metadata)
        stem = unicodedata.normalize("NFC", os.path.splitext(os.path.basename(path))[0])
        records.append(
            NoteRecord(
                stem=stem,
                path=path,
                meta=meta,
                obsidian_url=build_obsidian_url(folder_relpath, stem),
            )
        )
    return records
