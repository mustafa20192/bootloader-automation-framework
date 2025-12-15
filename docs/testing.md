# Test Writing Guide

## Overview

This guide explains how to write effective tests for the bootloader firmware automation framework.

## Test Structure

### Test File Organization

```
tests/
├── test_boot_sequence.py     # Boot validation tests
├── test_image_integrity.py   # Image validation tests
├── test_update_failure.py    # Update failure scenarios
├── test_rollback.py          # Rollback mechanism tests
├── conftest.py               # Shared fixtures
└── __init__.py
```

### Test Class Organization

```python
class TestBasicBoot:
    """Test basic boot functionality."""
    
    def test_boot_without_firmware_fails(self, bootloader):
        """Boot should fail when no firmware is loaded."""
        # Test implementation
    
    def test_boot_with_valid_firmware(self, bootloader, valid_firmware):
        """Boot should succeed with valid firmware."""
        # Test implementation
```

## Writing Tests

### 1. Basic Test Structure

```python
import pytest
from bootloader_sim import Bootloader, FlashMemory, FirmwareImage

def test_example():
    """Test description."""
    # Arrange: Set up test data
    flash = FlashMemory(size_kb=1024)
    bootloader = Bootloader(flash)
    firmware = FirmwareImage.create(data=b'\x00' * 1024, version=(1, 0, 0))
    
    # Act: Perform the action
    bootloader.load_image('A', firmware)
    result = bootloader.boot()
    
    # Assert: Verify results
    assert result.success
    assert result.active_version == "1.0.0"
```

### 2. Using Fixtures

```python
@pytest.fixture
def flash():
    """Create flash memory instance."""
    return FlashMemory(size_kb=1024, sector_size_kb=4)

@pytest.fixture
def bootloader(flash):
    """Create bootloader instance."""
    return Bootloader(flash)

def test_with_fixtures(bootloader):
    """Test using fixtures."""
    result = bootloader.boot()
    assert not result.success  # No firmware loaded
```

### 3. Parametrized Tests

```python
@pytest.mark.parametrize("version,expected", [
    ((1, 0, 0), "1.0.0"),
    ((2, 5, 3), "2.5.3"),
    ((10, 20, 30), "10.20.30"),
])
def test_version_formatting(version, expected):
    """Test version string formatting."""
    firmware = FirmwareImage.create(data=b'test', version=version)
    assert firmware.header.version_string == expected
```

### 4. Testing Exceptions

```python
def test_invalid_address_raises_error(flash):
    """Reading invalid address should raise ValueError."""
    with pytest.raises(ValueError, match="out of bounds"):
        flash.read(offset=-1, length=100)
```

### 5. Testing State Changes

```python
def test_boot_state_transitions(bootloader, valid_firmware):
    """Boot should progress through expected states."""
    bootloader.load_image('A', valid_firmware)
    result = bootloader.boot()
    
    from bootloader_sim import BootState
    expected_states = [
        BootState.INIT,
        BootState.VALIDATING,
        BootState.LOADING,
        BootState.JUMPING,
        BootState.RUNNING
    ]
    
    assert result.state_history == expected_states
```

## Test Patterns

### Pattern 1: Happy Path Testing

```python
def test_successful_update_flow(bootloader):
    """Test complete successful update."""
    # Load initial firmware
    v1 = FirmwareImage.create(data=b'\x11' * 1024, version=(1, 0, 0))
    bootloader.load_image('A', v1)
    
    # Boot v1
    result = bootloader.boot()
    assert result.success
    assert result.active_version == "1.0.0"
    
    # Update to v2
    v2 = FirmwareImage.create(data=b'\x22' * 1024, version=(2, 0, 0))
    bootloader.power.power_on()
    success = bootloader.start_update(v2)
    assert success
    
    # Boot v2
    result = bootloader.boot()
    assert result.success
    assert result.active_version == "2.0.0"
```

### Pattern 2: Error Path Testing

```python
def test_update_failure_handling(bootloader, firmware):
    """Test update failure and recovery."""
    bootloader.load_image('A', firmware)
    
    # Simulate failure
    bootloader.simulate_power_loss(at_progress=0.5)
    bootloader.power.power_on()
    
    new_firmware = FirmwareImage.create(data=b'\xAA' * 1024, version=(2, 0, 0))
    success = bootloader.start_update(new_firmware)
    
    # Should fail
    assert not success
    
    # Should still boot from original
    bootloader.power.power_on()
    result = bootloader.boot()
    assert result.success or result.active_version == "1.0.0"
```

### Pattern 3: Edge Case Testing

```python
def test_zero_size_image_handling():
    """Test handling of zero-size image."""
    with pytest.raises(Exception):
        FirmwareImage.create(data=b'', version=(1, 0, 0))

def test_maximum_version_numbers():
    """Test maximum version number support."""
    firmware = FirmwareImage.create(
        data=b'test',
        version=(65535, 65535, 65535)
    )
    assert firmware.header.version_string == "65535.65535.65535"
```

### Pattern 4: Integration Testing

```python
def test_full_lifecycle(bootloader):
    """Test complete firmware lifecycle."""
    # 1. Initial installation
    v1 = FirmwareImage.create(data=b'\x11' * 1024, version=(1, 0, 0))
    bootloader.load_image('A', v1)
    assert bootloader.boot().success
    
    # 2. Update to v2
    v2 = FirmwareImage.create(data=b'\x22' * 1024, version=(2, 0, 0))
    bootloader.power.power_on()
    bootloader.start_update(v2)
    assert bootloader.boot().active_version == "2.0.0"
    
    # 3. Failed update to v3
    v3 = FirmwareImage.create(data=b'\x33' * 1024, version=(3, 0, 0))
    bootloader.simulate_power_loss(at_progress=0.7)
    bootloader.power.power_on()
    bootloader.start_update(v3)
    
    # 4. Rollback to v2
    bootloader.power.power_on()
    result = bootloader.boot()
    assert result.active_version == "2.0.0"
    
    # 5. Successful update to v3
    bootloader.power.power_on()
    bootloader.start_update(v3)
    assert bootloader.boot().active_version == "3.0.0"
```

## Testing Best Practices

### 1. Clear Test Names

```python
# Good
def test_boot_fails_with_corrupted_header():
    pass

# Bad
def test_boot1():
    pass
```

### 2. One Assertion Per Test

```python
# Good
def test_boot_success(bootloader, firmware):
    bootloader.load_image('A', firmware)
    result = bootloader.boot()
    assert result.success

def test_boot_version(bootloader, firmware):
    bootloader.load_image('A', firmware)
    result = bootloader.boot()
    assert result.active_version == "1.0.0"

# Less ideal (but sometimes necessary)
def test_boot_result(bootloader, firmware):
    bootloader.load_image('A', firmware)
    result = bootloader.boot()
    assert result.success
    assert result.active_version == "1.0.0"
    assert result.boot_time_ms > 0
```

### 3. Arrange-Act-Assert Pattern

```python
def test_example(bootloader, firmware):
    # Arrange
    bootloader.load_image('A', firmware)
    bootloader.active_partition = 'A'
    
    # Act
    result = bootloader.boot()
    
    # Assert
    assert result.success
```

### 4. Use Descriptive Assertions

```python
# Good
assert result.success, f"Boot failed: {result.error_message}"

# Less informative
assert result.success
```

### 5. Test Independence

```python
# Each test should be independent
def test_first(bootloader):
    bootloader.load_image('A', create_firmware())
    # Test doesn't depend on other tests

def test_second(bootloader):
    bootloader.load_image('A', create_firmware())
    # Fresh state, no dependencies
```

## Markers

Use pytest markers to categorize tests:

```python
@pytest.mark.slow
def test_large_image_update():
    """Test with large firmware image (slow)."""
    pass

@pytest.mark.integration
def test_full_system():
    """Integration test of complete system."""
    pass

@pytest.mark.unit
def test_image_validation():
    """Unit test of image validation."""
    pass
```

Run specific markers:
```bash
# Skip slow tests
pytest -m "not slow"

# Only integration tests
pytest -m integration

# Only unit tests
pytest -m unit
```

## Code Coverage

Aim for high coverage:

```bash
# Run with coverage
pytest --cov=bootloader_sim --cov-report=html

# View coverage report
open htmlcov/index.html
```

Target coverage levels:
- Overall: >95%
- Critical paths: 100%
- Error handling: >90%

## Running Tests

```bash
# All tests
pytest tests/

# Specific file
pytest tests/test_boot_sequence.py

# Specific test
pytest tests/test_boot_sequence.py::test_boot_with_valid_firmware

# With verbose output
pytest tests/ -v

# With output capture disabled
pytest tests/ -s

# Fail fast (stop on first failure)
pytest tests/ -x

# Rerun failed tests
pytest --lf
```
