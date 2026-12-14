"""Verify a fresh installed workflow using only stdlib and installed project APIs.

Run outside pytest with a fresh Python 3.13 wheel environment and -I -X utf8.
Artifacts and JSON reports belong outside the source checkout.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import importlib.metadata as metadata
import json
import os
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path, PurePosixPath

_EXPECTED = (
    "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
    "Site: Fictional dry-zone plot, Sri Lanka\n"
    "Rainfall (fictional, last 7 days): 5.0 mm\n"
    "Soil moisture (fictional): 18.0%\n"
    "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
    "This is a reference demonstration, not a forecast or farming recommendation."
)
_PACKAGED_CANDIDATE = (
    "README.md",
    "docs/api/agentos.md",
    "docs/tutorials/colombo-history.md",
    "docs/tutorials/question-selection.md",
    "tests/fixtures/workflow_questions.json",
    "apps/agriflow/data/colombo.csv",
    "apps/agriflow/data/colombo-source.json",
    "docs/architecture/overview.md",
    "tests/e2e/test_sprint3_recovery.py",
    "tests/packaging/verify_installed_workflow.py",
)
_EXCLUDED_CANDIDATE = (
    "AGENTS.md",
    "docs/handoff/CODEX_START.md",
    "docs/handoff/SPRINT-3-PLAN.md",
    "docs/handoff/SPRINT-5-PLAN.md",
    "docs/handoff/SPRINT-6-PLAN.md",
    "docs/handoff/SPRINT-7-PLAN.md",
    "docs/handoff/STATUS.md",
    "docs/handoff/TASKS.md",
    "docs/handoff/VERIFICATION.md",
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _normalize(name: str) -> str:
    return name.lower().replace("_", "-").replace(".", "-")


def _project(source: Path) -> tuple[str, str]:
    project = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    name, version = project["name"], project["version"]
    _require(isinstance(name, str) and isinstance(version, str), "invalid project identity")
    return str(name), str(version)


def _check_names(names: list[str]) -> None:
    excluded = {
        ".git",
        ".venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "site",
        "node_modules",
    }
    for name in names:
        path = PurePosixPath(name)
        _require(not path.is_absolute() and ".." not in path.parts, "unsafe archive path")
        _require(not excluded.intersection(path.parts), "cache or environment in archive")
        _require(
            not path.name.startswith(".env") and path.suffix not in {".pem", ".key"},
            "credential-shaped file in archive",
        )


def _archives(source: Path, artifacts: Path) -> dict[str, object]:
    wheels = sorted(artifacts.glob("*.whl"))
    sdists = sorted(artifacts.glob("*.tar.gz"))
    _require(len(wheels) == len(sdists) == 1, "require one fresh wheel and sdist")
    checksums: dict[str, object] = {}
    for path in (*wheels, *sdists):
        data = path.read_bytes()
        checksums[path.name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    with zipfile.ZipFile(wheels[0]) as archive:
        _require(archive.testzip() is None, "wheel checksum failure")
        names = archive.namelist()
        _check_names(names)
        _require("agentos/py.typed" in names, "typing marker missing")
        _require(
            archive.read("agentos/py.typed") == (source / "src/agentos/py.typed").read_bytes(),
            "typing marker differs",
        )
        modules = 0
        for name in names:
            if name.endswith(".py") and name.startswith(("agentos/", "apps/")):
                relative = "src/" + name if name.startswith("agentos/") else name
                _require(
                    archive.read(name) == (source / relative).read_bytes(), "wheel source differs"
                )
                modules += 1
        for resource in (
            "apps/agriflow/data/colombo.csv",
            "apps/agriflow/data/colombo-source.json",
        ):
            _require(
                archive.read(resource) == (source / resource).read_bytes(), "wheel resource differs"
            )
        wheel_members = len(names)
        name, version = _project(source)
        dist_info = f"{_normalize(name).replace('-', '_')}-{version}.dist-info"
        backend = archive.read(f"{dist_info}/WHEEL").decode()
    with tarfile.open(sdists[0]) as archive:
        names = archive.getnames()
        _check_names(names)
        files: dict[str, bytes] = {}
        for member in archive.getmembers():
            if member.isfile():
                relative = "/".join(PurePosixPath(member.name).parts[1:])
                stream = archive.extractfile(member)
                _require(stream is not None, "sdist member unreadable")
                if stream is None:
                    raise AssertionError("sdist member unreadable")
                files[relative] = stream.read()
                path = source / relative
                if path.is_file():
                    _require(files[relative] == path.read_bytes(), "sdist source differs")
                else:
                    _require(relative == "PKG-INFO", "unexpected generated sdist file")
        for name in (*_PACKAGED_CANDIDATE, "pyproject.toml", "uv.lock"):
            _require(name in files, "required candidate file missing from sdist")
        for name in _EXCLUDED_CANDIDATE:
            _require(name not in files, "existing sdist exclusion policy changed")
        sdist_members = len(names)
    return {
        "artifacts": checksums,
        "wheel_members": wheel_members,
        "sdist_members": sdist_members,
        "matched_wheel_python_modules": modules,
        "backend": backend,
        "packaged_candidate_paths": list(_PACKAGED_CANDIDATE),
        "excluded_by_existing_policy": list(_EXCLUDED_CANDIDATE),
    }


def _installation(source: Path) -> dict[str, object]:
    prefix = Path(sys.prefix).resolve()
    _require(sys.version_info[:2] == (3, 13), "acceptance requires Python 3.13")
    _require(prefix != Path(sys.base_prefix).resolve(), "fresh virtual environment required")
    imports: dict[str, str] = {}
    for name in (
        "agentos",
        "agentos.adapters",
        "apps.agriflow.dry_spell",
        "apps.agriflow.providers",
        "apps.agriflow.browser_demo",
        "apps.agriflow.historical",
        "apps.agriflow.historical_workflow",
        "apps.agriflow.historical_demo",
        "apps.agriflow.planner",
        "apps.agriflow.question_demo",
    ):
        module = importlib.import_module(name)
        _require(module.__file__ is not None, "installed module has no file")
        if module.__file__ is None:
            raise AssertionError("installed module has no file")
        path = Path(module.__file__).resolve()
        _require(
            path.is_relative_to(prefix) and "site-packages" in path.parts,
            "checkout import detected",
        )
        _require(not path.is_relative_to(source), "editable source import detected")
        imports[name] = str(path)
    lock = tomllib.loads((source / "uv.lock").read_text(encoding="utf-8"))
    locked = {(_normalize(package["name"]), package["version"]) for package in lock["package"]}
    installed = [
        (_normalize(dist.metadata["Name"]), dist.version) for dist in metadata.distributions()
    ]
    _require(all(pair in locked for pair in installed), "installed version differs from lock")
    name, version = _project(source)
    dist = metadata.distribution(name)
    _require(_normalize(dist.metadata["Name"]) == _normalize(name), "distribution name changed")
    _require(dist.version == version, "distribution version changed")
    _require(dist.metadata["Requires-Python"] == ">=3.13", "Python requirement changed")
    return {
        "imports": imports,
        "installed_versions_match_lock": len(installed),
        "distribution_version": dist.version,
    }


async def _exercise() -> dict[str, object]:
    from apps.agriflow.dry_spell import BRIEFING, RAINFALL, SOIL_MOISTURE, build_workflow, run_demo
    from apps.agriflow.providers import BriefingRequest, RainfallReading, SoilMoistureReading

    from agentos.base import LifecycleState, WorkflowError
    from agentos.core import ExecutionStatus

    _require(await run_demo() == _EXPECTED, "deterministic managed output differs")
    first, second = BriefingRequest("Failed fictional plot"), BriefingRequest("Recovered plot")
    cause = ValueError("synthetic installed provider failure")
    calls: list[tuple[str, BriefingRequest]] = []

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        calls.append(("rainfall", request))
        return RainfallReading(5.0, 7)

    async def soil(request: BriefingRequest) -> SoilMoistureReading:
        calls.append(("soil", request))
        if request is first:
            raise cause
        return SoilMoistureReading(18.0)

    runtime, executor = build_workflow(rainfall_provider=rainfall, soil_moisture_provider=soil)
    await runtime.initialize_async()
    await runtime.start_async()
    try:
        try:
            await runtime.run_workflow(executor, first)
        except WorkflowError as error:
            _require(error.__cause__ is cause, "provider cause identity lost")
            _require(str(error) == "workflow node execution failed", "unsafe public failure")
        else:
            raise AssertionError("injected provider failure swallowed")
        retained = executor.results
        _require(tuple(retained) == (RAINFALL, SOIL_MOISTURE), "failed prefix differs")
        _require(retained[RAINFALL].status is ExecutionStatus.SUCCESS, "rainfall success lost")
        _require(retained[SOIL_MOISTURE].status is ExecutionStatus.FAILED, "soil failure lost")
        _require(BRIEFING not in retained, "briefing ran after provider failure")
        _require(runtime.state is LifecycleState.STARTED, "failure changed lifecycle")
        old = tuple(retained.items())
        report = await runtime.run_workflow(executor, second)
        _require(
            report.status is ExecutionStatus.SUCCESS and report.value is not None,
            "explicit rerun failed",
        )
        if report.value is None:
            raise AssertionError("explicit rerun produced no outcomes")
        _require(
            tuple(report.value) == (RAINFALL, SOIL_MOISTURE, BRIEFING), "recovered graph differs"
        )
        _require(
            report.value[BRIEFING].value
            == _EXPECTED.replace("Fictional dry-zone plot, Sri Lanka", second.site_label),
            "recovered briefing differs",
        )
        _require(tuple(retained.items()) == old, "old snapshot changed")
        _require(
            all(report.value[node] is not result for node, result in old), "rerun reused results"
        )
        _require(
            calls == [("rainfall", first), ("soil", first), ("rainfall", second), ("soil", second)],
            "provider call order differs",
        )
        _require(calls[0][1] is first and calls[2][1] is second, "request identity lost")
    finally:
        await runtime.stop_async()
    _require(runtime.state is LifecycleState.STOPPED, "managed shutdown failed")
    _require(
        runtime.component_manager.get("demo-briefing").lifecycle_state is LifecycleState.STOPPED,
        "agent shutdown failed",
    )
    return {
        "managed_success": True,
        "injected_failure": True,
        "cause_and_retention": True,
        "same_composition_recovery": True,
        "managed_shutdown": True,
    }


def _commands(cwd: Path, cases: list[dict[str, object]]) -> dict[str, object]:
    env = dict(
        os.environ,
        PYTHONUTF8="1",
        AGRIFLOW_APP_NAME="agriflow",
        AGRIFLOW_ENVIRONMENT="verification",
        AGRIFLOW_LOG_LEVEL="WARNING",
    )
    module = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", "-m", "apps.agriflow.dry_spell"],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=30,
    )
    _require(
        module.returncode == 0 and module.stderr == "" and module.stdout == _EXPECTED + "\n",
        "installed module output differs",
    )
    bridges: list[dict[str, object]] = []
    alternate = (
        "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
        "Site: Fictional alternate plot, Sri Lanka\n"
        "Rainfall (fictional, last 3 days): 12.5 mm\n"
        "Soil moisture (fictional): 42.0%\n"
        "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
        "This is a reference demonstration, not a forecast or farming recommendation."
    )
    for arguments, expected in (
        ([], _EXPECTED),
        (["--scenario", "default"], _EXPECTED),
        (["--scenario", "alternate"], alternate),
    ):
        bridge = subprocess.run(  # noqa: S603 - application-owned fixed arrays, no shell
            [sys.executable, "-I", "-m", "apps.agriflow.browser_demo", *arguments],
            cwd=cwd,
            capture_output=True,
            env=dict(env, PYTHONIOENCODING="ascii"),
            timeout=30,
        )
        document = {
            "schema_version": 1,
            "status": "success",
            "workflow": "agriflow.dry_spell",
            "execution": "python",
            "data_mode": "synthetic",
            "briefing": expected,
        }
        raw = (json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n").encode(
            "utf-8"
        )
        _require(
            bridge.returncode == 0 and bridge.stderr == b"" and bridge.stdout == raw,
            "installed JSON bridge differs",
        )
        bridges.append({"args": arguments, "exit": bridge.returncode, "bytes": len(raw)})
    historical = subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "apps.agriflow.historical_demo",
            "--workflow",
            "agriflow.historical_rainfall",
        ],
        cwd=cwd,
        capture_output=True,
        env=dict(env, PYTHONIOENCODING="ascii"),
        timeout=30,
    )
    _require(historical.returncode == 0 and historical.stderr == b"", "historical bridge failed")
    _require(
        historical.stdout.endswith(b"\n") and len(historical.stdout) <= 16_384,
        "historical document framing differs",
    )
    history = json.loads(historical.stdout.decode("utf-8"))
    _require(
        history["execution"] == "langgraph"
        and history["data_mode"] == "historical"
        and history["status"] == "success",
        "historical engine/status differs",
    )
    observation = history["report"]
    _require(
        observation["station"] == "CEM00043466"
        and observation["station_name"] == "COLOMBO"
        and observation["coverage"] == 7
        and observation["total_tenths_mm"] == 1141
        and observation["total_mm"] == 114.1,
        "historical answer differs",
    )
    _require(
        observation["days"]
        == [
            {"date": f"2020-01-{i:02}", "tenths_mm": v, "mm": v / 10}
            for i, v in enumerate([0, 0, 1123, 0, 18, 0, 0], 1)
        ],
        "historical dated values differ",
    )
    from importlib.resources import files

    resource = files("apps.agriflow").joinpath("data/colombo.csv").read_bytes()
    _require(
        hashlib.sha256(resource).hexdigest()
        == "0c25d7996e4315ac2ebb506b15151a91bdf9c9c0744fa6d13f893850aebe689e",
        "installed fixture hash differs",
    )
    questions: list[dict[str, object]] = []
    for case in cases:
        response = subprocess.run(
            [sys.executable, "-I", "-m", "apps.agriflow.question_demo"],
            input=(json.dumps({"question": case["question"]}, ensure_ascii=False) + "\n").encode(),
            cwd=cwd,
            capture_output=True,
            env=dict(env, PYTHONIOENCODING="ascii"),
            timeout=30,
        )
        _require(response.returncode == 0 and response.stderr == b"", "installed question failed")
        _require(
            response.stdout.endswith(b"\n") and len(response.stdout) <= 16_384,
            "installed question framing differs",
        )
        answer = json.loads(response.stdout.decode("utf-8"))
        decision = answer["decision"]
        _require(
            answer["schema_version"] == 1
            and decision["outcome"] == case["outcome"]
            and decision["workflow_id"] == case["workflow_id"]
            and bool(decision["reason"]),
            "installed decision differs from frozen matrix",
        )
        if case["workflow_id"] == "agriflow.historical_rainfall":
            _require(answer["result"] == history, "question changed historical report")
        elif case["workflow_id"] in ("agriflow.dry_spell", "agriflow.dry_spell.alternate"):
            expected_briefing = (
                alternate if case["workflow_id"] == "agriflow.dry_spell.alternate" else _EXPECTED
            )
            _require(
                answer["result"] == {"briefing": expected_briefing},
                "question changed fictional result",
            )
        else:
            _require(answer["result"] is None, "non-executable decision returned a result")
        questions.append(
            {"question": case["question"], "decision": decision, "bytes": len(response.stdout)}
        )
    results = asyncio.run(_cli(cwd, env))
    return {
        "module_exit": module.returncode,
        "output": module.stdout,
        "cli": results,
        "bridges": bridges,
        "historical": history,
        "questions": questions,
    }


async def _cli(cwd: Path, env: dict[str, str]) -> list[dict[str, object]]:
    """Run the known installed launcher without a shell, settling every child."""
    cli = Path(sys.executable).parent / ("agriflow.exe" if os.name == "nt" else "agriflow")
    _require(cli.is_file(), "installed CLI launcher missing")
    results: list[dict[str, object]] = []
    for args in ([], ["health"], ["--help"], ["unknown-command"]):
        process = await asyncio.create_subprocess_exec(
            str(cli),
            *args,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)
        except BaseException:
            if process.returncode is None:
                process.kill()
            await process.wait()
            raise
        expected_exit = 2 if args == ["unknown-command"] else 0
        _require(process.returncode == expected_exit, "CLI exit differs")
        if expected_exit == 0:
            _require(
                stderr == b"" and "health" in stdout.decode("utf-8").lower(), "CLI output differs"
            )
        else:
            _require(
                "unknown-command" in (stdout + stderr).decode("utf-8"),
                "invalid-command diagnostic missing",
            )
        results.append({"args": args, "exit": process.returncode})
    return results


def main() -> None:
    """Check fresh artifacts and installed execution, writing only an external report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    source = args.source_root.resolve()
    artifacts = args.artifacts.resolve()
    report_path = args.report.resolve()
    _require(not artifacts.is_relative_to(source), "artifacts must be outside checkout")
    _require(not report_path.is_relative_to(source), "report must be outside checkout")
    report: dict[str, object] = {"python": sys.version, "executable": sys.executable}
    report.update(_installation(source))
    report.update(_archives(source, artifacts))
    with zipfile.ZipFile(next(artifacts.glob("*.whl"))) as archive:
        for name in archive.namelist():
            if (name.endswith(".py") or name.startswith("apps/agriflow/data/")) and name.startswith(
                ("agentos/", "apps/")
            ):
                installed = Path(sysconfig.get_path("purelib")) / name
                _require(
                    installed.read_bytes() == archive.read(name),
                    "installed bytes differ from wheel",
                )
    report.update(asyncio.run(_exercise()))
    with tempfile.TemporaryDirectory(
        prefix="agentos-installed-", dir=report_path.parent
    ) as directory:
        report.update(
            _commands(
                Path(directory),
                json.loads(
                    (source / "tests/fixtures/workflow_questions.json").read_text(encoding="utf-8")
                ),
            )
        )
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
