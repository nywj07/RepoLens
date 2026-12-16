"""Whole-revision candidate indices. Paths are not part of the parse cache."""
from collections import defaultdict
from dataclasses import dataclass

from repolens.contracts import FunctionDef, FunctionRef


@dataclass(frozen=True)
class Entry:
    ref: FunctionRef
    fn: FunctionDef
    role: str
    previous: tuple[str, int] | None
    gap: bool


class Side:
    def __init__(self):
        self.entries = {}
        self.names = defaultdict(list)
        self.content = defaultdict(list)
        self.structure = defaultdict(list)

    def add(self, path, role, parsed, gap, previous=None):
        if parsed is None or parsed.status != "ok":
            return
        for fn in parsed.definitions:
            ref = FunctionRef(path, parsed.blob_oid, parsed.parser_key, fn.local_key)
            if ref in self.entries:
                raise ValueError("duplicate revision reference")
            prior = previous.functions[ref] if previous is not None else None
            entry = Entry(ref, fn, role, prior, gap)
            self.entries[ref] = entry
            if not gap:
                self.names[path, fn.qualified_name].append(entry)
                self.content[fn.content_hash].append(entry)
                self.structure[fn.struct_hash].append(entry)


class RevisionIndex:
    def __init__(self):
        self.old = Side()
        self.new = Side()
        self.paths = {}
        self.rename_scores = {}

    def collect(self, file, before, after, previous):
        if before and after:
            if before.parser_key != after.parser_key:
                raise ValueError("parser versions differ")
            self.paths[file.old_path] = file.new_path
            if file.kind == "R":
                self.rename_scores[file.old_path, file.new_path] = file.rename_score
        gap = any(blob is not None and blob.status != "ok" for blob in (before, after))
        self.old.add(file.old_path, file.old_role, before, gap, previous)
        self.new.add(file.new_path, file.new_role, after, gap)
