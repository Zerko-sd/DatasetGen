"""
Docker Runner — low-level Docker SDK wrapper.

Creates isolated containers to execute code safely with:
- No network access
- Memory and CPU limits
- Automatic cleanup
"""

import logging
import tarfile
import io
from dataclasses import dataclass, field
from pathlib import Path

import docker
from docker.errors import BuildError, ContainerError, ImageNotFound, APIError

from datasetgen.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of executing code in the sandbox."""

    passed: bool
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    error: str | None = None


class DockerRunner:
    """Manages Docker containers for sandboxed code execution."""

    def __init__(
        self,
        image: str | None = None,
        timeout: int | None = None,
        memory_limit: str | None = None,
        cpu_limit: float | None = None,
    ) -> None:
        self.image = image or settings.sandbox_image
        self.timeout = timeout or settings.sandbox_timeout
        self.memory_limit = memory_limit or settings.sandbox_memory_limit
        self.cpu_limit = cpu_limit or settings.sandbox_cpu_limit

        try:
            self._docker = docker.from_env()
            self._docker.ping()
            logger.info("Docker client connected")
        except docker.errors.DockerException as exc:
            logger.error("Failed to connect to Docker: %s", exc)
            raise

    def build_sandbox_image(self, dockerfile_path: str | None = None) -> None:
        """Build the sandbox image from the Dockerfile.

        Args:
            dockerfile_path: Path to the Dockerfile directory.
                             Defaults to the project root.
        """
        build_path = dockerfile_path or str(settings.base_dir)

        logger.info("Building sandbox image: %s", self.image)
        try:
            self._docker.images.build(
                path=build_path,
                dockerfile="Dockerfile.sandbox",
                tag=self.image,
                rm=True,
            )
            logger.info("Sandbox image built successfully: %s", self.image)
        except BuildError as exc:
            logger.error("Failed to build sandbox image: %s", exc)
            raise

    def ensure_image(self) -> None:
        """Ensure the sandbox image exists, building it if necessary."""
        try:
            self._docker.images.get(self.image)
            logger.debug("Sandbox image exists: %s", self.image)
        except ImageNotFound:
            logger.info("Sandbox image not found, building...")
            self.build_sandbox_image()

    def run_in_sandbox(
        self,
        files: dict[str, str],
        command: str | None = None,
    ) -> ExecutionResult:
        """Execute code inside a sandboxed Docker container.

        Args:
            files: Mapping of {filepath: content} to write into the container.
                   Paths are relative to /workspace (e.g., 'src/main.py').
            command: Shell command to run. Defaults to pytest.

        Returns:
            ExecutionResult with stdout, stderr, exit_code, and pass/fail.
        """
        import time

        self.ensure_image()

        cmd = command or "python -m pytest -v --tb=short"

        container = None
        start_time = time.monotonic()

        try:
            # Create container (not started yet)
            container = self._docker.containers.create(
                image=self.image,
                command=f"sh -c '{cmd}'",
                working_dir="/workspace",
                network_mode="none",  # No network access
                mem_limit=self.memory_limit,
                nano_cpus=int(self.cpu_limit * 1e9),
                detach=True,
            )

            # Copy files into the container
            self._copy_files_to_container(container, files)

            # Start and wait
            container.start()
            result = container.wait(timeout=self.timeout)
            exit_code = result.get("StatusCode", -1)

            # Capture output
            stdout = container.logs(stdout=True, stderr=False).decode("utf-8", errors="replace")
            stderr = container.logs(stdout=False, stderr=True).decode("utf-8", errors="replace")

            elapsed = time.monotonic() - start_time

            logger.info(
                "Sandbox execution complete: exit_code=%d duration=%.1fs",
                exit_code, elapsed,
            )

            return ExecutionResult(
                passed=(exit_code == 0),
                exit_code=exit_code,
                stdout=stdout,
                stderr=stderr,
                duration_seconds=round(elapsed, 2),
            )

        except ContainerError as exc:
            elapsed = time.monotonic() - start_time
            logger.error("Container error: %s", exc)
            return ExecutionResult(
                passed=False,
                exit_code=exc.exit_status,
                stdout="",
                stderr=str(exc),
                duration_seconds=round(elapsed, 2),
                error=str(exc),
            )
        except APIError as exc:
            elapsed = time.monotonic() - start_time
            logger.error("Docker API error: %s", exc)
            return ExecutionResult(
                passed=False,
                exit_code=-1,
                stdout="",
                stderr=str(exc),
                duration_seconds=round(elapsed, 2),
                error=f"Docker API error: {exc}",
            )
        except Exception as exc:
            elapsed = time.monotonic() - start_time
            logger.error("Unexpected sandbox error: %s", exc)
            return ExecutionResult(
                passed=False,
                exit_code=-1,
                stdout="",
                stderr=str(exc),
                duration_seconds=round(elapsed, 2),
                error=f"Unexpected error: {exc}",
            )
        finally:
            # Always clean up the container
            if container:
                try:
                    container.remove(force=True)
                    logger.debug("Container cleaned up")
                except Exception:
                    pass

    @staticmethod
    def _copy_files_to_container(container, files: dict[str, str]) -> None:
        """Copy files into a container using a tar archive.

        Args:
            container: Docker container object.
            files: Mapping of {relative_path: content}.
        """
        tar_buffer = io.BytesIO()
        with tarfile.open(fileobj=tar_buffer, mode="w") as tar:
            for filepath, content in files.items():
                data = content.encode("utf-8")
                info = tarfile.TarInfo(name=filepath)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))

        tar_buffer.seek(0)
        container.put_archive("/workspace", tar_buffer)
