"""Download pinned research data and validate file integrity before importing."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import shutil
from urllib.error import HTTPError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class SourceFile:
    name: str
    file_id: int
    doi: str
    md5: str
    size: int
    sha256: str | None = None

    @property
    def url(self) -> str:
        return f"https://ndownloader.figshare.com/files/{self.file_id}"


FILES = (
    SourceFile("events.zip", 14464685, "10.6084/m9.figshare.7770599.v1", "7c20e8647e7eda58d7838a0c7b1ec6ab", 77323413,
               "877e015b716ffdeea18f04418e3f24fed307ed03c37ff305cabe1f47c4822a45"),
    SourceFile("matches.zip", 14464622, "10.6084/m9.figshare.7770422.v1", "51d80beb17480919f69a53a0152c2d71", 645097,
               "c8f92bb7533e5c127e043cee764c991b5c25b4f5e70a65be931baae0b1765ce9"),
    SourceFile("players.json", 15073721, "10.6084/m9.figshare.7765196.v3", "f28ddf6326281efeda6488b2169f5609", 1737347,
               "877a111cb1005b73df5645e9338bd74fb4b496bace2fbc545a72abb3b73efa2e"),
    SourceFile("teams.json", 15073697, "10.6084/m9.figshare.7765310.v3", "1381ff9449f21105090729cf0e086b5b", 27404,
               "9f7a4a3b3d92c0be33f40613ad6e6eb4316c3b9771ec74c61a22c9b8ece23a4d"),
)


def digest(path: Path, algorithm: str) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def valid_file(path: Path, source: SourceFile) -> bool:
    return (path.is_file() and path.stat().st_size == source.size
            and digest(path, "md5") == source.md5
            and (source.sha256 is None or digest(path, "sha256") == source.sha256))


def acquire(source: SourceFile, raw_dir: Path, offline: bool = False) -> dict:
    """Use a verified cache or atomically replace it after a successful download."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / source.name
    cached = valid_file(path, source)
    retrieved_at = None
    if not cached:
        if offline:
            raise ValueError(f"Missing or corrupt cached file: {path}")
        temporary = path.with_suffix(path.suffix + ".part")
        print(f"Downloading {source.name} ({source.size:,} bytes)", flush=True)
        try:
            request = Request(source.url, headers={"User-Agent": "Football-Recruitment-Intelligence/1.0"})
            with urlopen(request, timeout=120) as response, temporary.open("wb") as stream:
                shutil.copyfileobj(response, stream, length=1024 * 1024)
            if not valid_file(temporary, source):
                raise ValueError(f"Checksum or size mismatch for {source.name}")
            temporary.replace(path)
            retrieved_at = datetime.now(timezone.utc).isoformat()
        except HTTPError as error:
            raise RuntimeError(f"Source download failed (HTTP {error.code}): {source.name}. "
                               f"Obtain the pinned file from https://doi.org/{source.doi}, "
                               f"save it as {source.name} in the configured raw folder, and rerun offline.") from error
        finally:
            temporary.unlink(missing_ok=True)
    return {
        "name": source.name, "url": source.url, "doi": source.doi,
        "license": "CC BY 4.0", "size": source.size, "md5": source.md5,
        "sha256": digest(path, "sha256"), "cached": cached,
        "retrieved_at_utc": retrieved_at,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
    }
