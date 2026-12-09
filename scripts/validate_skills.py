from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml


SKILL_NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def validate_skills(skills_dir: Path) -> list[str]:
    errors: list[str] = []
    skill_files = sorted(skills_dir.rglob("SKILL.md")) if skills_dir.exists() else []

    for skill_file in skill_files:
        if skill_file.parent.parent != skills_dir:
            errors.append(
                f"{skill_file}: skills must be stored directly under "
                f"{skills_dir}/<name>/SKILL.md"
            )
            continue

        try:
            lines = skill_file.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            errors.append(f"{skill_file}: cannot read file: {exc}")
            continue

        if not lines or lines[0].strip() != "---":
            errors.append(f"{skill_file}: YAML frontmatter must start with ---")
            continue

        try:
            frontmatter_end = lines.index("---", 1)
        except ValueError:
            errors.append(f"{skill_file}: YAML frontmatter must end with ---")
            continue

        try:
            metadata = yaml.safe_load("\n".join(lines[1:frontmatter_end]))
        except yaml.YAMLError as exc:
            errors.append(f"{skill_file}: invalid YAML frontmatter: {exc}")
            continue

        if not isinstance(metadata, dict):
            errors.append(f"{skill_file}: frontmatter must be a YAML mapping")
            continue

        name = metadata.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{skill_file}: 'name' must be a non-empty string")
        else:
            if len(name) > 64 or not SKILL_NAME_PATTERN.fullmatch(name):
                errors.append(
                    f"{skill_file}: 'name' must be 1-64 lowercase letters, "
                    "digits, or single hyphens"
                )
            if name != skill_file.parent.name:
                errors.append(
                    f"{skill_file}: 'name' must match directory "
                    f"'{skill_file.parent.name}'"
                )

        description = metadata.get("description")
        if not isinstance(description, str) or not description.strip():
            errors.append(
                f"{skill_file}: 'description' must be a non-empty string"
            )
        elif len(description) > 1024:
            errors.append(
                f"{skill_file}: 'description' must be at most 1024 characters"
            )

        body = "\n".join(lines[frontmatter_end + 1 :]).strip()
        if not body:
            errors.append(f"{skill_file}: skill instructions must not be empty")

    return errors


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Validate Agent Skills under the APM package source directory."
    )
    parser.add_argument(
        "--skills-dir",
        type=Path,
        default=repository_root / ".apm" / "skills",
        help="directory containing skill folders (default: .apm/skills)",
    )
    args = parser.parse_args()

    errors = validate_skills(args.skills_dir)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1

    count = len(list(args.skills_dir.rglob("SKILL.md"))) if args.skills_dir.exists() else 0
    print(f"Validated {count} skill(s) in {args.skills_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
