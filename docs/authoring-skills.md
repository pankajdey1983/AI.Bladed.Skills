# Authoring AI context

This repository is an APM package. Keep publishable, host-neutral primitives
under `.apm/`; APM maps them to the selected agent's runtime directories.
`apm.yml` intentionally does not pin `targets`, so consumers choose their own
hosts.

```text
.apm/
  skills/<skill-name>/SKILL.md
  agents/<name>.agent.md
  instructions/<name>.instructions.md
  prompts/<name>.prompt.md
  hooks/<name>.json
```

MCP server dependencies belong in `apm.yml`, not in a skill's instructions.
Do not commit credentials or personal connector configuration. Hooks and
scripts execute on a consumer's machine; only add them for a reviewed need.

## Add a skill

1. Copy `templates/skill-template` to `.apm/skills/<skill-name>`.
2. Replace the template content, set a lowercase hyphenated `name` that
   matches the directory, and write a specific `description` that says when
   the skill should be used.
3. Keep the workflow reusable across consuming projects and their versions.
   Resolve repository, work item, PR, and build context at run time, and ask
   when context is missing or ambiguous.
4. Put optional references, assets, and scripts beside `SKILL.md`. Keep the
   main workflow focused and document permissions, external dependencies,
   verification, and failure handling.

## Validate and smoke-test

Install the development dependency once, then run:

```shell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python scripts/validate_skills.py
apm audit --file .apm/skills/<skill-name>/SKILL.md
```

The validator checks frontmatter parsing, required metadata, Agent Skills
`name` and `description` constraints, directory/name agreement, and a
non-empty instruction body. It does not evaluate whether a workflow is
factually correct, safe, or effective. `apm audit --file` checks for hidden
Unicode; it is not a content or security review.

Before publishing a change, install the working copy into a disposable
consumer repository with APM and inspect the deployed files. Exercise the
skill with its intended client and connector; do not test write-capable
workflows against production systems without explicit authorization.
