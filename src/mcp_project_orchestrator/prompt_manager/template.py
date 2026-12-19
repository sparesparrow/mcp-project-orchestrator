"""
Prompt template class for MCP Project Orchestrator.

This module defines the PromptTemplate class that represents a single
prompt template with its metadata and rendering capabilities.
"""

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class PromptCategory(Enum):
    """Categories for organizing prompts."""
    
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    DOCUMENTATION = "documentation"
    CODE_GENERATION = "code_generation"
    REVIEW = "review"
    TESTING = "testing"
    DEBUGGING = "debugging"
    
    def __str__(self) -> str:
        return self.value


@dataclass
class PromptMetadata:
    """Metadata for a prompt template."""
    
    name: str
    description: str
    category: Union[PromptCategory, str]
    version: str = "1.0.0"
    author: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    variables: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Union[str, List[str], Dict[str, str]]]:
        """Convert metadata to dictionary format.
        
        Returns:
            Dictionary representation of the metadata
        """
        return {
            "name": self.name,
            "description": self.description,
            "category": str(self.category),
            "version": self.version,
            "author": self.author,
            "tags": self.tags,
            "variables": self.variables,
        }
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PromptMetadata":
        """Create metadata from dictionary.
        
        Args:
            data: Dictionary containing metadata fields
            
        Returns:
            PromptMetadata instance
        """
        data = dict(data)
        # Convert known category names to the enum; keep custom ones as strings
        if isinstance(data.get("category"), str):
            try:
                data["category"] = PromptCategory(data["category"])
            except ValueError:
                pass

        return cls(**data)


class PromptTemplate:
    """Class representing a prompt template.

    Two equivalent forms are accepted:

    * structured: ``PromptTemplate(metadata=PromptMetadata(...), content="...")``
    * flat (the JSON file layout): ``PromptTemplate(name=..., description=...,
      template="...", variables={...}, category="general", tags=[...])``
    """

    def __init__(
        self,
        metadata: Optional[Union[PromptMetadata, Dict[str, Any]]] = None,
        content: Optional[str] = None,
        examples: Optional[List[Dict[str, str]]] = None,
        *,
        name: Optional[str] = None,
        description: str = "",
        template: Optional[str] = None,
        variables: Optional[Dict[str, Any]] = None,
        category: Union[PromptCategory, str] = "general",
        tags: Optional[List[str]] = None,
        version: str = "1.0.0",
        author: Optional[str] = None,
    ):
        if metadata is None:
            if name is None:
                raise TypeError("PromptTemplate needs metadata or name")
            metadata = PromptMetadata.from_dict({
                "name": name,
                "description": description,
                "category": category,
                "version": version,
                "author": author,
                "tags": list(tags or []),
                "variables": dict(variables or {}),
            })
        elif isinstance(metadata, dict):
            metadata = PromptMetadata.from_dict(metadata)
        if content is None:
            content = template if template is not None else ""
        self.metadata: PromptMetadata = metadata
        self.content: str = content
        self.examples: List[Dict[str, str]] = list(examples or [])

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PromptTemplate):
            return NotImplemented
        mine = (self.metadata, self.content, self.examples)
        return mine == (other.metadata, other.content, other.examples)

    def __repr__(self) -> str:
        return f"PromptTemplate(name={self.name!r}, category={self.category!r})"

    # Flat accessors

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def description(self) -> str:
        return self.metadata.description

    @property
    def category(self) -> str:
        return str(self.metadata.category)

    @property
    def tags(self) -> List[str]:
        return self.metadata.tags

    @property
    def variables(self) -> Dict[str, Any]:
        return self.metadata.variables

    @property
    def template(self) -> str:
        return self.content

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PromptTemplate":
        """Create a template from either the structured or the flat layout.

        Raises:
            ValueError: If the data has neither layout
        """
        if "metadata" in data and "content" in data:
            return cls(metadata=data["metadata"], content=data["content"],
                       examples=data.get("examples", []))
        if "name" in data and "template" in data:
            keys = ("description", "variables", "category", "tags", "version", "author")
            return cls(name=data["name"], template=data["template"],
                       examples=data.get("examples", []),
                       **{k: data[k] for k in keys if k in data})
        raise ValueError(
            "Template must have 'metadata' and 'content' fields (or 'name' and 'template')"
        )

    @classmethod
    def from_file(cls, path: Path) -> "PromptTemplate":
        """Load a prompt template from a JSON file.
        
        Args:
            path: Path to the JSON template file
            
        Returns:
            Loaded PromptTemplate instance
            
        Raises:
            FileNotFoundError: If the template file doesn't exist
            ValueError: If the template is invalid
        """
        if not path.exists():
            raise FileNotFoundError(f"Template file not found: {path}")
            
        with open(path) as f:
            data = json.load(f)

        return cls.from_dict(data)
        
    def render(self, variables: Dict[str, Any]) -> str:
        """Render the template with the provided variables.
        
        Args:
            variables: Dictionary of variables to substitute in the template
            
        Returns:
            Rendered prompt string
            
        Raises:
            KeyError: If a required variable is missing
        """
        import re
        
        result = self.content
        
        # Extract all variables from content using regex
        # Match both {{ var }} and {{var}} patterns
        pattern = r'\{\{\s*(\w+)\s*\}\}'
        content_vars = set(re.findall(pattern, result))
        
        # Check if required metadata variables are provided
        for var_name, var_desc in self.metadata.variables.items():
            if var_name not in variables:
                raise KeyError(
                    f"Missing required variable '{var_name}': {var_desc}"
                )
        
        # Check if all content variables are provided (if no metadata variables defined)
        if not self.metadata.variables:
            for var_name in content_vars:
                if var_name not in variables:
                    raise KeyError(f"Missing required variable '{var_name}'")
        
        # Substitute all provided variables
        for var_name, var_value in variables.items():
            # Support both {{ var }} and {{var}} formats
            placeholder_with_spaces = f"{{{{ {var_name} }}}}"
            placeholder_without_spaces = f"{{{{{var_name}}}}}"
            result = result.replace(placeholder_with_spaces, str(var_value))
            result = result.replace(placeholder_without_spaces, str(var_value))
            
        return result
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert the template to a dictionary.
        
        Returns:
            Dictionary representation of the template
        """
        return {
            "metadata": self.metadata.to_dict(),
            "content": self.content,
            "examples": self.examples,
        }
        
    def save(self, path: Path) -> None:
        """Save the template to a JSON file.
        
        Args:
            path: Path where to save the template
        """
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
            
    def validate(self) -> bool:
        """Validate the template.
        
        Returns:
            True if valid, False otherwise
        """
        if not self.metadata.name:
            return False
            
        if not self.content:
            return False
            
        if not self.metadata.description:
            return False
        
        if not self.metadata.version:
            return False
            
        if not self.metadata.author:
            return False
            
        if not self.metadata.tags:
            return False
            
        if not self.metadata.variables:
            return False
            
        return True 