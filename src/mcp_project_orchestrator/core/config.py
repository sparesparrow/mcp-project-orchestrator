"""Configuration management for MCP Project Orchestrator.

This module provides configuration management functionality through Pydantic models,
including settings validation and loading from various sources.
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional, Union

import yaml
from pydantic import BaseModel, Field


class Settings(BaseModel):
    """Settings model for MCP Project Orchestrator."""

    # Server identity
    name: str = Field(default="mcp-project-orchestrator", description="Server name")
    version: str = Field(default="0.1.0", description="Server version")
    description: str = Field(default="", description="Server description")

    # Project paths
    workspace_dir: Path = Field(
        default=Path.cwd(),
        description="Root directory for the workspace"
    )
    templates_dir: Path = Field(
        default=Path("templates"),
        description="Directory containing project templates"
    )
    prompts_dir: Path = Field(
        default=Path("prompts"),
        description="Directory containing prompt templates"
    )
    resources_dir: Path = Field(
        default=Path("resources"),
        description="Directory containing project resources"
    )
    output_dir: Path = Field(
        default=Path("output"),
        description="Directory for generated output"
    )
    mermaid_templates_dir: Optional[Path] = Field(
        default=None,
        description="Directory containing Mermaid diagram templates"
    )
    mermaid_output_dir: Optional[Path] = Field(
        default=None,
        description="Directory for rendered Mermaid diagrams"
    )
    log_file: Optional[Path] = Field(
        default=None,
        description="Optional log file"
    )

    # Server settings
    host: str = Field(
        default="localhost",
        description="Host to bind the server to"
    )
    port: int = Field(
        default=8000,
        description="Port to bind the server to"
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )

    # Component settings
    mermaid_path: Optional[str] = Field(
        default=None,
        description="Path to Mermaid CLI executable"
    )
    template_extensions: Dict[str, str] = Field(
        default={
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".md": "markdown",
            ".yml": "yaml",
            ".yaml": "yaml",
            ".json": "json",
        },
        description="Mapping of file extensions to template types"
    )

    class MCPConfig:
        """Pydantic model configuration."""
        arbitrary_types_allowed = True


class MCPConfig:
    """Configuration manager for MCP Project Orchestrator."""

    # Keys of the nested "paths" section and the settings they set
    _PATH_KEYS = {
        "workspace": "workspace_dir",
        "prompts": "prompts_dir",
        "templates": "templates_dir",
        "resources": "resources_dir",
        "output": "output_dir",
        "mermaid": "mermaid_templates_dir",
        "mermaid_templates": "mermaid_templates_dir",
        "mermaid_output": "mermaid_output_dir",
        "mermaid_cli": "mermaid_path",
    }

    def __init__(
        self,
        config_path: Optional[Union[str, Path]] = None,
        env_prefix: str = "MCP_",
        config_file: Optional[Union[str, Path]] = None,
    ):
        """Initialize configuration manager.

        Args:
            config_path: Optional path to configuration file, read by load_config()
            env_prefix: Prefix for environment variables
            config_file: Optional path to a configuration file that is read
                immediately (without creating any directories)
        """
        if config_path and config_file:
            raise ValueError("Give config_path or config_file, not both")
        path = config_path or config_file
        self.config_path = Path(path) if path else None
        self.env_prefix = env_prefix
        self.settings = Settings()
        if config_file is not None:
            self.settings = Settings(**self._load_config_file(self.config_path))

    def load_config(self) -> None:
        """Load configuration from file and environment variables."""
        if self.config_path and self.config_path.exists():
            config_data = self._load_config_file(self.config_path)
            self.settings = Settings(**config_data)

        # Update with environment variables
        self._update_from_env()

        # Ensure directories exist
        self._create_directories()

    def _load_config_file(self, path: Path) -> Dict[str, Any]:
        """Load configuration from file.

        Args:
            path: Path to configuration file

        Returns:
            Dict[str, Any]: Configuration data
        """
        if path.suffix in [".yml", ".yaml"]:
            with open(path) as f:
                data = yaml.safe_load(f) or {}
        elif path.suffix == ".json":
            with open(path) as f:
                data = json.load(f)
        else:
            raise ValueError(f"Unsupported config file format: {path.suffix}")
        return self._flatten(data)

    @classmethod
    def _flatten(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Accept the nested layout ({"server": {...}, "paths": {...}}) as well as flat settings."""
        data = dict(data)
        server = data.pop("server", None) or {}
        for key in ("host", "port", "debug"):
            if key in server:
                data.setdefault(key, server[key])
        paths = data.pop("paths", None) or {}
        for key, value in paths.items():
            if key in cls._PATH_KEYS:
                data.setdefault(cls._PATH_KEYS[key], value)
        known = set(Settings.model_fields)
        return {k: v for k, v in data.items() if k in known}

    def _update_from_env(self) -> None:
        """Update settings from environment variables."""
        # This will be handled by Pydantic's env var support
        pass

    def _create_directories(self) -> None:
        """Create required directories if they don't exist."""
        directories = [
            self.settings.workspace_dir,
            self.settings.templates_dir,
            self.settings.prompts_dir,
            self.settings.resources_dir,
            self.settings.output_dir,
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def get_workspace_path(self, *paths: str) -> Path:
        """Get a path relative to the workspace directory.

        Args:
            *paths: Path components to join

        Returns:
            Path: Resolved workspace path
        """
        return self.settings.workspace_dir.joinpath(*paths)

    def get_template_path(self, *paths: str) -> Path:
        """Get a path relative to the templates directory.

        Args:
            *paths: Path components to join

        Returns:
            Path: Resolved template path
        """
        return self.settings.templates_dir.joinpath(*paths)

    def get_prompt_path(self, *paths: str) -> Path:
        """Get a path relative to the prompts directory.

        Args:
            *paths: Path components to join

        Returns:
            Path: Resolved prompt path
        """
        return self.settings.prompts_dir.joinpath(*paths)

    def get_resource_path(self, *paths: str) -> Path:
        """Get a path relative to the resources directory.

        Args:
            *paths: Path components to join

        Returns:
            Path: Resolved resource path
        """
        return self.settings.resources_dir.joinpath(*paths) 

    # Convenience accessors used by the server and its components

    @property
    def name(self) -> str:
        return self.settings.name

    @property
    def version(self) -> str:
        return self.settings.version

    @property
    def description(self) -> str:
        return self.settings.description

    @property
    def host(self) -> str:
        return self.settings.host

    @property
    def port(self) -> int:
        return self.settings.port

    server_host = host
    server_port = port

    @property
    def prompt_templates_dir(self) -> Path:
        return self.settings.prompts_dir

    @property
    def templates_dir(self) -> Path:
        return self.settings.templates_dir

    @property
    def resources_dir(self) -> Path:
        return self.settings.resources_dir

    @property
    def mermaid_templates_dir(self) -> Path:
        return self.settings.mermaid_templates_dir or self.settings.templates_dir / "mermaid"

    @property
    def mermaid_output_dir(self) -> Path:
        return self.settings.mermaid_output_dir or self.settings.output_dir / "mermaid"

    @property
    def mermaid_cli_path(self) -> Optional[str]:
        return self.settings.mermaid_path

    @property
    def log_file(self) -> Optional[Path]:
        return self.settings.log_file

    def to_dict(self) -> Dict[str, Any]:
        """Return the settings as a JSON-serialisable dictionary."""
        return self.settings.model_dump(mode="json")
