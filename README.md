# AI.Bladed.Skills

A shared, version-controlled catalog of reusable AI-agent skills, primarily for
connecting AI workflows to external tools across the software development
lifecycle (SDLC). Install skills into the user scope to reuse them across
projects, or into a project when its workflow needs a local variant.

## Direction

This repository is an [APM](https://github.com/microsoft/apm) package. Author
skills using the open [Agent Skills](https://agentskills.io) format, alongside
other APM-supported agent primitives:

```text
.apm/
  skills/<skill-name>/SKILL.md
  agents/
  instructions/
  prompts/
  hooks/
apm.yml
templates/
  skill-template/
    SKILL.md
```

Install selected skills at user scope to reuse them across projects, or at
project scope when a consuming repository needs a pinned dependency. The
package does not pin deployment targets; consumers choose their own hosts.
See the [authoring guide](docs/authoring-skills.md) and
[tooling evaluation](docs/tooling-evaluation.md) for workflow, validation,
and install details.

Skills describe workflows; they do not supply external tool connections by
themselves. Use MCP or a host-native connector to provide SDLC tools, and keep
authentication and permissions in that connector/client configuration—not in
this repository. A skill should discover the active repository, PR, build, and
other identifiers at run time instead of assuming a particular consuming
repository or its release version.

## Tooling decision and rollout

See [the tooling evaluation and adoption plan](docs/tooling-evaluation.md) for
the connector/skill separation, alternatives considered, why each is or is not
a good fit—including GitHub CLI, Vercel Skills CLI, and Microsoft APM—and the
proposed phases for validation and distribution.

See the [draft evaluation proposal](docs/evaluation-proposal.md) for candidate
frameworks and a safe baseline-versus-skill pilot design.

No Bladed workflow is included yet: the first real skill should be based on a
specific, repeatable task and checked with a Bladed subject-matter expert.
