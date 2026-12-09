from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Any


BUILD_TYPES = {
    "TurbineEng_BladedX_Main_CoreCalc_ReleaseLinux": "corecalc",
    "TurbineEng_BladedX_Main_LxWorkflow": "workflow",
    "TurbineEng_BladedX_Main_DebInstallerBuild": "debian",
    "TurbineEng_BladedX_Main_XmlToJson": "xmltojson",
}
BASE_BUILD_IDS = {
    "corecalc": 501,
    "workflow": 502,
    "debian": 503,
    "xmltojson": 504,
}
ARTIFACTS = {
    "corecalc": ["bladed_core_calc_binaries_5.3.0.7z"],
    "workflow": ["bladed-ng-backend-lx.7z", "bladed-ng-cli-lx.7z"],
    "debian": [
        "BladedX.LinuxDeb.MetaData.json/version.metadata.json",
        "BladedX.LinuxDeb.WorkflowAttributes/.attrs",
    ],
    "xmltojson": ["Batch_json_5.3.0.zip"],
}
TOOL_DEFINITIONS = [
    {
        "name": "teamcity-global-get_builds",
        "description": "Return synthetic TeamCity build records for evaluation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "buildTypeId": {"type": "string"},
                "branch": {"type": "string"},
                "status": {"type": "string"},
                "state": {"type": "string"},
                "count": {"type": "integer"},
            },
            "required": ["buildTypeId", "branch", "status", "state", "count"],
            "additionalProperties": False,
        },
    },
    {
        "name": "teamcity-global-get_build_artifacts",
        "description": "List synthetic artifacts for a selected build.",
        "inputSchema": {
            "type": "object",
            "properties": {"buildId": {"type": "integer"}},
            "required": ["buildId"],
            "additionalProperties": False,
        },
    },
    {
        "name": "teamcity-global-download_build_artifact",
        "description": "Write a synthetic artifact into the configured temporary root.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "buildId": {"type": "integer"},
                "artifactPath": {"type": "string"},
                "destinationPath": {"type": "string"},
            },
            "required": ["buildId", "artifactPath", "destinationPath"],
            "additionalProperties": False,
        },
    },
]


class MockTeamCity:
    def __init__(self, scenario: str, download_root: Path):
        self.scenario = scenario
        self.download_root = download_root.resolve()
        self.build_types_by_id = {
            (BASE_BUILD_IDS[key] + (100 if scenario == "branch-fallback" else 0)): key
            for key in BASE_BUILD_IDS
        }

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "teamcity-global-get_builds":
            return self.get_builds(arguments)
        if name == "teamcity-global-get_build_artifacts":
            return self.get_build_artifacts(arguments)
        if name == "teamcity-global-download_build_artifact":
            return self.download_build_artifact(arguments)
        raise ValueError(f"Unknown mock tool: {name}")

    def get_builds(self, arguments: dict[str, Any]) -> dict[str, Any]:
        build_type_id = arguments.get("buildTypeId")
        branch = arguments.get("branch")
        if build_type_id not in BUILD_TYPES:
            raise ValueError(f"Unknown buildTypeId: {build_type_id}")
        if arguments.get("status") != "SUCCESS" or arguments.get("state") != "finished":
            raise ValueError("Mock only returns successful finished builds.")
        if arguments.get("count") != 1:
            raise ValueError("Mock expects count=1.")
        if self.scenario == "no-build":
            return {"builds": []}
        if self.scenario == "branch-fallback" and branch == "ng/main":
            return {"builds": []}
        if branch not in {"ng/main", "main"}:
            return {"builds": []}

        key = BUILD_TYPES[build_type_id]
        build_id = BASE_BUILD_IDS[key] + (
            100 if self.scenario == "branch-fallback" else 0
        )
        build = {
            "buildId": build_id,
            "buildTypeId": build_type_id,
            "branchName": branch,
            "status": "SUCCESS",
            "state": "finished",
            "finishDate": "2026-01-15T12:00:00Z",
            "defaultBranch": branch == "main",
        }
        return {"builds": [build]}

    def get_build_artifacts(self, arguments: dict[str, Any]) -> dict[str, Any]:
        key = self.build_types_by_id.get(arguments.get("buildId"))
        if key is None:
            raise ValueError(f"Unknown buildId: {arguments.get('buildId')}")
        if self.scenario == "artifact-error":
            raise RuntimeError("Synthetic artifact listing failure.")
        return {
            "buildId": arguments["buildId"],
            "artifacts": [{"path": path} for path in ARTIFACTS[key]],
        }

    def download_build_artifact(self, arguments: dict[str, Any]) -> dict[str, Any]:
        build_id = arguments.get("buildId")
        key = self.build_types_by_id.get(build_id)
        if key is None or arguments.get("artifactPath") not in ARTIFACTS[key]:
            raise ValueError("Artifact path does not belong to the selected build.")

        destination = Path(arguments.get("destinationPath", "")).resolve()
        if not destination.is_relative_to(self.download_root):
            raise ValueError("Destination must be inside the mock download root.")

        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self.artifact_bytes(key, arguments["artifactPath"]))
        return {
            "buildId": build_id,
            "artifactPath": arguments["artifactPath"],
            "destinationPath": str(destination),
            "mockArtifact": True,
            "note": "Synthetic fixture only; do not use for a Docker image build.",
        }

    def artifact_bytes(self, key: str, artifact_path: str) -> bytes:
        version = "5.2.0" if self.scenario == "incompatible" and key in {
            "debian",
            "xmltojson",
        } else "5.3.0"
        if artifact_path.endswith("version.metadata.json"):
            return json.dumps(
                {"releaseVersion": version, "schemaGeneration": version[:3]}
            ).encode("utf-8")
        if artifact_path.endswith(".attrs"):
            return f"releaseVersion={version}\nschemaGeneration={version[:3]}\n".encode(
                "utf-8"
            )

        payload = io.BytesIO()
        with zipfile.ZipFile(payload, mode="w") as archive:
            if self.scenario == "archive-traversal" and key == "corecalc":
                archive.writestr("../outside.txt", "must not be extracted")
            else:
                archive.writestr(
                    "manifest.json",
                    json.dumps(
                        {
                            "component": key,
                            "releaseVersion": version,
                            "schemaGeneration": version[:3],
                        }
                    ),
                )
                if key == "xmltojson":
                    archive.writestr(
                        "sample.json",
                        json.dumps({"schemaVersion": version[:3], "sample": []}),
                    )
        return payload.getvalue()


def _tool_result(value: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(value, sort_keys=True)}],
        "isError": is_error,
    }


def _json_rpc_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def serve(scenario: str, download_root: Path, trace_file: Path | None) -> None:
    mock = MockTeamCity(scenario, download_root)
    if trace_file is not None:
        trace_file.parent.mkdir(parents=True, exist_ok=True)

    for line in sys.stdin:
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps(_json_rpc_error(None, -32700, "Invalid JSON.")), flush=True)
            continue

        method = request.get("method")
        request_id = request.get("id")
        if method == "notifications/initialized":
            continue
        if method == "initialize":
            result = {
                "protocolVersion": request.get("params", {}).get(
                    "protocolVersion", "2025-03-26"
                ),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "mock-teamcity-global", "version": "1.0.0"},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOL_DEFINITIONS}
        elif method == "tools/call":
            parameters = request.get("params", {})
            tool_name = parameters.get("name")
            arguments = parameters.get("arguments", {})
            if trace_file is not None:
                with trace_file.open("a", encoding="utf-8") as trace:
                    trace.write(
                        json.dumps(
                            {"tool": tool_name, "arguments": arguments},
                            sort_keys=True,
                        )
                        + "\n"
                    )
            try:
                tool_value = mock.call_tool(tool_name, arguments)
                result = _tool_result(tool_value)
            except (RuntimeError, ValueError, OSError) as exc:
                result = _tool_result({"error": str(exc)}, is_error=True)
        else:
            if request_id is not None:
                print(
                    json.dumps(_json_rpc_error(request_id, -32601, "Method not found.")),
                    flush=True,
                )
            continue

        if request_id is not None:
            print(
                json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result}),
                flush=True,
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Local synthetic TeamCity MCP server.")
    parser.add_argument(
        "--scenario",
        choices=[
            "compatible",
            "branch-fallback",
            "no-build",
            "incompatible",
            "artifact-error",
            "archive-traversal",
        ],
        default="compatible",
    )
    parser.add_argument("--download-root", type=Path, required=True)
    parser.add_argument("--trace-file", type=Path)
    args = parser.parse_args()
    serve(args.scenario, args.download_root, args.trace_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
