# Skill-hosting tooling evaluation

## Recommendation

Use Microsoft APM as the package and installation layer, with authoring sources
under `.apm/`. This supports multiple independent skills and other agent
primitives while keeping sources separate from host-specific install paths.
Install selected skills into user scope for reuse across projects; use project
scope only when a workflow should be pinned and reviewed with that project.
The package intentionally leaves `targets` unset so consumers choose their
own agent hosts.

The `.apm/` source layout is not the root `skills/<name>/SKILL.md` layout
expected by some standalone skill installers. Do not duplicate the catalog to
make those tools discover it; use APM to deploy the package to the selected
host.

For external SDLC systems, separate the layers: a skill is the reusable
procedure; MCP or a host-native connector exposes the actual tools and
authenticated operations. A skill must not assume a consuming repository's
release/version. It should discover the active project and work item/PR/build
identifiers at run time, and state what to do when context is missing or
ambiguous.

This is not a claim that every agent or connector works identically. The skill
format standardizes package shape; clients still control discovery, invocation,
tool permissions, authentication, and runtime behavior. Record and test the
specific host/connector combinations this catalog promises to support.

## Options and challenges

| Option | What it is good for | Why it may be a bad choice here | Decision |
| --- | --- | --- | --- |
| **Agent Skills (`SKILL.md`)** | Portable, task-scoped workflows with optional references, assets, and scripts; progressive disclosure avoids loading every procedure all the time. | The standard does not standardize installation paths or all host-specific fields and behavior. A valid skill may not be discovered by a client until installed in its preferred directory; automatic selection can also be inconsistent. | **Use as the authoring format.** Keep instructions in the standard fields and test each intended host. |
| **Vendor-specific instructions, prompts, or agents** | Host-specific project rules, always-on guidance, explicit commands, or agent personas. They can provide a better fit for one product's UX. | They are not a neutral skills catalog. Maintaining equivalent workflows in multiple formats creates drift, and always-on instructions can waste context or apply when a task is unrelated. | **Do not use as the canonical skill store.** Add a thin adapter only when a client needs one. |
| **MCP server/connector** | A standard way to expose external systems, data, and callable operations to compatible AI clients. This directly fits SDLC workflows that use issue trackers, source control, PRs, CI, or test systems. | MCP is not a skill library and does not define the workflow. Each server still needs trusted sourcing, client setup, authentication, least-privilege scopes, availability, and review of write-capable tools. Client support and tool names can differ. | **Use as the preferred integration layer where supported.** Treat connector setup and access policy as a separate prerequisite; document required tool capabilities without hardcoding one provider's opaque tool names when alternatives exist. |
| **Host-native SDLC integrations** | First-party connections can offer a smoother login and product-specific experience, and may already be centrally managed. | They can be host-bound, may expose different operations across clients, and can make a supposedly portable skill depend on one specific tool naming/API shape. | **Use where already provisioned**, but describe the required capability and verify other clients before claiming portability. |
| **Direct REST/API calls or bundled scripts** | Useful for a deterministic operation where no suitable MCP/native connector exists, or for non-interactive automation. | Skills then inherit API/auth setup, SDK versions, rate limits, retries, secrets handling, and provider-specific code. Bundled scripts also need environment and security maintenance; credentials must never be embedded in the repository. | **Fallback only.** Prefer an existing trusted connector; if needed, isolate and test the client, document prerequisites, and obtain credentials through the caller's secure environment. |
| **Browser/UI automation** | Can bridge a system that has no API or connector, or validate a user-visible flow. | Selectors and pages change, authentication/session handling is fragile, and UI agents can misread state. It is a poor default for reliable SDLC mutations or bulk operations. | **Last resort for tool integration.** Prefer stable APIs/connectors for data and actions; keep UI automation read-only or approval-gated where possible. |
| **Plugins and marketplaces** | Discoverable packaging and distribution of skills, connectors, and other integrations. | They tie release and installation to marketplace-specific packaging and supported surfaces. That is unnecessary overhead before the repository has proven, stable skills; a listing also does not guarantee consistent runtime support. | **Defer distribution packaging.** Revisit when external users need a supported install/update experience. |
| **A skill installer/aggregator CLI** | Searches a source catalog, installs to host-specific user/project paths, and may track updates. It reduces manual copying. | It adds an external tool and supply-chain dependency; host coverage and paths vary. Install success does not prove correctness, safety, or compatibility. Two installers can overwrite or compete for the same destination. | **Use one installer per host/destination.** Preview and inspect skills first; keep the Git repository as the source of truth and retain a manual installation path. |
| **Custom skill portal or agent runtime** | Tailored UX, centralized policy, analytics, or workflow execution when the product requires them. | It would make this small content repository responsible for a web service/runtime, auth, hosting, and ongoing compatibility. That is a large cost before use cases or governance are known. | **Do not build now.** Require a concrete product requirement and owner before reconsidering. |

## Discovery and installation tooling

These are different layers: a **catalog** helps find a skill; an **installer**
puts it where a client loads it; a **plugin marketplace** may bundle skills
with servers, hooks, and other executable components. A popularity rank or
successful install is not a security review.

| Tool | Discovery and install/update model | Advantages for this catalog | Challenges / reasons not to standardize on it alone |
| --- | --- | --- | --- |
| **GitHub CLI: `gh skill`** | `gh skill search` uses GitHub Code Search across public `SKILL.md` files; `preview` displays content and bundled file tree; `install` supports user/project scope and many named agents; `update` checks source metadata; `publish --dry-run` validates, and publish creates a GitHub release. | One tool covers search, inspection, host-specific installation, update, and validation for a root `skills/` catalog. User scope supports cross-project reuse. Does not require Node. | This repository uses APM's `.apm/` package layout instead, so the CLI is not the source/deployment workflow here. Skill commands are in public preview and subject to change. Search only covers public GitHub repositories; it is not a private organization registry. Publishing creates versioned releases; skip publishing when users should simply follow the default branch. |
| **Vercel Skills CLI (`npx skills`)** | `skills.sh` is its discovery/leaderboard site; `npx skills find` searches; `skills add` installs from GitHub, GitLab, Azure Repos, other Git URLs, URLs, or local paths. `--global` installs to user scope; `--agent` selects hosts. Project installs can record a lock file; `check`/`update` manage changes. | Broad host coverage (the project lists 75+ agents), supports cross-project installation, and can install from Azure Repos as well as GitHub for root `skills/` catalogs. | This repository uses APM's `.apm/` package layout instead, so the CLI is not the source/deployment workflow here. Requires Node.js 22.20+ and the npm CLI. The CLI and leaderboard collect anonymous install telemetry; opt-out is available. The leaderboard is based on installs, not a quality guarantee, and the maintainer explicitly cannot guarantee every listed skill's safety. Project lock files pin fetched commits, which may be unnecessary for a user-scope skill intended to follow upstream. |
| **Microsoft APM (Agent Package Manager)** | Git-based package manager for skills and other agent primitives. A package can be a whole repo or one skill. `apm install -g` installs into user-level agent directories across selected targets; project installs use `apm.yml` and `apm.lock.yaml`. Configured marketplaces support browse/search by package name, and orgs can publish a curated marketplace. | Strong choice when the same skill should be installed consistently across multiple projects and agent hosts. It generates host-specific file locations, supports GitHub/Azure DevOps/GitLab sources, resolves transitive packages, verifies locked file hashes, offers CI drift checks, and can gate hooks/MCP executables. | APM is dependency management, not a public global skill search engine: `apm search` searches a configured marketplace. Even `-g` maintains a user-level manifest/lock and pins an exact commit until explicitly updated, so it is not an unversioned “always latest” feed. Org policy currently does not govern `-g` installs. The lock proves content integrity, not trust; the default executable/policy controls need deliberate hardening, and hidden-Unicode scanning does not detect malicious visible instructions or sandbox execution. The manifest specification is still evolving. |
| **VS Code Agent Customizations Marketplace (Preview)** | In VS Code, browse the GitHub Feed or configured plugin marketplaces, filter with `@type:skill`, inspect publisher/source/files, then install to user or workspace scope. VS Code tracks marketplace-installed skills and can repair missing packaged files. | Best integrated discovery and verification UX for a VS Code/Copilot workflow; user scope matches the cross-project use case; shows provenance before install. | Marketplace/GitHub Feed is a preview and depends on harness and organization policy. It is an IDE workflow rather than a general CLI/package manager. Skills supplied directly by MCP servers are separately experimental, Copilot-harness-only, disabled by default, and tied to a running/authenticated server. |
| **Vendor plugin marketplaces** (Claude Code, OpenAI/Codex, VS Code plugins) | Search a host's marketplace, then install a plugin package; plugins can bundle skills and, depending on host, MCP servers, hooks, agents, and more. Some support user and project scopes and managed updates. | Useful when skills and their required connector/configuration must be shipped together as a turnkey integration. Claude Code and VS Code also support private/team marketplaces. | Not a portable skill-only installer: package formats and supported surfaces differ. Installing extra hooks/MCP servers expands trust and permission requirements. A plugin can add per-session context or start processes; OpenAI's plugin support is not available in its IDE extension. Use only if a bundle solves a real onboarding need. |
| **Manual Git download/copy** | Preview the repository in a browser, then copy a skill folder into the selected host's user/project skills directory. | No additional package manager; easy to audit or use in restricted environments. | No reliable source metadata, update detection, conflict handling, or host path selection. Easy to copy only `SKILL.md` and miss needed references/scripts. Keep as an emergency fallback, not the team workflow. |

### Suggested usage for this repository

For cross-project user-scope installation, APM installs the selected package
primitives into the chosen host locations:

```shell
apm install -g pankajdey1983/AI.Bladed.Skills --skill <skill-name> --target copilot,claude
```

For a consuming project that should record and pin the dependency:

```shell
apm install pankajdey1983/AI.Bladed.Skills --skill <skill-name> --target copilot
```

APM's global install maintains a user-level manifest/lock and pins a commit
until deliberately updated. That pin is independent of the consuming
project's version; organization policy does not currently govern `-g`
installs. Do not install the same skill to the same host/location with
multiple tools. APM's `apm audit --file` can scan a source skill for hidden
Unicode; the repository validator and APM smoke test cover different checks.
VS Code users can alternatively install through its Customization Marketplace
when a compatible marketplace package is available.

## Proposed rollout

### Phase 1 — Agree scope and seed one workflow

- Confirm intended AI clients, repository license, who owns connector
  configuration, and who approves domain instructions.
- Select one frequent, bounded SDLC workflow that spans an external tool and a
  code project (for example, PR-comment triage or CI/build failure
  investigation), with a known-good result and an owner who can verify it.
- Keep the skill independent of the consuming repository's release/version:
  resolve repository, branch, PR/work-item, and build context at invocation
  time, with an explicit clarification step when it cannot be identified.
- Keep each skill focused. State its trigger, prerequisites, steps, expected
  output, verification, and failure/escalation path.

### Phase 2 — Establish connector and access prerequisites

- Inventory existing MCP servers and native integrations before building
  anything. The current development environment exposes GitHub, Azure DevOps
  pull-request, and TeamCity integrations, but availability in a user's other
  projects or clients must be confirmed separately.
- For each chosen integration, record the client(s), server/provider, required
  read/write capabilities, authentication owner, least-privilege scopes, and
  approval boundary. Never commit tokens, credentials, or personal connection
  configuration.
- Prefer read-only investigation first. Make mutations (such as posting or
  resolving PR comments) explicit, narrowly scoped, and subject to the host's
  approval controls.

### Phase 3 — Establish quality gates

- Use the repository validator for frontmatter, name/folder matching, naming
  constraints, and non-empty instructions. Add link checks if a real skill
  introduces local-reference complexity.
- Add review checks for factual accuracy, unsafe or over-broad tool permissions,
  scripts, network assumptions, and secrets. Keep `allowed-tools` absent unless
  a reviewed workflow requires it.
- Test the workflow manually in the intended client with the chosen external
  connector and record realistic success, no-access, ambiguous-context, and
  tool-failure cases. A metadata check alone does not prove that the agent
  follows the procedure correctly.
- Use the [draft evaluation proposal](evaluation-proposal.md) to compare a
  baseline and with-skill run, and to keep utility and safety evidence separate.

### Phase 4 — Add clients based on evidence

- Test the same skill in another requested host (for example Claude Code or
  Codex) using user-scope installation or that host's documented location.
- Record differences in a short compatibility note. Keep the shared `SKILL.md`
  standard-first; isolate necessary host-specific behavior rather than
  duplicating the full workflow.
- Do not promise support for a client until discovery, invocation, references,
  external connector access, and any scripts have been exercised there.

### Phase 5 — Scale and distribute

- The repository runs structural skill validation in CI. Add
  behavior-focused smoke cases when the first real skill is maintained;
  metadata validation does not establish workflow correctness or safety.
- Treat skill releases independently from consuming project versions. Introduce
  tags or pinning only if users need reproducibility; do not couple a skill's
  applicability to a particular project release.
- Evaluate marketplace/plugin packaging only when onboarding, updates, or
  discoverability are demonstrated pain points.
- Add another MCP/native connector only for a concrete workflow; design
  least-privilege access and explicit user approval for write operations.

## Evidence and references

- [Agent Skills specification](https://agentskills.io/specification): required
  `SKILL.md` metadata, naming rules, optional directories, and progressive
  disclosure.
- [GitHub Copilot: Agent skills](https://docs.github.com/en/copilot/concepts/customizations/agent-skills):
  Copilot support and repository/personal discovery locations.
- [VS Code: Agent Skills](https://code.visualstudio.com/docs/agent-customization/agent-skills)
  and [skill locations reference](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference):
  skill-vs-instruction distinction and harness-specific directories.
- [Claude Code: Skills](https://code.claude.com/docs/en/skills): standard
  compatibility and Claude-specific extensions.
- [OpenAI: Build skills](https://learn.chatgpt.com/docs/build-skills) and
  [plugins](https://learn.chatgpt.com/docs/plugins): skill use across ChatGPT
  and Codex and plugin packaging capabilities.
- [Model Context Protocol](https://modelcontextprotocol.io/introduction):
  standard for connecting AI applications to external systems, data, and tools.
- [Vercel `skills` CLI](https://github.com/vercel-labs/skills): an example of
  multi-agent discovery and installation tooling; [skills.sh docs](https://skills.sh/docs)
  explain leaderboard ranking and telemetry.
- [GitHub CLI `gh skill`](https://cli.github.com/manual/gh_skill): search,
  preview, install, update, and publish subcommands.
- [Microsoft APM](https://github.com/microsoft/apm) and its
  [consumer install guide](https://microsoft.github.io/apm/consumer/install-packages/),
  [harness/scope guide](https://microsoft.github.io/apm/consumer/choose-harnesses/),
  [marketplace guide](https://microsoft.github.io/apm/consumer/installing-from-marketplaces/),
  and [security model](https://microsoft.github.io/apm/enterprise/security/).
- [VS Code Agent Skills](https://code.visualstudio.com/docs/agent-customization/agent-skills)
  and [Customizations overview](https://code.visualstudio.com/docs/agent-customization/overview):
  marketplace sources, scope selection, and experimental MCP-provided skills.
- [Claude Code plugins](https://code.claude.com/docs/en/plugins/overview) and
  [OpenAI plugins](https://learn.chatgpt.com/docs/plugins): host-specific
  bundle and marketplace approaches.
