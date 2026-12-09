import tempfile
import unittest
from pathlib import Path

from scripts.validate_skills import validate_skills


class ValidateSkillsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.skills_dir = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write_skill(self, folder: str, content: str) -> Path:
        skill_file = self.skills_dir / folder / "SKILL.md"
        skill_file.parent.mkdir(parents=True)
        skill_file.write_text(content, encoding="utf-8")
        return skill_file

    def test_accepts_valid_metadata_and_multiline_description(self) -> None:
        self.write_skill(
            "release-notes",
            '---\nname: release-notes\ndescription: >-\n  Draft notes: '
            'summarize changes for a release.\n---\n\n# Procedure\n\nReview '
            "the verified changes.",
        )

        self.assertEqual(validate_skills(self.skills_dir), [])

    def test_rejects_name_that_does_not_match_directory(self) -> None:
        skill_file = self.write_skill(
            "release-notes",
            "---\nname: release_notes\ndescription: Draft release notes.\n"
            "---\n\n# Procedure\n",
        )

        errors = validate_skills(self.skills_dir)

        self.assertTrue(any("'name' must be 1-64" in error for error in errors))
        self.assertTrue(any("must match directory" in error for error in errors))
        self.assertTrue(all(str(skill_file) in error for error in errors))

    def test_rejects_missing_description_and_empty_body(self) -> None:
        self.write_skill(
            "release-notes",
            "---\nname: release-notes\n---\n",
        )

        errors = validate_skills(self.skills_dir)

        self.assertTrue(any("'description' must be" in error for error in errors))
        self.assertTrue(any("instructions must not be empty" in error for error in errors))

    def test_rejects_malformed_frontmatter(self) -> None:
        self.write_skill(
            "release-notes",
            "---\nname: [release-notes\ndescription: Draft notes.\n"
            "---\n\n# Procedure\n",
        )

        errors = validate_skills(self.skills_dir)

        self.assertTrue(any("invalid YAML frontmatter" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
