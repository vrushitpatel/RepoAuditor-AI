"""State schemas for LangGraph workflows.

This module defines TypedDict schemas for workflows.
All multi-agent workflow states have been removed - keeping only essential types.
"""

from typing import Any, Dict, List, Optional, TypedDict

# Minimal state definitions kept for backward compatibility if needed
# Most workflow logic now uses simpler command routing
