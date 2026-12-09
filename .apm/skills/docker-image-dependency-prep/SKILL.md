---
name: docker-image-dependency-prep
description: Prepare or refresh version-compatible TeamCity artifacts under Docker/src/deps for a local Bladed Linux Docker image build. Use when a user asks to stage or update these build dependencies.
---

# Prepare TeamCity dependencies for a local Bladed Docker build

Stage a complete, compatible `Docker/src/deps/` tree from successful TeamCity artifacts so the local image build uses the intended binaries, metadata, and XML-to-JSON fixtures.

## When to use

Use this workflow when asked to prepare or refresh the dependencies for a local Bladed Linux Docker image build. It stages build inputs; it does not fix unrelated build or test failures.

## Procedure

### Confirm context and select builds

1. Identify the consuming Installers repository and its `Docker/src/deps/` directory from the active workspace. Resolve build context from current TeamCity results at run time, not from remembered build IDs. If the request references a work item or PR, resolve it in the active repository and use its stated branch/release context; ask if it cannot be identified uniquely. If the repository, destination, intended branch, or target release is missing or ambiguous, ask the user before selecting artifacts or changing files. Do not assume a consuming repository or release version.
2. Use the TeamCity MCP tools directly; do not start by browsing projects or searching the UI. For each configuration in the table below, call `teamcity-global-get_builds` with `buildTypeId`, `branch: "ng/main"`, `status: "SUCCESS"`, `state: "finished"`, and `count: 1`.
3. If an `ng/main` query returns no build, retry with `branch: "main"`. Confirm the returned `branchName` is `main` and `defaultBranch` is true. Do not silently use a build from another branch. If the user specified a different branch, query and verify that branch instead.
4. The four build-configuration queries are independent and may run in parallel. Do not use project-wide build discovery when the exact configuration ID is known.
5. Check each selected build's configuration, branch, status, finish time, and artifact listing before downloading. Build IDs are observations, not permanent pins.
6. Call `teamcity-global-get_build_artifacts` for each selected `buildId`. For nested artifacts such as DebInstaller metadata and workflow attributes, browse the returned artifact directory to identify the exact leaf path.
7. Download the exact listed artifact with `teamcity-global-download_build_artifact`, using its `buildId`, exact `artifactPath`, and an absolute `destinationPath` under a temporary staging directory.

| Build configuration | Artifact(s) | Destination under `Docker/src/deps/` |
|---|---|---|
| `TurbineEng_BladedX_Main_CoreCalc_ReleaseLinux` | `bladed_core_calc_binaries_*.7z` | Extract the archive payload into `dtbladed/` |
| `TurbineEng_BladedX_Main_LxWorkflow` | `bladed-ng-backend-lx.7z` | Extract the archive payload into `backend/` |
| `TurbineEng_BladedX_Main_LxWorkflow` | `bladed-ng-cli-lx.7z` | Extract the archive payload into `cli/` |
| `TurbineEng_BladedX_Main_DebInstallerBuild` | `BladedX.LinuxDeb.MetaData.json/version.metadata.json` | `generated/version.metadata.json` |
| `TurbineEng_BladedX_Main_DebInstallerBuild` | `BladedX.LinuxDeb.WorkflowAttributes/.attrs` | `workflow-attrs/.attrs` |
| `TurbineEng_BladedX_Main_XmlToJson` | Latest `Batch_json_*.zip` | Extract the archive payload into `xmltojson/` |

TeamCity's DebInstaller artifact paths include folders: copy the named leaf files to the destinations above. For archives, place their payload contents in the destination (not an extra folder named after the archive); retain directories that are part of the archive's expected payload.

If TeamCity MCP tools are unavailable, use the TeamCity UI or API with the same configuration, branch, status, and artifact checks. If no qualifying or compatible build set can be found, report which inputs are missing and ask how the user wants to proceed; do not substitute another branch or release silently.

### Stage, validate, and install

1. Download all selected artifacts into a temporary staging area. Inspect archive listings before extraction. Reject absolute paths and parent-traversal paths, and do not follow archive links outside staging.
2. Extract into clean staging folders, never over existing dependencies. Keep the current `src/deps` inputs intact until the complete replacement set has been extracted and checked.
3. Verify the staged tree against the consuming repository's `Docker/README.md`. Check that `version.metadata.json`, `.attrs`, CoreCalc and Workflow binaries, and the XML-to-JSON sample schema versions belong to the same intended Bladed release/schema generation. Do not rely on artifact filenames alone when metadata or fixture schema declarations can be inspected.
4. If the newest successful artifacts do not form a compatible set, select successful builds that do and repeat the checks. Do not mix artifacts from different release/schema generations; for example, a 5.2 metadata or fixture set with 5.3 binaries has caused validation and simulation-test failures.
5. Once every input is present and compatible, ask the user before replacing existing `Docker/src/deps` contents if they have not already authorized that replacement. Install only the expected files and folders, preserving unrelated files where possible.
6. From the consuming Installers repository, run the image-build task only when requested:

   ```powershell
   .\Docker\build.ps1 Image-Build
   ```

7. Report the selected build IDs and branches, installed inputs, compatibility checks, and build result. If validation or the build fails, surface the specific failure and retain or restore the pre-existing dependencies rather than reporting success.

## Permissions and dependencies

- Requires a TeamCity MCP connection with permission to read build metadata/artifact listings and download artifacts. The UI or API fallback requires equivalent read/download access.
- Writes to a temporary staging directory and, after compatibility checks and user authorization, to the consuming repository's `Docker/src/deps/`. It may run the local Docker image-build script only when requested.
- Do not request, store, or expose credentials. Use the authentication configured in the TeamCity client or connector.
- This workflow covers artifact selection and preparation only. Handle unrelated changes, including the `Docker/tests/dist.tests.ps1` PowerShell stderr-capture fix, separately.

For the dependency layout and build entry point, consult the consuming repository's `Docker/README.md` and `Docker/docker.build.ps1`. The verified knowledge card `.pcf/knowledge/domains/linux-docker-local-artifact-inputs.md` records version-mismatch failure history when available in that repository; the TeamCity mappings above are the source map for this workflow.
