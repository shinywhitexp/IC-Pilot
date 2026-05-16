"""
Configuration management — YAML loading with dataclass schema.

Loads config.yaml and maps it to strongly-typed dataclass objects
for safe, IDE-friendly access throughout the codebase.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import yaml


@dataclass
class EDAToolConfig:
    """Configuration for a single EDA tool."""
    tool: str = ""
    tcl_template: str = ""
    options: str = ""


@dataclass
class EDAToolsConfig:
    """All EDA tool configurations grouped by function."""
    synthesis: EDAToolConfig = field(default_factory=EDAToolConfig)
    simulation: EDAToolConfig = field(default_factory=EDAToolConfig)
    lint: EDAToolConfig = field(default_factory=EDAToolConfig)
    formal: EDAToolConfig = field(default_factory=EDAToolConfig)

    @classmethod
    def from_dict(cls, data: dict) -> "EDAToolsConfig":
        """Construct from nested dict (e.g., YAML parsed)."""
        return cls(
            synthesis=EDAToolConfig(**data.get("synthesis", {})),
            simulation=EDAToolConfig(**data.get("simulation", {})),
            lint=EDAToolConfig(**data.get("lint", {})),
            formal=EDAToolConfig(**data.get("formal", {})),
        )


@dataclass
class AgentConfig:
    """LLM agent configuration."""
    llm_provider: str = "openai"
    model: str = "gpt-4"
    temperature: float = 0.3
    max_tokens: int = 4096
    context_files: list[str] = field(default_factory=list)


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    format: str = "json"
    file: str = "./logs/ic_pilot.log"


@dataclass
class PilotConfig:
    """Top-level IC-Pilot configuration.

    Attributes:
        name: Project name.
        version: Project version.
        eda_tools: EDA tool configurations.
        agent: LLM agent settings.
        logging: Logging settings.
    """
    name: str = "IC-Pilot"
    version: str = "0.1.0"
    eda_tools: EDAToolsConfig = field(default_factory=EDAToolsConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_dict(cls, data: dict) -> "PilotConfig":
        """Construct PilotConfig from raw dict."""
        return cls(
            name=data.get("project", {}).get("name", "IC-Pilot"),
            version=data.get("project", {}).get("version", "0.1.0"),
            eda_tools=EDAToolsConfig.from_dict(data.get("eda_tools", {})),
            agent=AgentConfig(**data.get("agent", {})),
            logging=LoggingConfig(**data.get("logging", {})),
        )


def load_config(path: str | Path = "config.yaml") -> PilotConfig:
    """Load and parse config.yaml into a PilotConfig dataclass.

    Args:
        path: Path to config.yaml file.

    Returns:
        Validated PilotConfig instance.

    Raises:
        FileNotFoundError: If the config file doesn't exist.
        yaml.YAMLError: If the YAML is malformed.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    return PilotConfig.from_dict(raw)
