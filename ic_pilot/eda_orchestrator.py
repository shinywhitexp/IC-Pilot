"""
EDA Flow Orchestrator — manages and automates EDA tool workflows.

Handles synthesis, simulation, lint, and formal verification flows
by generating and executing tool-specific TCL scripts.
"""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from enum import Enum


class FlowStage(str, Enum):
    """EDA flow pipeline stages."""
    LINT = "lint"
    ELABORATE = "elaborate"
    SYNTHESIS = "synthesis"
    SIMULATION = "simulation"
    FORMAL = "formal"
    TIMING = "timing"


@dataclass
class FlowConfig:
    """Configuration for a single EDA flow stage.

    Attributes:
        stage: The pipeline stage identifier.
        tool: EDA tool command (e.g., 'dc_shell', 'vcs').
        tcl_script: Path to TCL script for this stage.
        options: Additional tool command-line options.
        timeout: Max execution time in seconds.
    """
    stage: FlowStage
    tool: str
    tcl_script: Path
    options: str = ""
    timeout: int = 3600

    def build_command(self) -> list[str]:
        """Build the full CLI command for this flow stage.

        Returns:
            List of command tokens ready for subprocess.
        """
        cmd = [self.tool]
        if self.options:
            cmd.extend(self.options.split())
        cmd.extend(["-f", str(self.tcl_script)])
        return cmd


@dataclass
class FlowResult:
    """Result of executing a single flow stage.

    Attributes:
        stage: Which stage was run.
        exit_code: Process exit code (0 = success).
        stdout: Captured standard output.
        stderr: Captured standard error.
        log_file: Path to generated log file.
    """
    stage: FlowStage
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    log_file: Optional[Path] = None

    @property
    def success(self) -> bool:
        """True if stage completed without errors."""
        return self.exit_code == 0


class EDAOrchestrator:
    """Orchestrates multi-stage EDA design flows.

    Manages the sequential execution of EDA pipeline stages:
    Lint → Elaborate → Synthesis → Simulation → Formal → Timing.

    Usage:
        orch = EDAOrchestrator(work_dir=Path("./work"))
        configs = [
            FlowConfig(stage=FlowStage.LINT, tool="spyglass",
                        tcl_script=Path("scripts/lint.tcl")),
            FlowConfig(stage=FlowStage.SYNTHESIS, tool="dc_shell",
                        tcl_script=Path("scripts/synth.tcl")),
        ]
        results = orch.run_flow(configs)
        for r in results:
            print(f"{r.stage.value}: {'PASS' if r.success else 'FAIL'}")
    """

    def __init__(self, work_dir: Path):
        """Initialize orchestrator with working directory.

        Args:
            work_dir: Root directory for flow execution and outputs.
        """
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._results: list[FlowResult] = []

    def run_flow(self, configs: list[FlowConfig]) -> list[FlowResult]:
        """Execute a sequence of flow stages in order.

        Stops on first failure unless configured otherwise.

        Args:
            configs: Ordered list of stage configs to execute.

        Returns:
            List of FlowResult, one per executed stage.
        """
        self._results = []
        for cfg in configs:
            result = self._run_stage(cfg)
            self._results.append(result)
            if not result.success:
                break
        return self._results

    def _run_stage(self, cfg: FlowConfig) -> FlowResult:
        """Execute a single flow stage via subprocess.

        Args:
            cfg: Stage configuration with tool and script path.

        Returns:
            FlowResult with exit code and captured output.
        """
        cmd = cfg.build_command()
        log_path = self.work_dir / f"{cfg.stage.value}.log"

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(self.work_dir),
                capture_output=True,
                text=True,
                timeout=cfg.timeout,
            )
            log_path.write_text(
                f"CMD: {' '.join(cmd)}\n\nSTDOUT:\n{proc.stdout}\n\nSTDERR:\n{proc.stderr}",
                encoding="utf-8",
            )
            return FlowResult(
                stage=cfg.stage,
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                log_file=log_path,
            )
        except subprocess.TimeoutExpired:
            return FlowResult(
                stage=cfg.stage,
                exit_code=-1,
                stderr=f"Timeout after {cfg.timeout}s",
                log_file=log_path,
            )
        except FileNotFoundError:
            return FlowResult(
                stage=cfg.stage,
                exit_code=-2,
                stderr=f"Tool not found: {cfg.tool}",
            )

    def generate_report(self) -> str:
        """Generate a human-readable flow execution report.

        Returns:
            Multi-line string summarizing all stage results.
        """
        lines = ["=" * 50, "EDA FLOW REPORT", "=" * 50]
        for r in self._results:
            status = "PASS" if r.success else "FAIL"
            lines.append(f"  [{status}] {r.stage.value}")
            if r.log_file:
                lines.append(f"         log: {r.log_file}")
        lines.append("=" * 50)
        return "\n".join(lines)

    @property
    def all_passed(self) -> bool:
        """True if all executed stages passed."""
        return all(r.success for r in self._results)
