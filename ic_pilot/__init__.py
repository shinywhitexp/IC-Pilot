"""
IC-Pilot: AI-powered IC design automation agent.

Provides EDA script orchestration and RTL generation assistance
for digital IC design workflows.
"""

__version__ = "0.1.0"
__author__ = "shinywhitexp"

from ic_pilot.eda_orchestrator import EDAOrchestrator
from ic_pilot.rtl_assistant import RTLAssistant

__all__ = ["EDAOrchestrator", "RTLAssistant"]
