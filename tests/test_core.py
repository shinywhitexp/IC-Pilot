"""
Core unit tests for IC-Pilot.

Tests cover:
- RTLAssistant: module generation, testbench generation, spec validation
- EDAOrchestrator: flow config building, report generation
- PilotConfig: YAML loading and deserialization
"""

import tempfile
from pathlib import Path
import pytest

from ic_pilot.rtl_assistant import RTLAssistant, ModuleSpec, PortDef
from ic_pilot.eda_orchestrator import EDAOrchestrator, FlowConfig, FlowStage
from config.settings import load_config, PilotConfig, EDAToolsConfig


# ── RTLAssistant Tests ──────────────────────────────────────

class TestRTLAssistant:
    """Tests for RTL code generation and template management."""

    @pytest.fixture
    def assistant(self):
        return RTLAssistant()

    @pytest.fixture
    def fifo_spec(self):
        return ModuleSpec(
            name="sync_fifo",
            description="Synchronous FIFO buffer",
            ports=[
                PortDef(name="clk", direction="input"),
                PortDef(name="rst_n", direction="input"),
                PortDef(name="wr_en", direction="input"),
                PortDef(name="rd_en", direction="input"),
                PortDef(name="data_in", direction="input", width=8),
                PortDef(name="data_out", direction="output", width=8),
                PortDef(name="empty", direction="output"),
                PortDef(name="full", direction="output"),
            ],
            parameters={"DEPTH": "16", "WIDTH": "8"},
        )

    def test_generate_module_structure(self, assistant, fifo_spec):
        """Module generation produces valid SystemVerilog with correct keywords."""
        code = assistant.generate_module(fifo_spec)

        assert "module sync_fifo" in code
        assert "endmodule" in code
        assert "input" in code
        assert "output" in code
        assert "parameter DEPTH=16" in code

    def test_generate_testbench_has_dut(self, assistant, fifo_spec):
        """Testbench properly instantiates the DUT."""
        tb = assistant.generate_testbench(fifo_spec)

        assert "module tb_sync_fifo" in tb
        assert "sync_fifo dut" in tb
        assert "$finish" in tb

    def test_spec_validation_detects_errors(self, assistant):
        """Invalid specs should be caught by validation."""
        bad_spec = ModuleSpec(name="123bad", ports=[
            PortDef(name="clk", direction="input"),
            PortDef(name="clk", direction="output"),  # duplicate
        ])
        errors = bad_spec.validate()
        assert len(errors) >= 2  # invalid name + duplicate port

    def test_spec_validation_empty_name(self):
        """Empty module name should fail validation."""
        bad_spec = ModuleSpec(name="")
        errors = bad_spec.validate()
        assert len(errors) > 0

    def test_generate_module_invalid_spec_raises(self, assistant):
        """Generating from invalid spec should raise ValueError."""
        bad_spec = ModuleSpec(name="")
        with pytest.raises(ValueError):
            assistant.generate_module(bad_spec)


# ── EDAOrchestrator Tests ───────────────────────────────────

class TestEDAOrchestrator:
    """Tests for EDA flow orchestration."""

    def test_flow_config_build_command(self, tmp_path):
        """FlowConfig should build correct command list."""
        tcl = tmp_path / "test.tcl"
        tcl.write_text("")
        cfg = FlowConfig(
            stage=FlowStage.SYNTHESIS,
            tool="dc_shell",
            tcl_script=tcl,
            options="-64bit",
        )
        cmd = cfg.build_command()
        assert cmd[0] == "dc_shell"
        assert "-64bit" in cmd
        assert "-f" in cmd
        assert str(tcl) in cmd

    def test_orchestrator_creates_work_dir(self, tmp_path):
        """Orchestrator should create work directory if missing."""
        work = tmp_path / "work"
        orch = EDAOrchestrator(work_dir=work)
        assert work.exists()

    def test_orchestrator_failed_tool(self, tmp_path):
        """Non-existent tool should produce failure result."""
        orch = EDAOrchestrator(work_dir=tmp_path)
        tcl = tmp_path / "dummy.tcl"
        tcl.write_text("")
        cfg = FlowConfig(
            stage=FlowStage.LINT,
            tool="nonexistent_tool_xyz",
            tcl_script=tcl,
        )
        results = orch.run_flow([cfg])
        assert len(results) == 1
        assert not results[0].success
        assert results[0].exit_code == -2

    def test_generate_report(self, tmp_path):
        """Report should list all stages with PASS/FAIL."""
        orch = EDAOrchestrator(work_dir=tmp_path)
        tcl = tmp_path / "dummy.tcl"
        tcl.write_text("")
        cfg = FlowConfig(
            stage=FlowStage.SYNTHESIS,
            tool="nonexistent_tool_xyz",
            tcl_script=tcl,
        )
        orch.run_flow([cfg])
        report = orch.generate_report()
        assert "FAIL" in report
        assert "EDA FLOW REPORT" in report


# ── Config Tests ────────────────────────────────────────────

class TestConfig:
    """Tests for YAML configuration loading."""

    def test_load_config_structure(self, tmp_path):
        """Config loading should produce correct PilotConfig structure."""
        yaml_content = """project:
  name: IC-Pilot
  version: 0.1.0
eda_tools:
  synthesis:
    tool: dc_shell
    tcl_template: ./templates/synth.tcl
  simulation:
    tool: vcs
  lint:
    tool: spyglass
  formal:
    tool: formality
agent:
  llm_provider: openai
  model: gpt-4
logging:
  level: INFO
"""
        config_path = tmp_path / "config.yaml"
        config_path.write_text(yaml_content)

        cfg = load_config(str(config_path))
        assert cfg.name == "IC-Pilot"
        assert cfg.eda_tools.synthesis.tool == "dc_shell"
        assert cfg.agent.model == "gpt-4"

    def test_config_defaults(self):
        """Default PilotConfig should have sensible values."""
        cfg = PilotConfig()
        assert cfg.name == "IC-Pilot"
        assert cfg.version == "0.1.0"
        assert cfg.agent.temperature == 0.3
