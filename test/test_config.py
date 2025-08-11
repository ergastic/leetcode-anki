"""
Tests for configuration system functionality
Tests the Config class and related configuration management
"""

import pytest
from unittest.mock import mock_open, patch
import tempfile
import os

from leetcode_anki.config import Config


class TestConfig:
    """Tests for the Config class"""

    def test_config_dataclass_creation(self):
        """Test that Config can be created with all fields"""
        config = Config(
            default_filters={"difficulties": ["easy", "medium"]},
            custom_fields=["PersonalNotes", "SolutionApproach"],
            rate_limit_delay=2.0,
            card_template="enhanced"
        )
        
        assert config.default_filters == {"difficulties": ["easy", "medium"]}
        assert config.custom_fields == ["PersonalNotes", "SolutionApproach"]
        assert config.rate_limit_delay == 2.0
        assert config.card_template == "enhanced"

    def test_config_from_file_valid_yaml(self):
        """Test loading config from a valid YAML file"""
        yaml_content = """
default_filters:
  difficulties: ["easy", "medium"]
  premium_only: false

custom_fields:
  - "PersonalNotes"
  - "SolutionApproach"

rate_limit_delay: 2.0

card_template: "enhanced"
        """
        
        with patch("builtins.open", mock_open(read_data=yaml_content)):
            config = Config.from_file("test_config.yaml")
            
            assert config.default_filters["difficulties"] == ["easy", "medium"]
            assert config.default_filters["premium_only"] is False
            assert config.custom_fields == ["PersonalNotes", "SolutionApproach"]
            assert config.rate_limit_delay == 2.0
            assert config.card_template == "enhanced"

    def test_config_from_file_missing_fields(self):
        """Test loading config with missing optional fields"""
        yaml_content = """
default_filters: {}
custom_fields: []
rate_limit_delay: 1.0
card_template: "basic"
        """
        
        with patch("builtins.open", mock_open(read_data=yaml_content)):
            config = Config.from_file("test_config.yaml")
            
            assert config.default_filters == {}
            assert config.custom_fields == []
            assert config.rate_limit_delay == 1.0
            assert config.card_template == "basic"

    def test_config_from_file_file_not_found(self):
        """Test that FileNotFoundError is raised for non-existent file"""
        with pytest.raises(FileNotFoundError):
            Config.from_file("non_existent_config.yaml")

    def test_config_from_file_invalid_yaml(self):
        """Test that invalid YAML raises appropriate error"""
        invalid_yaml = """
        default_filters:
          - invalid: yaml: structure
        """
        
        with patch("builtins.open", mock_open(read_data=invalid_yaml)):
            with pytest.raises(Exception):  # YAML parsing error
                Config.from_file("invalid_config.yaml")

    def test_config_with_actual_file(self):
        """Test config loading with actual temporary file"""
        config_content = {
            "default_filters": {
                "difficulties": ["easy"],
                "premium_only": False
            },
            "custom_fields": ["Notes"],
            "rate_limit_delay": 1.5,
            "card_template": "advanced"
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            import yaml
            yaml.dump(config_content, f)
            temp_file_path = f.name
        
        try:
            config = Config.from_file(temp_file_path)
            
            assert config.default_filters == config_content["default_filters"]
            assert config.custom_fields == config_content["custom_fields"]
            assert config.rate_limit_delay == config_content["rate_limit_delay"]
            assert config.card_template == config_content["card_template"]
        finally:
            os.unlink(temp_file_path)
