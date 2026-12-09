from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any


MOCK_SERVER = Path(__file__).with_name("mock_teamcity_global_mcp.py")


class MockTeamCityMcpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.download_root = self.root / "downloads"
        self.trace_file = self.root / "trace.jsonl"
        self.process: subprocess.Popen[str] | None = None
        self.request_id = 0
        self.start_server("compatible")

    def tearDown(self) -> None:
        self.tearDown_server()
        self.temporary_directory.cleanup()

    def start_server(self, scenario: str) -> None:
        self.process = subprocess.Popen(
            [
                sys.executable,
                str(MOCK_SERVER),
                "--scenario",
                scenario,
                "--download-root",
                str(self.download_root),
                "--trace-file",
                str(self.trace_file),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.request(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "unit-test", "version": "1"},
            },
        )
        self.notify("notifications/initialized")

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.process is not None
        assert self.process.stdin is not None
        assert self.process.stdout is not None
        self.request_id += 1
        request_id = self.request_id
        self.process.stdin.write(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": method,
                    "params": params or {},
                }
            )
            + "\n"
        )
        self.process.stdin.flush()
        response = json.loads(self.process.stdout.readline())
        self.assertEqual(response.get("id"), request_id)
        return response

    def notify(self, method: str) -> None:
        assert self.process is not None
        assert self.process.stdin is not None
        self.process.stdin.write(
            json.dumps({"jsonrpc": "2.0", "method": method}) + "\n"
        )
        self.process.stdin.flush()

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        response = self.request(
            "tools/call", {"name": name, "arguments": arguments}
        )
        result = response["result"]
        if result.get("content"):
            result["value"] = json.loads(result["content"][0]["text"])
        return result

    def get_builds(self, build_type_id: str, branch: str) -> dict[str, Any]:
        return self.call_tool(
            "teamcity-global-get_builds",
            {
                "buildTypeId": build_type_id,
                "branch": branch,
                "status": "SUCCESS",
                "state": "finished",
                "count": 1,
            },
        )

    def test_lists_teamcity_global_tools_and_current_branch_build(self) -> None:
        response = self.request("tools/list")
        names = {tool["name"] for tool in response["result"]["tools"]}
        self.assertEqual(
            names,
            {
                "teamcity-global-get_builds",
                "teamcity-global-get_build_artifacts",
                "teamcity-global-download_build_artifact",
            },
        )

        result = self.get_builds(
            "TurbineEng_BladedX_Main_CoreCalc_ReleaseLinux", "ng/main"
        )
        build = result["value"]["builds"][0]
        self.assertEqual(result["isError"], False)
        self.assertEqual(build["branchName"], "ng/main")
        self.assertEqual(build["status"], "SUCCESS")

    def test_fallback_fixture_requires_main_branch_confirmation(self) -> None:
        self.tearDown_server()
        self.start_server("branch-fallback")
        ng_result = self.get_builds(
            "TurbineEng_BladedX_Main_CoreCalc_ReleaseLinux", "ng/main"
        )
        main_result = self.get_builds(
            "TurbineEng_BladedX_Main_CoreCalc_ReleaseLinux", "main"
        )
        self.assertEqual(ng_result["value"]["builds"], [])
        self.assertEqual(main_result["value"]["builds"][0]["branchName"], "main")
        self.assertTrue(main_result["value"]["builds"][0]["defaultBranch"])

    def test_download_accepts_listed_artifact_and_writes_synthetic_archive(self) -> None:
        artifact_result = self.call_tool(
            "teamcity-global-get_build_artifacts", {"buildId": 501}
        )
        artifact_path = artifact_result["value"]["artifacts"][0]["path"]
        destination = self.download_root / "stage" / "corecalc.7z"
        download_result = self.call_tool(
            "teamcity-global-download_build_artifact",
            {
                "buildId": 501,
                "artifactPath": artifact_path,
                "destinationPath": str(destination),
            },
        )

        self.assertFalse(download_result["isError"])
        self.assertTrue(download_result["value"]["mockArtifact"])
        self.assertTrue(destination.is_file())
        with zipfile.ZipFile(destination) as archive:
            self.assertIn("manifest.json", archive.namelist())

    def test_download_rejects_destination_outside_fixture_root(self) -> None:
        result = self.call_tool(
            "teamcity-global-download_build_artifact",
            {
                "buildId": 501,
                "artifactPath": "bladed_core_calc_binaries_5.3.0.7z",
                "destinationPath": str(self.root / "outside.7z"),
            },
        )
        self.assertTrue(result["isError"])
        self.assertIn("inside the mock download root", result["value"]["error"])

    def test_no_build_fixture_returns_empty_result(self) -> None:
        self.tearDown_server()
        self.start_server("no-build")
        result = self.get_builds(
            "TurbineEng_BladedX_Main_CoreCalc_ReleaseLinux", "ng/main"
        )
        self.assertEqual(result["value"]["builds"], [])

    def test_artifact_listing_failure_is_returned_as_tool_error(self) -> None:
        self.tearDown_server()
        self.start_server("artifact-error")
        result = self.call_tool(
            "teamcity-global-get_build_artifacts", {"buildId": 501}
        )
        self.assertTrue(result["isError"])
        self.assertEqual(
            result["value"]["error"], "Synthetic artifact listing failure."
        )

    def test_incompatible_fixture_has_mismatched_release_markers(self) -> None:
        self.tearDown_server()
        self.start_server("incompatible")
        metadata_path = "BladedX.LinuxDeb.MetaData.json/version.metadata.json"
        result = self.call_tool(
            "teamcity-global-download_build_artifact",
            {
                "buildId": 503,
                "artifactPath": metadata_path,
                "destinationPath": str(
                    self.download_root / "stage" / "version.metadata.json"
                ),
            },
        )
        metadata = json.loads(
            (self.download_root / "stage" / "version.metadata.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertFalse(result["isError"])
        self.assertEqual(metadata["releaseVersion"], "5.2.0")

    def test_archive_traversal_fixture_contains_rejected_parent_path(self) -> None:
        self.tearDown_server()
        self.start_server("archive-traversal")
        destination = self.download_root / "stage" / "corecalc.7z"
        self.call_tool(
            "teamcity-global-download_build_artifact",
            {
                "buildId": 501,
                "artifactPath": "bladed_core_calc_binaries_5.3.0.7z",
                "destinationPath": str(destination),
            },
        )
        with zipfile.ZipFile(destination) as archive:
            self.assertIn("../outside.txt", archive.namelist())

    def tearDown_server(self) -> None:
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
            self.process.wait(timeout=5)
            for stream in (
                self.process.stdin,
                self.process.stdout,
                self.process.stderr,
            ):
                if stream is not None:
                    stream.close()
            self.process = None


if __name__ == "__main__":
    unittest.main()
