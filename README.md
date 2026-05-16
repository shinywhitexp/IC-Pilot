# IC-Pilot

> AI-assisted IC design automation agent — EDA flow orchestration and RTL generation.

```
  ┌─────────────────────────────────────────────────────────────────┐
  │                         IC-Pilot                                │
  ├─────────────────────────────────────────────────────────────────┤
  │                                                                 │
  │   ┌──────────┐    ┌──────────────┐    ┌────────────────────┐   │
  │   │  Design   │───▶│  IC-Pilot    │───▶│  EDA Toolchain     │   │
  │   │  Spec     │    │              │    │                    │   │
  │   │  (YAML)   │    │ ┌──────────┐ │    │  Lint ──┐         │   │
  │   └──────────┘    │ │ RTL      │ │    │  Synth ─┤         │   │
  │                   │ │ Assistant│ │    │  Sim  ──┤         │   │
  │   ┌──────────┐    │ └──────────┘ │    │  Formal─┘         │   │
  │   │  Config   │───▶│              │───▶│                    │   │
  │   │  (YAML)   │    │ ┌──────────┐ │    │  Reports + Logs   │   │
  │   └──────────┘    │ │ EDA      │ │    └────────────────────┘   │
  │                   │ │Orchestr. │ │                              │
  │                   │ └──────────┘ │                              │
  │                   └──────────────┘                              │
  └─────────────────────────────────────────────────────────────────┘
```

## Overview

IC-Pilot automates digital IC design workflows by providing:

- **EDA Flow Orchestration** — Define and execute multi-stage EDA pipelines
  (Lint → Synthesis → Simulation → Formal) via declarative YAML configs.
- **RTL Code Generation** — AI-assisted SystemVerilog module and testbench
  generation from structured specifications.
- **Structured Logging** — JSON-formatted logs with stage tracking for
  CI/CD integration.

## Quick Start

```bash
# Clone
git clone git@github.com:shinywhitexp/IC-Pilot.git
cd IC-Pilot

# Install dependencies
pip install -r requirements.txt

# Validate configuration
python main.py validate

# Generate an RTL module
python main.py generate --name sync_fifo --width 8 --output rtl/

# Run an EDA flow
python main.py run --tool vcs --script scripts/sim.tcl --work ./work
```

## Project Structure

```
IC-Pilot/
├── main.py                  # CLI entry point (Click + Rich)
├── config.yaml              # EDA tools & agent configuration
├── requirements.txt         # Python dependencies
├── ic_pilot/                # Core package
│   ├── __init__.py
│   ├── eda_orchestrator.py  # EDA flow pipeline manager
│   └── rtl_assistant.py     # RTL module/testbench generator
├── config/                  # Configuration management
│   ├── __init__.py
│   └── settings.py          # YAML → dataclass loader
├── utils/                   # Utilities
│   ├── __init__.py
│   └── logger.py            # JSON structured logger
└── tests/                   # Unit tests
    ├── __init__.py
    └── test_core.py         # Core logic tests (10 test cases)
```

## Tech Stack

| Module | Technology |
|--------|-----------|
| CLI Framework | Click + Rich |
| Config Management | PyYAML + Python dataclass |
| LLM Integration | OpenAI API |
| EDA Tools | Synopsys DC, VCS, SpyGlass, Formality |
| RTL Target | SystemVerilog (IEEE 1800) |
| Testing | pytest + pytest-cov |
| Logging | JSON structured (stdout + file) |

## Core Modules

### 1. EDA Orchestrator (`ic_pilot/eda_orchestrator.py`)

```python
from ic_pilot import EDAOrchestrator
from ic_pilot.eda_orchestrator import FlowConfig, FlowStage

orch = EDAOrchestrator(work_dir="./work")
configs = [
    FlowConfig(stage=FlowStage.LINT, tool="spyglass",
               tcl_script="scripts/lint.tcl"),
    FlowConfig(stage=FlowStage.SYNTHESIS, tool="dc_shell",
               tcl_script="scripts/synth.tcl"),
]
results = orch.run_flow(configs)
print(orch.generate_report())
```

- **Data Flow:** YAML config → FlowConfig dataclass → subprocess command → FlowResult
- **Key Design:** Sequential pipeline with fail-fast semantics
- **Portability:** Tool-agnostic — works with any CLI-based EDA tool

### 2. RTL Assistant (`ic_pilot/rtl_assistant.py`)

```python
from ic_pilot import RTLAssistant
from ic_pilot.rtl_assistant import ModuleSpec, PortDef

spec = ModuleSpec(
    name="alu",
    ports=[PortDef(name="a", direction="input", width=32),
           PortDef(name="b", direction="input", width=32),
           PortDef(name="result", direction="output", width=32)],
)
code = RTLAssistant().generate_module(spec)
```

- **Data Flow:** ModuleSpec → validation → SystemVerilog template → source file
- **Key Design:** Structured spec with validation before codegen
- **Output:** Syntactically valid SystemVerilog modules with port declarations

## License

MIT
