"""
Core functionality for the MCP Project Orchestrator.

This module provides the core server and configuration components.
"""

from .base import BaseComponent, BaseManager, BaseOrchestrator, BaseTemplate
from .config import MCPConfig
from .exceptions import ErrorCode, MCPException
from .fastmcp import FastMCPServer
from .logging import setup_logging
from .managers import BaseResourceManager

# Provide Config as an alias for backward compatibility
Config = MCPConfig

__all__ = [
    "FastMCPServer",
    "MCPConfig",
    "Config",  # Alias for backward compatibility
    "setup_logging",
    "MCPException",
    "ErrorCode",
    "BaseComponent",
    "BaseTemplate", 
    "BaseManager",
    "BaseOrchestrator",
    "BaseResourceManager",
] 