"""
IC-Pilot CLI — AI-assisted IC design automation entry point.

Provides commands for:
- EDA flow orchestration (synthesis, simulation, lint)
- RTL module generation from specifications
- Configuration management

Usage:
    python main.py orchestrate --flow synth.yaml
    python main.py generate --spec fifo.yaml --output rtl/
    python main.py config validate
"""

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from ic_pilot import __version__, EDAOrchestrator, RTLAssistant
from ic_pilot.eda_orchestrator import FlowConfig, FlowStage
from config.settings import load_config

console = Console()


@click.group()
@click.version_option(version=__version__)
def cli():
    """IC-Pilot: AI-assisted IC design automation agent.

    Orchestrate EDA tool flows, generate RTL code, and manage
    design configurations from the command line.
    """


@cli.command()
@click.option(
    "--config", "-c",
    default="config.yaml",
    help="Path to configuration file",
    type=click.Path(exists=True),
)
def validate(config):
    """Validate config.yaml and display settings."""
    cfg = load_config(config)

    table = Table(title="IC-Pilot Configuration")
    table.add_column("Section", style="cyan")
    table.add_column("Key", style="green")
    table.add_column("Value")

    table.add_row("Project", "Name", cfg.name)
    table.add_row("Project", "Version", cfg.version)
    table.add_row("Agent", "Provider", cfg.agent.llm_provider)
    table.add_row("Agent", "Model", cfg.agent.model)
    table.add_row("Agent", "Temperature", str(cfg.agent.temperature))
    table.add_row("EDA", "Synthesis", cfg.eda_tools.synthesis.tool)
    table.add_row("EDA", "Simulation", cfg.eda_tools.simulation.tool)
    table.add_row("EDA", "Lint", cfg.eda_tools.lint.tool)
    table.add_row("Logging", "Level", cfg.logging.level)

    console.print(table)
    console.print("[green]✓[/] Configuration valid")


@cli.command()
@click.option("--name", "-n", required=True, help="Module name")
@click.option("--width", "-w", default=8, help="Data width in bits")
@click.option("--output", "-o", default="rtl/", help="Output directory")
def generate(name, width, output):
    """Generate RTL module skeleton from template."""
    from ic_pilot.rtl_assistant import PortDef, ModuleSpec

    spec = ModuleSpec(
        name=name,
        description=f"Auto-generated {name} module",
        ports=[
            PortDef(name="clk", direction="input"),
            PortDef(name="rst_n", direction="input"),
            PortDef(name="data_in", direction="input", width=width),
            PortDef(name="data_out", direction="output", width=width),
        ],
    )

    assistant = RTLAssistant()
    code = assistant.generate_module(spec)

    out_dir = Path(output)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{name}.sv"
    out_file.write_text(code, encoding="utf-8")

    console.print(f"[green]✓[/] Generated {out_file}")
    console.print(f"    Ports: {len(spec.ports)} | Lines: {len(code.splitlines())}")


@cli.command()
@click.option("--tool", "-t", required=True, help="EDA tool (dc_shell/vcs/spyglass)")
@click.option("--script", "-s", required=True, help="Path to TCL script")
@click.option("--work", "-w", default="./work", help="Working directory")
def run(tool, script, work):
    """Execute a single EDA tool flow stage."""
    orch = EDAOrchestrator(work_dir=Path(work))

    cfg = FlowConfig(
        stage=FlowStage.SYNTHESIS,
        tool=tool,
        tcl_script=Path(script),
    )

    console.print(f"[bold]Running {tool} with {script}...[/]")
    results = orch.run_flow([cfg])
    console.print(orch.generate_report())


if __name__ == "__main__":
    cli()
