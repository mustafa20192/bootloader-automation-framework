"""Test boot sequence validation."""

import pytest
import time
from bootloader_sim import (
    Bootloader, FlashMemory, FirmwareImage, 
    ImageType, HashAlgorithm, BootError
)


@pytest.fixture
def flash():
    """Create flash memory instance."""
    return FlashMemory(size_kb=1024, sector_size_kb=4)


@pytest.fixture
def bootloader(flash):
    """Create bootloader instance."""
    return Bootloader(flash)


@pytest.fixture
def valid_firmware():
    """Create valid firmware image."""
    # Create simple firmware data
    firmware_data = b'\x00\x01\x02\x03' * 1024  # 4KB firmware
    return FirmwareImage.create(
        data=firmware_data,
        version=(1, 0, 0),
        image_type=ImageType.APPLICATION,
        hash_algorithm=HashAlgorithm.CRC32
    )


class TestBasicBoot:
    """Test basic boot functionality."""
    
    def test_boot_without_firmware_fails(self, bootloader):
        """Boot should fail when no firmware is loaded."""
        result = bootloader.boot()
        
        assert not result.success
        assert result.error_code == BootError.NO_VALID_IMAGE
        assert result.boot_count == 1
    
    def test_boot_with_valid_firmware(self, bootloader, valid_firmware):
        """Boot should succeed with valid firmware."""
        # Load firmware to partition A
        assert bootloader.load_image('A', valid_firmware)
        
        # Boot from partition A
        result = bootloader.boot()
        
        assert result.success
        assert result.error_code == BootError.NONE
        assert result.active_version == "1.0.0"
        assert not result.rollback_occurred
        assert result.boot_time_ms > 0
        assert result.boot_time_ms < 1000  # Should be fast
    
    def test_boot_time_measurement(self, bootloader, valid_firmware):
        """Boot time should be measured accurately."""
        bootloader.load_image('A', valid_firmware)
        
        result = bootloader.boot()
        
        assert result.success
        assert result.boot_time_ms > 0
        # Boot should complete in reasonable time
        assert result.boot_time_ms < 100
    
    def test_boot_count_increment(self, bootloader, valid_firmware):
        """Boot count should increment on each boot."""
        bootloader.load_image('A', valid_firmware)
        
        result1 = bootloader.boot()
        assert result1.boot_count == 1
        
        result2 = bootloader.boot()
        assert result2.boot_count == 2
        
        result3 = bootloader.boot()
        assert result3.boot_count == 3
    
    def test_state_history_tracking(self, bootloader, valid_firmware):
        """Boot should track state transitions."""
        bootloader.load_image('A', valid_firmware)
        
        result = bootloader.boot()
        
        assert result.success
        assert len(result.state_history) > 0
        # Should progress through states
        from bootloader_sim import BootState
        assert BootState.INIT in result.state_history
        assert BootState.VALIDATING in result.state_history
        assert BootState.RUNNING in result.state_history


class TestImageValidation:
    """Test image validation during boot."""
    
    def test_boot_with_corrupted_header(self, bootloader, flash, valid_firmware):
        """Boot should fail with corrupted image header."""
        bootloader.load_image('A', valid_firmware)
        
        # Corrupt the magic number in header
        offset = bootloader.PARTITION_A_OFFSET
        flash.corrupt_region(offset, 4)
        
        result = bootloader.boot()
        
        assert not result.success
        assert result.error_code == BootError.NO_VALID_IMAGE
    
    def test_boot_with_corrupted_data(self, bootloader, flash, valid_firmware):
        """Boot should fail with corrupted image data."""
        bootloader.load_image('A', valid_firmware)
        
        # Corrupt firmware data (not header)
        offset = bootloader.PARTITION_A_OFFSET + 256
        flash.corrupt_region(offset, 128)
        
        result = bootloader.boot()
        
        assert not result.success
        # Should detect integrity failure
    
    def test_boot_with_sha256_validation(self, bootloader):
        """Boot should validate SHA256 hashes."""
        firmware_data = b'\xAA\xBB\xCC\xDD' * 512
        image = FirmwareImage.create(
            data=firmware_data,
            version=(2, 0, 0),
            hash_algorithm=HashAlgorithm.SHA256
        )
        
        bootloader.load_image('A', image)
        result = bootloader.boot()
        
        assert result.success
        assert result.active_version == "2.0.0"


class TestMultiplePartitions:
    """Test multi-partition boot scenarios."""
    
    def test_boot_from_partition_a(self, bootloader, valid_firmware):
        """Should boot from partition A when active."""
        bootloader.load_image('A', valid_firmware)
        bootloader.active_partition = 'A'
        
        result = bootloader.boot()
        
        assert result.success
        assert result.active_version == "1.0.0"
    
    def test_boot_from_partition_b(self, bootloader):
        """Should boot from partition B when active."""
        firmware_data = b'\xFF\xEE\xDD\xCC' * 1024
        image = FirmwareImage.create(
            data=firmware_data,
            version=(2, 0, 0)
        )
        
        bootloader.load_image('B', image)
        bootloader.active_partition = 'B'
        
        result = bootloader.boot()
        
        assert result.success
        assert result.active_version == "2.0.0"
    
    def test_partition_info_retrieval(self, bootloader, valid_firmware):
        """Should retrieve accurate partition information."""
        # Load different versions to both partitions
        bootloader.load_image('A', valid_firmware)
        
        firmware_v2 = FirmwareImage.create(
            data=b'\xAA' * 2048,
            version=(2, 0, 0)
        )
        bootloader.load_image('B', firmware_v2)
        
        partitions = bootloader.get_partition_info()
        
        assert len(partitions) == 2
        assert partitions[0].name == "Partition A"
        assert partitions[0].valid
        assert partitions[1].name == "Partition B"
        assert partitions[1].valid


class TestBootPerformance:
    """Test boot performance characteristics."""
    
    def test_boot_performance_consistency(self, bootloader, valid_firmware):
        """Boot times should be consistent."""
        bootloader.load_image('A', valid_firmware)
        
        boot_times = []
        for _ in range(10):
            result = bootloader.boot()
            assert result.success
            boot_times.append(result.boot_time_ms)
        
        # Boot times should be relatively consistent
        avg_time = sum(boot_times) / len(boot_times)
        for t in boot_times:
            # Within 50% of average
            assert abs(t - avg_time) < avg_time * 0.5
    
    def test_boot_with_large_image(self, bootloader):
        """Should handle larger firmware images."""
        # Create 64KB firmware
        large_firmware = FirmwareImage.create(
            data=b'\x42' * (64 * 1024),
            version=(3, 0, 0)
        )
        
        bootloader.load_image('A', large_firmware)
        result = bootloader.boot()
        
        assert result.success
        assert result.boot_time_ms < 1000  # Still should be fast


class TestBootWithPowerEvents:
    """Test boot behavior with power events."""
    
    def test_boot_after_reset(self, bootloader, valid_firmware):
        """Should boot successfully after reset."""
        bootloader.load_image('A', valid_firmware)
        
        # Reset system
        bootloader.power.reset()
        
        result = bootloader.boot()
        assert result.success
    
    def test_boot_without_power(self, bootloader, valid_firmware):
        """Boot should fail when system is not powered."""
        bootloader.load_image('A', valid_firmware)
        
        # Power off
        bootloader.power.power_off()
        
        result = bootloader.boot()
        
        assert not result.success
        assert result.error_code == BootError.POWER_LOSS


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
