"""A local append-only JSONL trial ledger with content-addressed float64 arrays."""

import hashlib
import json
import os
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from numpy.typing import ArrayLike

from .stats import Array, moments, sr_pp, validated


@dataclass(frozen=True)
class LedgerEntry:
    ts: str
    name: str
    sha256: str
    T: int
    sr_pp: float
    skew: float
    kurt: float
    source: str | None
    tag: str | None


class Ledger:
    def __init__(self, path: str | Path = ".hurdle") -> None:
        self.path = Path(path)
        self.file = self.path / "ledger.jsonl"

    @contextmanager
    def _lock(self) -> Iterator[None]:
        self.path.mkdir(parents=True, exist_ok=True)
        with (self.path / ".lock").open("a+b") as lock:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _entries(self) -> list[LedgerEntry]:
        if not self.file.exists():
            return []
        with self.file.open(encoding="utf-8") as file:
            return [LedgerEntry(**json.loads(line)) for line in file]

    def entries(self) -> list[LedgerEntry]:
        with self._lock():
            return self._entries()

    def log(
        self, returns: ArrayLike, name: str | None = None, tag: str | None = None
    ) -> LedgerEntry:
        x = validated(returns)
        if x.shape[1] != 1:
            raise ValueError("log expects one series")
        entries, _ = self.log_matrix(x, [name or "trial"], tag)
        return entries[0]

    def log_matrix(
        self,
        x: ArrayLike,
        names: Sequence[str],
        tag: str | None = None,
        source: str | None = None,
    ) -> tuple[list[LedgerEntry], int]:
        matrix = validated(x)
        if len(names) != matrix.shape[1]:
            raise ValueError("one name required per trial")
        with self._lock():
            known = {e.sha256: e for e in self._entries()}
            directory = self.path / "series"
            directory.mkdir(exist_ok=True)
            result = []
            added = 0
            with self.file.open("a", encoding="utf-8") as file:
                for name, r in zip(names, matrix.T):
                    digest = hashlib.sha256(r.tobytes()).hexdigest()
                    if digest not in known:
                        dest = directory / (digest[:16] + ".npy")
                        if dest.exists():
                            self._load(digest)
                        else:
                            with NamedTemporaryFile(dir=directory, delete=False) as tmp:
                                np.save(tmp, r, allow_pickle=False)
                                tmp.flush()
                                os.fsync(tmp.fileno())
                            os.replace(tmp.name, dest)
                        entry = LedgerEntry(
                            datetime.now(timezone.utc).isoformat(),
                            name,
                            digest,
                            len(r),
                            sr_pp(r),
                            *moments(r),
                            source,
                            tag,
                        )
                        file.write(json.dumps(asdict(entry), allow_nan=False) + "\n")
                        file.flush()
                        os.fsync(file.fileno())
                        known[digest] = entry
                        added += 1
                    result.append(known[digest])
            return result, added

    def _load(self, digest: str) -> Array:
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("invalid ledger digest")
        r = np.load(self.path / "series" / (digest[:16] + ".npy"), allow_pickle=False)
        if hashlib.sha256(r.tobytes()).hexdigest() != digest:
            raise ValueError("stored series checksum mismatch")
        return r

    def matrix(self, T: int, entries: Sequence[LedgerEntry] | None = None) -> Array:
        matched = [
            self._load(e.sha256)
            for e in (self.entries() if entries is None else entries)
            if e.T == T
        ]
        return np.column_stack(matched) if matched else np.empty((T, 0))

    def n_trials(self) -> int:
        return len(self.entries())

    def variance(self) -> float:
        entries = self.entries()
        return (
            float(np.var([e.sr_pp for e in entries], ddof=1))
            if len(entries) > 1
            else 0.0
        )
