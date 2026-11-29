"""
Executor — high-level orchestrator for sandbox execution.

Takes solution files + test files from agent outputs and runs them
in the Docker sandbox, returning structured results.
"""

import logging
from typing import Any

from datasetgen.sandbox.docker_runner import DockerRunner, ExecutionResult

logger = logging.getLogger(__name__)


class Executor:
    """Orchestrates code execution in the Docker sandbox.

    Takes raw agent outputs (solution dict, tests dict) and assembles
    them into a file layout that can be executed inside the container.
    """

    def __init__(self, runner: DockerRunner | None = None) -> None:
        """
        Args:
            runner: DockerRunner instance. Creates one if not provided.
        """
        self.runner = runner or DockerRunner()

    def execute(
        self,
        solution: dict[str, Any],
        tests: dict[str, Any],
        task: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        """Run solution + tests in the sandbox.

        Args:
            solution: Output from SolutionGeneratorAgent.
                      Must have 'files' key: list of {filename, content}.
            tests: Output from TestGeneratorAgent.
                   Must have 'test_files' key: list of {filename, content}.
                   Optional 'test_command' key for custom pytest invocation.
            task: Optional task data (for provided files like __init__.py).

        Returns:
            ExecutionResult with pass/fail, stdout, stderr, exit code.
        """
        # Assemble all files into a flat dict
        files: dict[str, str] = {}

        # Add any provided files from the task (e.g. starter/buggy code, configs)
        if task and "provided_files" in task:
            for pf in task["provided_files"]:
                files[pf["filename"]] = pf["content"]

        # Add solution files (these override provided files — that's the fix)
        for sf in solution.get("files", []):
            files[sf["filename"]] = sf["content"]

        # Add test files
        for tf in tests.get("test_files", []):
            files[tf["filename"]] = tf["content"]

        # Ensure __init__.py files exist for all directories
        self._ensure_init_files(files)

        # Determine the test command
        command = tests.get("test_command", "python -m pytest -v --tb=short")

        logger.info(
            "Executing in sandbox: %d files, command=%r",
            len(files), command,
        )

        return self.runner.run_in_sandbox(files=files, command=command)

    @staticmethod
    def _ensure_init_files(files: dict[str, str]) -> None:
        """Ensure every directory in the file paths has an __init__.py.

        This prevents ModuleNotFoundError when pytest tries to import
        test files that reference solution modules.
        """
        dirs_seen: set[str] = set()

        for filepath in list(files.keys()):
            parts = filepath.replace("\\", "/").split("/")
            # Walk through all parent directories
            for i in range(1, len(parts)):
                dir_path = "/".join(parts[:i])
                if dir_path not in dirs_seen:
                    dirs_seen.add(dir_path)
                    init_path = f"{dir_path}/__init__.py"
                    if init_path not in files:
                        files[init_path] = ""
