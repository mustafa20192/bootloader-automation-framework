"""
Example: Comprehensive testing with logging and reporting

Demonstrates the full testing workflow with logging and HTML report generation.
"""

import time
from pathlib import Path
from bootloader_sim import Bootloader, FlashMemory, FirmwareImage, BootError
from utils import TestLogger, HTMLReporter


def run_test_suite():
    """Run comprehensive test suite."""
    # Initialize logger
    logger = TestLogger("comprehensive_test")
    logger.info("Starting comprehensive bootloader test suite")
    
    # Initialize reporter
    reporter = HTMLReporter()
    
    # Setup
    flash = FlashMemory(size_kb=1024)
    bootloader = Bootloader(flash)
    
    # Test 1: Basic boot
    logger.start_test("test_basic_boot")
    start_time = time.time()
    
    try:
        firmware = FirmwareImage.create(
            data=b'\x00\x01\x02\x03' * 512,
            version=(1, 0, 0)
        )
        bootloader.load_image('A', firmware)
        result = bootloader.boot()
        
        assert result.success, "Boot should succeed with valid firmware"
        assert result.active_version == "1.0.0"
        
        logger.log_boot_result(result)
        logger.end_test("test_basic_boot", True, time.time() - start_time)
        
    except AssertionError as e:
        logger.end_test("test_basic_boot", False, time.time() - start_time, str(e))
    
    # Test 2: Firmware update
    logger.start_test("test_firmware_update")
    start_time = time.time()
    
    try:
        new_firmware = FirmwareImage.create(
            data=b'\xAA\xBB\xCC\xDD' * 512,
            version=(2, 0, 0)
        )
        
        bootloader.power.power_on()
        success = bootloader.start_update(new_firmware)
        assert success, "Update should succeed"
        
        result = bootloader.boot()
        assert result.active_version == "2.0.0"
        
        logger.log_boot_result(result)
        logger.end_test("test_firmware_update", True, time.time() - start_time)
        
    except AssertionError as e:
        logger.end_test("test_firmware_update", False, time.time() - start_time, str(e))
    
    # Test 3: Power loss recovery
    logger.start_test("test_power_loss_recovery")
    start_time = time.time()
    
    try:
        v3_firmware = FirmwareImage.create(
            data=b'\x11\x22\x33\x44' * 512,
            version=(3, 0, 0)
        )
        
        # Simulate power loss
        bootloader.simulate_power_loss(at_progress=0.5)
        bootloader.power.power_on()
        success = bootloader.start_update(v3_firmware)
        
        assert not success, "Update should fail due to power loss"
        
        # Should still boot from v2.0.0
        bootloader.power.power_on()
        result = bootloader.boot()
        
        # May boot from v2.0.0 or v1.0.0 depending on rollback
        assert result.success or result.active_version in ["2.0.0", "1.0.0"]
        
        logger.log_boot_result(result)
        logger.end_test("test_power_loss_recovery", True, time.time() - start_time)
        
    except AssertionError as e:
        logger.end_test("test_power_loss_recovery", False, time.time() - start_time, str(e))
    
    # Test 4: Corruption detection
    logger.start_test("test_corruption_detection")
    start_time = time.time()
    
    try:
        # Corrupt active partition
        bootloader.corrupt_flash_region(
            bootloader.PARTITION_B_OFFSET,
            256
        )
        
        bootloader.active_partition = 'B'
        result = bootloader.boot()
        
        # Should either fail or rollback
        if result.success:
            assert result.rollback_occurred, "Should have rolled back"
        
        logger.log_boot_result(result)
        logger.log_partition_state(bootloader.get_partition_info())
        logger.end_test("test_corruption_detection", True, time.time() - start_time)
        
    except AssertionError as e:
        logger.end_test("test_corruption_detection", False, time.time() - start_time, str(e))
    
    # Test 5: Image validation
    logger.start_test("test_image_validation")
    start_time = time.time()
    
    try:
        test_image = FirmwareImage.create(
            data=b'test' * 256,
            version=(4, 0, 0)
        )
        
        valid, msg = test_image.validate_integrity()
        assert valid, "Image should be valid"
        logger.log_image_validation(test_image, valid, msg)
        
        # Corrupt and revalidate
        test_image.corrupt_data(100, 50)
        valid, msg = test_image.validate_integrity()
        assert not valid, "Corrupted image should be invalid"
        logger.log_image_validation(test_image, valid, msg)
        
        logger.end_test("test_image_validation", True, time.time() - start_time)
        
    except AssertionError as e:
        logger.end_test("test_image_validation", False, time.time() - start_time, str(e))
    
    # Generate summary
    summary = logger.get_summary()
    logger.print_summary()
    
    # Generate HTML report
    report_path = reporter.generate_report(
        logger.test_results,
        summary,
        logger.json_logs
    )
    
    logger.info(f"HTML report generated: {report_path}")
    
    # Close logger
    logger.close()
    
    print("\n" + "=" * 60)
    print("Test suite completed!")
    print(f"Results: {summary['passed']}/{summary['total_tests']} passed")
    print(f"Pass rate: {summary['pass_rate']:.1f}%")
    print(f"HTML report: {report_path}")
    print("=" * 60)


if __name__ == '__main__':
    run_test_suite()
