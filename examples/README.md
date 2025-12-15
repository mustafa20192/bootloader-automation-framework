# Examples

This directory contains example scripts demonstrating the bootloader firmware automation framework.

## Running Examples

```bash
# Basic boot validation
python examples/basic_boot.py

# Firmware update with rollback
python examples/firmware_update.py

# Corruption detection
python examples/corruption_detection.py

# Comprehensive test suite with reporting
python examples/comprehensive_test.py
```

## Example Descriptions

### basic_boot.py
Demonstrates:
- Flash memory initialization
- Firmware image creation
- Loading firmware to partition
- Boot sequence execution
- Partition status inspection

### firmware_update.py
Demonstrates:
- Initial firmware installation
- Firmware update process
- Power loss simulation during update
- Automatic rollback to previous version
- Successful retry after failed update

### corruption_detection.py
Demonstrates:
- Image integrity validation
- Flash corruption simulation
- Corruption detection during boot
- Rollback to backup partition
- Different hash algorithms (CRC32, SHA256)

### comprehensive_test.py
Demonstrates:
- Complete test suite execution
- Structured logging
- HTML report generation
- Test result tracking
- JSON log export

## Next Steps

After running these examples:
1. Explore the test suite in `tests/`
2. Review the API documentation in `docs/`
3. Implement your own test scenarios
4. Integrate with your CI/CD pipeline
