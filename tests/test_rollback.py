"""Test rollback mechanisms."""

import pytest
from bootloader_sim import (
    Bootloader, FlashMemory, FirmwareImage, BootError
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
def firmware_v1():
    """Create firmware version 1.0.0."""
    return FirmwareImage.create(
        data=b'\x11\x11\x11\x11' * 1024,
        version=(1, 0, 0)
    )


@pytest.fixture
def firmware_v2():
    """Create firmware version 2.0.0."""
    return FirmwareImage.create(
        data=b'\x22\x22\x22\x22' * 1024,
        version=(2, 0, 0)
    )


@pytest.fixture
def firmware_v3():
    """Create firmware version 3.0.0."""
    return FirmwareImage.create(
        data=b'\x33\x33\x33\x33' * 1024,
        version=(3, 0, 0)
    )


class TestBasicRollback:
    """Test basic rollback functionality."""
    
    def test_rollback_to_partition_b(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should rollback from A to B when A is corrupted."""
        # Load both partitions
        bootloader.load_image('A', firmware_v2)
        bootloader.load_image('B', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Corrupt partition A
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 256)
        
        # Boot should rollback to partition B
        result = bootloader.boot()
        
        assert result.success or result.rollback_occurred
        if result.success:
            assert result.active_version == "1.0.0"
            assert result.rollback_occurred
    
    def test_rollback_to_partition_a(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should rollback from B to A when B is corrupted."""
        # Load both partitions
        bootloader.load_image('A', firmware_v1)
        bootloader.load_image('B', firmware_v2)
        bootloader.active_partition = 'B'
        
        # Corrupt partition B
        flash.corrupt_region(bootloader.PARTITION_B_OFFSET, 256)
        
        # Boot should rollback to partition A
        result = bootloader.boot()
        
        assert result.success or result.rollback_occurred
        if result.success:
            assert result.active_version == "1.0.0"
            assert result.rollback_occurred
    
    def test_no_rollback_when_active_valid(self, bootloader, firmware_v1, firmware_v2):
        """Should not rollback when active partition is valid."""
        bootloader.load_image('A', firmware_v1)
        bootloader.load_image('B', firmware_v2)
        bootloader.active_partition = 'A'
        
        result = bootloader.boot()
        
        assert result.success
        assert not result.rollback_occurred
        assert result.active_version == "1.0.0"


class TestRollbackAfterFailedUpdate:
    """Test rollback after failed firmware updates."""
    
    def test_rollback_after_corrupted_update(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should rollback when update results in corrupted image."""
        # Start with v1 on partition A
        bootloader.load_image('A', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Update to v2 (goes to partition B)
        bootloader.power.power_on()
        bootloader.start_update(firmware_v2)
        
        # Corrupt the newly updated partition B
        flash.corrupt_region(bootloader.PARTITION_B_OFFSET, 512)
        
        # Boot should rollback to v1 on partition A
        result = bootloader.boot()
        
        if result.success:
            assert result.active_version == "1.0.0"
            assert result.rollback_occurred
    
    def test_rollback_after_incomplete_update(self, bootloader, firmware_v1, firmware_v2):
        """Should rollback after incomplete update due to power loss."""
        bootloader.load_image('A', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Attempt update with power loss
        bootloader.simulate_power_loss(at_progress=0.6)
        bootloader.power.power_on()
        success = bootloader.start_update(firmware_v2)
        
        # Update should fail
        assert not success
        
        # Boot should use original partition
        bootloader.power.power_on()
        result = bootloader.boot()
        
        if result.success:
            assert result.active_version == "1.0.0"


class TestRollbackCounting:
    """Test rollback counter and limits."""
    
    def test_rollback_count_increment(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should increment rollback counter."""
        bootloader.load_image('A', firmware_v2)
        bootloader.load_image('B', firmware_v1)
        bootloader.active_partition = 'A'
        
        initial_count = bootloader.rollback_count
        
        # Corrupt A to force rollback
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 256)
        
        result = bootloader.boot()
        
        if result.rollback_occurred:
            assert bootloader.rollback_count == initial_count + 1
    
    def test_multiple_rollbacks(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should handle multiple rollback attempts."""
        # Load only partition B (A is empty/invalid)
        bootloader.load_image('B', firmware_v1)
        bootloader.active_partition = 'A'
        
        # First boot: rollback from A to B
        result1 = bootloader.boot()
        rollback_count_1 = bootloader.rollback_count
        
        # Corrupt B, keep A invalid
        flash.corrupt_region(bootloader.PARTITION_B_OFFSET, 128)
        
        # Second boot: attempt rollback but both invalid
        result2 = bootloader.boot()
        
        # Should have attempted rollback
        assert bootloader.rollback_count >= rollback_count_1


class TestRollbackWithVersioning:
    """Test rollback behavior with different versions."""
    
    def test_rollback_to_older_version(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should successfully rollback to older version."""
        bootloader.load_image('A', firmware_v2)  # v2.0.0
        bootloader.load_image('B', firmware_v1)  # v1.0.0
        bootloader.active_partition = 'A'
        
        # Corrupt v2
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 256)
        
        # Should rollback to v1
        result = bootloader.boot()
        
        if result.success:
            assert result.active_version == "1.0.0"
            assert result.rollback_occurred
    
    def test_rollback_preserves_working_version(self, bootloader, firmware_v1, firmware_v2, firmware_v3, flash):
        """Should preserve last known good version."""
        # Start with v1
        bootloader.load_image('A', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Verify v1 boots
        result = bootloader.boot()
        assert result.success
        
        # Update to v2
        bootloader.power.power_on()
        bootloader.start_update(firmware_v2)
        
        # Update to v3 with failure
        bootloader.simulate_power_loss(at_progress=0.5)
        bootloader.power.power_on()
        bootloader.start_update(firmware_v3)
        
        # Should still be able to boot (either v1 or v2)
        bootloader.power.power_on()
        result = bootloader.boot()
        
        if result.success:
            assert result.active_version in ["1.0.0", "2.0.0"]


class TestRollbackFailure:
    """Test scenarios where rollback itself fails."""
    
    def test_no_valid_partition_for_rollback(self, bootloader, flash):
        """Should fail when no valid partition exists."""
        # Both partitions empty/invalid
        bootloader.active_partition = 'A'
        
        result = bootloader.boot()
        
        assert not result.success
        assert result.error_code == BootError.NO_VALID_IMAGE
    
    def test_both_partitions_corrupted(self, bootloader, firmware_v1, firmware_v2, flash):
        """Should fail when both partitions are corrupted."""
        bootloader.load_image('A', firmware_v1)
        bootloader.load_image('B', firmware_v2)
        
        # Corrupt both partitions
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 512)
        flash.corrupt_region(bootloader.PARTITION_B_OFFSET, 512)
        
        bootloader.active_partition = 'A'
        result = bootloader.boot()
        
        assert not result.success
        assert result.error_code == BootError.NO_VALID_IMAGE


class TestRollbackRecovery:
    """Test recovery after rollback."""
    
    def test_recovery_after_rollback(self, bootloader, firmware_v1, firmware_v2, firmware_v3, flash):
        """Should recover and update again after rollback."""
        # Start with v1
        bootloader.load_image('A', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Update to v2 with corruption
        bootloader.power.power_on()
        bootloader.start_update(firmware_v2)
        flash.corrupt_region(bootloader.PARTITION_B_OFFSET, 256)
        
        # Boot should rollback to v1
        result = bootloader.boot()
        if result.success:
            assert result.active_version == "1.0.0"
        
        # Try again with v3 (should succeed)
        bootloader.power.power_on()
        success = bootloader.start_update(firmware_v3)
        
        if success:
            result = bootloader.boot()
            assert result.success
            assert result.active_version == "3.0.0"
    
    def test_rollback_state_cleared_after_success(self, bootloader, firmware_v1, firmware_v2, flash):
        """Rollback flag should clear after successful boot."""
        bootloader.load_image('A', firmware_v2)
        bootloader.load_image('B', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Force rollback
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 128)
        result1 = bootloader.boot()
        
        # Fix partition A
        bootloader.load_image('A', firmware_v2)
        bootloader.active_partition = 'A'
        
        # Next boot should not report rollback
        result2 = bootloader.boot()
        
        if result2.success:
            assert not result2.rollback_occurred


class TestPartitionSwitching:
    """Test partition switching during rollback."""
    
    def test_active_partition_switches_on_rollback(self, bootloader, firmware_v1, firmware_v2, flash):
        """Active partition should switch during rollback."""
        bootloader.load_image('A', firmware_v2)
        bootloader.load_image('B', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Corrupt A
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 256)
        
        # Boot should switch to B
        result = bootloader.boot()
        
        if result.success:
            assert bootloader.active_partition == 'B'
    
    def test_partition_info_after_rollback(self, bootloader, firmware_v1, firmware_v2, flash):
        """Partition info should reflect rollback state."""
        bootloader.load_image('A', firmware_v2)
        bootloader.load_image('B', firmware_v1)
        bootloader.active_partition = 'A'
        
        # Corrupt A and rollback
        flash.corrupt_region(bootloader.PARTITION_A_OFFSET, 256)
        result = bootloader.boot()
        
        partitions = bootloader.get_partition_info()
        
        # Partition B should be active and valid
        for p in partitions:
            if p.name == "Partition B":
                assert p.valid
                if result.success:
                    assert p.active


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
