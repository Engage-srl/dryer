"""Find source files and decide which language each one is written in.

The extensions, the skipped directories, and the test directories match
crapper and mutator, with `.cljd` added because dry4clj reads it and `.swift`
added for Swift. A test directory is one of `TEST_DIRS` or a Gradle or Kotlin
Multiplatform test source set such as `commonTest`, `jvmTest`, `testFixtures`,
or `testData`.
"""

import os
import re
from pathlib import Path

EXTENSIONS = {
    ".clj": "clojure",
    ".cljc": "clojure",
    ".cljs": "clojure",
    ".cljd": "clojure",
    ".bb": "clojure",
    ".java": "java",
    ".kt": "kotlin",
    ".go": "go",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".rs": "rust",
    ".py": "python",
    ".swift": "swift",
    ".dart": "dart",
}

SKIP_DIRS = {
    ".git",
    ".claude",
    ".hg",
    ".svn",
    ".idea",
    ".venv",
    "venv",
    "node_modules",
    "vendor",
    "target",
    "dist",
    "build",
    "out",
    "coverage",
    ".metrics",
    "testdata",
    "__pycache__",
    ".clj-kondo",
    ".dart_tool",
}

TEST_DIRS = {"test", "tests", "spec", "specs", "__tests__", "Tests"}
DART_TEST_DIRS = {"integration_test", "test_driver"}

_TEST_SOURCE_SET = re.compile(r"[a-z][A-Za-z0-9]*Tests?|test[A-Z][A-Za-z0-9]*")

# One suffix list. Swift packages name XCTest files *Tests.swift.
_TEST_SUFFIXES = (
    "_test.go",
    "_test.clj",
    "_test.cljc",
    "_test.cljs",
    "_test.cljd",
    "_test.bb",
    ".test.ts",
    ".spec.ts",
    ".test.tsx",
    ".spec.tsx",
    ".test.mts",
    ".spec.mts",
    ".test.cts",
    ".spec.cts",
    "_test.py",
    "Tests.swift",
    "_test.dart",
)

DART_GENERATED_SUFFIXES = (
    ".g.dart",
    ".freezed.dart",
    ".mocks.dart",
    ".gr.dart",
    ".config.dart",
    ".pb.dart",
    ".pbenum.dart",
    ".pbjson.dart",
    ".pbserver.dart",
)


def language_of(path: str | Path) -> str | None:
    file_path = Path(path)
    name = file_path.name
    if name.endswith(".d.ts") or name.endswith(DART_GENERATED_SUFFIXES):
        return None
    return EXTENSIONS.get(file_path.suffix)


def is_test_dir(name: str, dirs: set[str] = TEST_DIRS) -> bool:
    return name in dirs or _TEST_SOURCE_SET.fullmatch(name) is not None


def _test_dirs(file_path: Path) -> set[str]:
    """`integration_test/` and `test_driver/` hold Dart tests only."""

    if file_path.suffix == ".dart":
        return TEST_DIRS | DART_TEST_DIRS
    return TEST_DIRS


def is_test_file(path: str | Path) -> bool:
    file_path = Path(path)
    name = file_path.name
    if name == "conftest.py" or name.endswith(_TEST_SUFFIXES):
        return True
    if name.startswith("test_") and name.endswith(".py"):
        return True
    dirs = _test_dirs(file_path)
    return any(is_test_dir(part, dirs) for part in file_path.parts)


def _skipped_dir(name: str) -> bool:
    return name in SKIP_DIRS or is_test_dir(name)


def _walk(root: Path) -> list[Path]:
    if not root.exists():
        return []
    if root.is_file():
        return [root]
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if not _skipped_dir(name)]
        for name in filenames:
            path = Path(dirpath) / name
            if language_of(path) is None or is_test_file(path):
                continue
            found.append(path)
    return found


def iter_source_files(roots: list[Path]) -> list[Path]:
    files: set[Path] = set()
    for root in roots:
        for path in _walk(root):
            files.add(path.resolve())
    return sorted(files, key=lambda path: path.as_posix())
