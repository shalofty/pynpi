"""Tests for validation rules and comparison strategies."""

import pytest

from pynpi.domain.validation_rules import (
    CaseInsensitiveStrategy,
    ExactMatchStrategy,
    NormalizedStrategy,
    compare_address,
    compare_name,
    get_strategy,
)


def test_exact_match_strategy():
    """Test exact match comparison."""
    strategy = ExactMatchStrategy()
    result = strategy.compare("test_field", "Value", "Value")
    assert result.matches is True

    result = strategy.compare("test_field", "Value", "value")
    assert result.matches is False


def test_case_insensitive_strategy():
    """Test case-insensitive comparison."""
    strategy = CaseInsensitiveStrategy()
    result = strategy.compare("test_field", "Value", "value")
    assert result.matches is True


def test_normalized_strategy():
    """Test normalized comparison."""
    strategy = NormalizedStrategy()
    result = strategy.compare("test_field", "  Value  ", "value")
    assert result.matches is True

    result = strategy.compare("test_field", "Value  One", "value one")
    assert result.matches is True


def test_compare_name():
    """Test name comparison."""
    result = compare_name("John", "Doe", "John", "Doe")
    assert result.matches is True

    result = compare_name("John", "Doe", "Jane", "Doe")
    assert result.matches is False


def test_compare_address():
    """Test address comparison."""
    result = compare_address("123 Main St", "123 Main St")
    assert result.matches is True

    result = compare_address("  123 Main St  ", "123 main st")
    assert result.matches is True


def test_get_strategy():
    """Test getting default strategy for fields."""
    strategy = get_strategy("npi")
    assert isinstance(strategy, ExactMatchStrategy)

    strategy = get_strategy("provider_first_name")
    assert isinstance(strategy, NormalizedStrategy)

    strategy = get_strategy("unknown_field")
    assert isinstance(strategy, NormalizedStrategy)

