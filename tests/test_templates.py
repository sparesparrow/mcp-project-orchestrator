"""Tests for the template system."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock

from mcp_project_orchestrator.templates import (
    TemplateType,
    TemplateCategory,
    TemplateMetadata,
    TemplateFile,
    ProjectTemplate,
    ComponentTemplate,
)
from mcp_project_orchestrator.templates.manager import TemplateManager

def test_template_metadata():
    """Test template metadata creation and conversion."""
    metadata = TemplateMetadata(
        name="test-template",
        description="Test template",
        type=TemplateType.PROJECT,
        category=TemplateCategory.API,
        version="1.0.0",
        author="Test Author",
        tags=["test", "api"],
        dependencies=["dep1", "dep2"],
        variables={"var1": "desc1", "var2": "desc2"},
    )
    
    # Test to_dict
    data = metadata.to_dict()
    assert data["name"] == "test-template"
    assert data["type"] == "project"
    assert data["category"] == "api"
    
    # Test from_dict
    new_metadata = TemplateMetadata.from_dict(data)
    assert new_metadata.name == metadata.name
    assert new_metadata.type == metadata.type
    assert new_metadata.category == metadata.category

def test_template_file():
    """Test template file creation and conversion."""
    file = TemplateFile(
        path="test.py",
        content="print('Hello')",
        is_executable=True,
        variables={"var1": "desc1"},
    )
    
    # Test to_dict
    data = file.to_dict()
    assert data["path"] == "test.py"
    assert data["content"] == "print('Hello')"
    assert data["is_executable"] is True
    
    # Test from_dict
    new_file = TemplateFile.from_dict(data)
    assert new_file.path == file.path
    assert new_file.content == file.content
    assert new_file.is_executable == file.is_executable

def test_project_template(sample_project_template, temp_dir):
    """Test project template functionality."""
    # Load template
    metadata = TemplateMetadata.from_dict({
        "name": "test-project",
        "description": "Test project",
        "type": "project",
    })
    template = ProjectTemplate(metadata)
    
    # Add files
    template.add_file(TemplateFile(
        path="README.md",
        content="# {{ project_name }}\n{{ project_description }}",
    ))
    template.add_file(TemplateFile(
        path="src/main.py",
        content="print('{{ project_name }}')",
    ))
    
    # Set variables
    template.set_variable("project_name", "Test Project")
    template.set_variable("project_description", "A test project")
    template.set_variable("author_name", "Test Author")
    template.set_variable("author_email", "test@example.com")
    
    # Apply template
    output_dir = temp_dir / "output"
    template.apply(output_dir)
    
    # Verify output
    assert (output_dir / "Test Project").exists()
    assert (output_dir / "Test Project" / "README.md").exists()
    assert (output_dir / "Test Project" / "src" / "main.py").exists()

def test_component_template(sample_component_template, temp_dir):
    """Test component template functionality."""
    # Load template
    metadata = TemplateMetadata.from_dict({
        "name": "test-component",
        "description": "Test component",
        "type": "component",
    })
    template = ComponentTemplate(metadata)
    
    # Add file
    template.add_file(TemplateFile(
        path="{{ component_name }}.py",
        content="class {{ component_name }}:\n    pass",
    ))
    
    # Set variables
    template.set_variable("component_name", "TestComponent")
    template.set_variable("component_description", "A test component")
    
    # Apply template
    output_dir = temp_dir / "output"
    template.apply(output_dir)
    
    # Verify output
    assert (output_dir / "TestComponent.py").exists()

def test_template_manager(template_manager, sample_project_template, sample_component_template):
    """Test template manager functionality."""
    # Discover templates
    template_manager.discover_templates()
    
    # List templates
    all_templates = template_manager.list_templates()
    assert "sample-project" in all_templates
    assert "sample-component" in all_templates
    
    # Get specific templates
    project_templates = template_manager.list_templates(TemplateType.PROJECT)
    assert "sample-project" in project_templates
    assert "sample-component" not in project_templates
    
    # Get template
    template = template_manager.get_template("sample-project")
    assert template is not None
    assert template.metadata.name == "sample-project"
    assert template.metadata.type == TemplateType.PROJECT

def test_template_validation(template_manager):
    """Test template validation."""
    # Invalid project template (missing required files)
    metadata = TemplateMetadata(
        name="invalid-project",
        description="Invalid project",
        type=TemplateType.PROJECT,
    )
    template = ProjectTemplate(metadata)
    assert not template.validate()
    
    # Invalid component template (no files)
    metadata = TemplateMetadata(
        name="invalid-component",
        description="Invalid component",
        type=TemplateType.COMPONENT,
    )
    template = ComponentTemplate(metadata)
    assert not template.validate()
    
    # Valid project template
    metadata = TemplateMetadata(
        name="valid-project",
        description="Valid project",
        type=TemplateType.PROJECT,
    )
    template = ProjectTemplate(metadata)
    template.add_file(TemplateFile(path="README.md", content=""))
    template.add_file(TemplateFile(path="pyproject.toml", content=""))
    template.add_file(TemplateFile(path="src/main.py", content=""))
    template.add_file(TemplateFile(path="tests/test_main.py", content=""))
    
    template.set_variable("project_name", "Test")
    template.set_variable("project_description", "Test")
    template.set_variable("author_name", "Test")
    template.set_variable("author_email", "test@example.com")

    assert template.validate()


@pytest.mark.asyncio
async def test_template_manager_initialization(test_config):
    """Test TemplateManager initialization."""
    manager = TemplateManager(test_config)
    assert manager.config == test_config
    assert manager.project_templates == {}
    assert manager.component_templates == {}


@pytest.mark.asyncio
async def test_template_manager_discover_templates(mcp_config, temp_dir):
    """Test template discovery functionality."""
    # Create template directories
    projects_dir = temp_dir / "templates" / "projects"
    components_dir = temp_dir / "templates" / "components"
    projects_dir.mkdir(parents=True)
    components_dir.mkdir(parents=True)

    # Create a project template
    project_template_dir = projects_dir / "test-project"
    project_template_dir.mkdir()
    template_json = project_template_dir / "template.json"
    template_json.write_text('''{
        "name": "test-project",
        "description": "Test project template",
        "version": "1.0.0",
        "author": "Test Author",
        "variables": {"project_name": "Test Project"}
    }''')

    files_dir = project_template_dir / "files"
    files_dir.mkdir()
    (files_dir / "README.md").write_text("# {{ project_name }}")

    # Create a component template
    component_template_dir = components_dir / "test-component"
    component_template_dir.mkdir()
    template_json = component_template_dir / "template.json"
    template_json.write_text('''{
        "name": "test-component",
        "description": "Test component template",
        "version": "1.0.0",
        "author": "Test Author",
        "variables": {"component_name": "TestComponent"}
    }''')

    files_dir = component_template_dir / "files"
    files_dir.mkdir()
    (files_dir / "component.py").write_text("class {{ component_name }}:\n    pass")

    # Mock config to return our temp directory paths
    mcp_config.get_template_path = lambda type_name: temp_dir / "templates" / type_name

    manager = TemplateManager(mcp_config)
    await manager.discover_templates()

    # Verify templates were loaded
    assert "test-project" in manager.project_templates
    assert "test-component" in manager.component_templates

    project_template = manager.project_templates["test-project"]
    assert project_template.name == "test-project"
    assert project_template.description == "Test project template"

    component_template = manager.component_templates["test-component"]
    assert component_template.name == "test-component"
    assert component_template.description == "Test component template"


@pytest.mark.asyncio
async def test_template_manager_get_templates(test_config, temp_dir):
    """Test getting templates by name."""
    # Create a mock template
    manager = TemplateManager(test_config)

    # Test getting non-existent templates
    assert await manager.get_project_template("non-existent") is None
    assert await manager.get_component_template("non-existent") is None

    # Add mock templates
    project_template = AsyncMock()
    project_template.name = "test-project"
    manager.project_templates["test-project"] = project_template

    component_template = AsyncMock()
    component_template.name = "test-component"
    manager.component_templates["test-component"] = component_template

    # Test getting existing templates
    assert await manager.get_project_template("test-project") == project_template
    assert await manager.get_component_template("test-component") == component_template


@pytest.mark.asyncio
async def test_template_manager_list_templates(test_config):
    """Test listing templates."""
    manager = TemplateManager(test_config)

    # Add mock templates
    project_template = AsyncMock()
    project_template.name = "test-project"
    project_template.description = "Test project"
    project_template.version = "1.0.0"
    project_template.author = "Test Author"
    manager.project_templates["test-project"] = project_template

    component_template = AsyncMock()
    component_template.name = "test-component"
    component_template.description = "Test component"
    component_template.version = "1.0.0"
    component_template.author = "Test Author"
    manager.component_templates["test-component"] = component_template

    # Test listing project templates
    projects = await manager.list_project_templates()
    assert len(projects) == 1
    assert projects[0]["name"] == "test-project"
    assert projects[0]["description"] == "Test project"

    # Test listing component templates
    components = await manager.list_component_templates()
    assert len(components) == 1
    assert components[0]["name"] == "test-component"
    assert components[0]["description"] == "Test component"


@pytest.mark.asyncio
async def test_template_manager_apply_templates(test_config, temp_dir):
    """Test applying templates."""
    manager = TemplateManager(test_config)

    # Test applying non-existent template
    with pytest.raises(Exception):  # Should raise TemplateError
        await manager.apply_project_template("non-existent", temp_dir, {})

    with pytest.raises(Exception):  # Should raise TemplateError
        await manager.apply_component_template("non-existent", temp_dir, {})

    # Add mock templates
    project_template = AsyncMock()
    manager.project_templates["test-project"] = project_template

    component_template = AsyncMock()
    manager.component_templates["test-component"] = component_template

    # Test applying existing templates
    variables = {"test": "value"}
    await manager.apply_project_template("test-project", temp_dir, variables)
    project_template.apply.assert_called_once()

    await manager.apply_component_template("test-component", temp_dir, variables)
    component_template.apply.assert_called_once() 