#!/usr/bin/env python3
"""Run the published fix-it regression inventory against an independent candidate.

This adapter only invokes existing public graders. It does not build the compiler,
change tests, or interpret a failed process as an expected language rejection.
Each individual grader owns those comparison rules.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--dotnet", required=True, type=Path)
    parser.add_argument("--suite", required=True,
                        choices=("focused", "later", "layouts", "model-syntax"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    public = Path(__file__).resolve().parents[2]
    candidate = args.candidate.resolve()
    dotnet = args.dotnet.resolve()
    inventory = json.loads(Path(__file__).with_name("regressions.json").read_text())
    substitutions = {
        "public": str(public),
        "candidate": str(candidate),
        "dotnet": str(dotnet),
        "python": sys.executable,
    }
    commands = []
    for template in inventory[args.suite]:
        commands.append([part.format_map(substitutions) for part in template])
    if args.plan:
        print(json.dumps(commands, indent=2))
        return 0
    if args.output is None:
        parser.error("--output is required unless --plan is selected")
    output = args.output.resolve()
    # Refuse to overwrite prior evidence, even when a previous run was interrupted.
    output.mkdir(parents=True, exist_ok=False)
    environment = os.environ.copy()
    environment["DOTNET"] = str(dotnet)
    environment["DOTNET_ROOT"] = str(dotnet.parent)
    environment["LYRIC_CANDIDATE_ROOT"] = str(candidate)
    environment["DOTNET_GENERATE_ASPNET_CERTIFICATE"] = "false"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    receipt = {"suite": args.suite, "candidate": str(candidate),
               "complete": False, "checks": []}
    receipt_path = output / "results.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    for index, command in enumerate(commands):
        log_path = output / f"{index:03d}.log"
        with log_path.open("w") as log:
            try:
                result = subprocess.run(command, cwd=candidate, env=environment,
                                        stdout=log, stderr=subprocess.STDOUT)
                exit_code = result.returncode
            except OSError as error:
                # A missing tool is setup failure, never a passing negative case.
                log.write(f"Invocation failed: {error}\n")
                exit_code = 127
        receipt["checks"].append({"command": command, "exit_code": exit_code,
                                  "log": str(log_path)})
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        print(f"{index + 1}/{len(commands)} exit={exit_code} {command[1]}",
              flush=True)
    receipt["complete"] = True
    receipt["passed"] = all(check["exit_code"] == 0 for check in receipt["checks"])
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
