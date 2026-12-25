from __future__ import annotations

import re
from collections.abc import Iterable

from packaging.requirements import InvalidRequirement, Requirement

from app.parsers.base import DependencyParser, ParsedDependency

OPERATOR_PATTERN = re.compile(r"(==|~=|!=|<=|>=|<|>|===)")


class RequirementsTxtParser(DependencyParser):
    def parse(self, content: bytes) -> list[ParsedDependency]:
        text = content.decode("utf-8")
        dependencies: dict[str, str] = {}

        for raw_line in text.splitlines():
            normalized = self._normalize_line(raw_line)
            if not normalized:
                continue

            name, version = self._extract(normalized)
            dependencies[name.lower()] = version

        return [
            ParsedDependency(package_name=package_name, installed_version=installed_version)
            for package_name, installed_version in sorted(dependencies.items())
        ]

    @staticmethod
    def _normalize_line(raw_line: str) -> str:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            return ""

        hash_index = line.find(" #")
        if hash_index != -1:
            line = line[:hash_index].strip()

        if line.startswith(("-r", "--requirement", "-c", "--constraint", "-e", "--editable")):
            return ""

        return line

    def _extract(self, candidate: str) -> tuple[str, str]:
        try:
            req = Requirement(candidate)
            version = self._pick_version(req.specifier)
            # Extras (requests[socks]) are dropped: OSV and PyPI identify the package by its base name.
            return req.name.lower(), version or "unspecified"
        except InvalidRequirement:
            return self._fallback_extract(candidate)

    @staticmethod
    def _pick_version(specifier: Iterable[object]) -> str:
        for item in specifier:
            operator = getattr(item, "operator", "")
            version = getattr(item, "version", "")
            if operator and version:
                return version
        return ""

    @staticmethod
    def _fallback_extract(candidate: str) -> tuple[str, str]:
        parts = OPERATOR_PATTERN.split(candidate, maxsplit=1)
        if len(parts) >= 3:
            name = parts[0].strip().lower()
            return name, parts[2].strip() or "unspecified"

        return candidate.strip().lower(), "unspecified"
