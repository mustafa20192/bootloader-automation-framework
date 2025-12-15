"""Main bootloader simulation."""

import time
from dataclasses import dataclass
from enum import Enum
from typing import Optional, List
from .flash_memory import FlashMemory
from .image_manager import FirmwareImage, ImageType
from .power_controller import PowerController, PowerState, PowerEvent


class BootState(Enum):
    """Bootloader state."""
    INIT = "init"
    VALIDATING = "validating"
    LOADING = "loading"
    JUMPING = "jumping"
    UPDATING = "updating"
    ROLLING_BACK = "rolling_back"
    ERROR = "error"
    RUNNING = "running"


class BootError(Enum):
    """Boot error codes."""
    NONE = 0
    INVALID_HEADER = 1
    INTEGRITY_FAILURE = 2
    VERSION_MISMATCH = 3
    NO_VALID_IMAGE = 4
    POWER_LOSS = 5
    FLASH_ERROR = 6
    WATCHDOG_TIMEOUT = 7


@dataclass
class BootResult:
    """Result of a boot operation."""
    success: bool
    boot_time_ms: float
    active_version: str
    error_code: BootError
    error_message: str
    rollback_occurred: bool
    boot_count: int
    state_history: List[BootState]


@dataclass
class PartitionInfo:
    """Flash partition information."""
    name: str
    offset: int
    size: int
    active: bool
    valid: bool
    version: str


class Bootloader:
    """
    Bootloader simulation with A/B partition support.
    
    Features:
    - Dual partition (A/B) support
    - Image validation
    - Automatic rollback
    - Update mechanism
    - Power-loss recovery
    """
    
    # Partition layout (1MB flash)
    PARTITION_A_OFFSET = 0x00010000  # 64KB for bootloader itself
    PARTITION_B_OFFSET = 0x00080000  # 512KB offset
    PARTITION_SIZE = 0x00070000  # 448KB per partition
    
    # Bootloader metadata offset
    METADATA_OFFSET = 0x00000000
    METADATA_SIZE = 0x1000  # 4KB
    
    def __init__(self, flash: FlashMemory, power_controller: Optional[PowerController] = None):
        """
        Initialize bootloader.
        
        Args:
            flash: Flash memory instance
            power_controller: Power controller (creates new if None)
        """
        self.flash = flash
        self.power = power_controller or PowerController()
        
        # Bootloader state
        self.state = BootState.INIT
        self.boot_count = 0
        self.state_history = []
        
        # Partition management
        self.active_partition = 'A'  # Current active partition
        self.partition_a_valid = False
        self.partition_b_valid = False
        self.partition_a_image: Optional[FirmwareImage] = None
        self.partition_b_image: Optional[FirmwareImage] = None
        
        # Update state
        self.update_in_progress = False
        self.update_target_partition = None
        self.update_progress = 0.0
        
        # Rollback tracking
        self.rollback_count = 0
        self.max_rollback_attempts = 3
        
        # Initialize power
        self.power.power_on()
        self.power.enable_watchdog(timeout_ms=5000)
        
    def _set_state(self, new_state: BootState):
        """Update bootloader state and track history."""
        self.state = new_state
        self.state_history.append(new_state)
    
    def _get_partition_offset(self, partition: str) -> int:
        """Get offset for partition A or B."""
        return self.PARTITION_A_OFFSET if partition == 'A' else self.PARTITION_B_OFFSET
    
    def _validate_partition(self, partition: str) -> tuple[bool, Optional[FirmwareImage], str]:
        """
        Validate a partition's firmware image.
        
        Returns:
            Tuple of (is_valid, image, error_message)
        """
        offset = self._get_partition_offset(partition)
        
        try:
            # Read image from flash
            binary = self.flash.read(offset, self.PARTITION_SIZE)
            
            # Parse image
            image = FirmwareImage.from_binary(binary)
            
            # Validate header
            valid, msg = image.validate_header()
            if not valid:
                return False, None, msg
            
            # Validate integrity
            valid, msg = image.validate_integrity()
            if not valid:
                return False, None, msg
            
            return True, image, "Valid"
            
        except Exception as e:
            return False, None, str(e)
    
    def boot(self) -> BootResult:
        """
        Execute boot sequence.
        
        Returns:
            BootResult with boot status
        """
        start_time = time.time()
        self.boot_count += 1
        self.state_history.clear()
        rollback_occurred = False
        
        self._set_state(BootState.INIT)
        
        # Check power state
        if not self.power.is_powered():
            return BootResult(
                success=False,
                boot_time_ms=0,
                active_version="unknown",
                error_code=BootError.POWER_LOSS,
                error_message="System not powered",
                rollback_occurred=False,
                boot_count=self.boot_count,
                state_history=self.state_history.copy()
            )
        
        self._set_state(BootState.VALIDATING)
        self.power.feed_watchdog()
        
        # Validate active partition
        valid, image, msg = self._validate_partition(self.active_partition)
        
        if not valid:
            # Try rollback to other partition
            self._set_state(BootState.ROLLING_BACK)
            rollback_occurred = True
            
            other_partition = 'B' if self.active_partition == 'A' else 'A'
            valid, image, msg = self._validate_partition(other_partition)
            
            if valid:
                self.active_partition = other_partition
                self.rollback_count += 1
            else:
                # No valid partition found
                self._set_state(BootState.ERROR)
                return BootResult(
                    success=False,
                    boot_time_ms=(time.time() - start_time) * 1000,
                    active_version="unknown",
                    error_code=BootError.NO_VALID_IMAGE,
                    error_message="No valid firmware image found",
                    rollback_occurred=rollback_occurred,
                    boot_count=self.boot_count,
                    state_history=self.state_history.copy()
                )
        
        # Load and jump to application
        self._set_state(BootState.LOADING)
        self.power.feed_watchdog()
        
        # Simulate loading delay
        time.sleep(0.001)
        
        self._set_state(BootState.JUMPING)
        self.power.feed_watchdog()
        
        self._set_state(BootState.RUNNING)
        
        boot_time = (time.time() - start_time) * 1000
        
        return BootResult(
            success=True,
            boot_time_ms=boot_time,
            active_version=image.header.version_string,
            error_code=BootError.NONE,
            error_message="",
            rollback_occurred=rollback_occurred,
            boot_count=self.boot_count,
            state_history=self.state_history.copy()
        )
    
    def load_image(self, partition: str, image: FirmwareImage) -> bool:
        """
        Load firmware image to a partition.
        
        Args:
            partition: Target partition ('A' or 'B')
            image: Firmware image to load
            
        Returns:
            True if successful
        """
        offset = self._get_partition_offset(partition)
        
        # Erase partition
        if not self.flash.erase_range(offset, self.PARTITION_SIZE):
            return False
        
        # Write image
        self.flash.enable_write()
        binary = image.to_binary()
        
        if not self.flash.write(offset, binary):
            self.flash.disable_write()
            return False
        
        self.flash.disable_write()
        
        # Store image reference
        if partition == 'A':
            self.partition_a_image = image
            self.partition_a_valid = True
        else:
            self.partition_b_image = image
            self.partition_b_valid = True
        
        return True
    
    def start_update(self, new_image: FirmwareImage) -> bool:
        """
        Start firmware update process.
        
        Args:
            new_image: New firmware image
            
        Returns:
            True if update started successfully
        """
        # Determine target partition (inactive one)
        target = 'B' if self.active_partition == 'A' else 'A'
        
        self._set_state(BootState.UPDATING)
        self.update_in_progress = True
        self.update_target_partition = target
        self.update_progress = 0.0
        
        offset = self._get_partition_offset(target)
        binary = new_image.to_binary()
        
        # Erase target partition
        if not self.flash.erase_range(offset, self.PARTITION_SIZE):
            self.update_in_progress = False
            return False
        
        self.update_progress = 0.1
        
        # Write in chunks to simulate realistic update
        chunk_size = 4096
        self.flash.enable_write()
        
        for i in range(0, len(binary), chunk_size):
            # Check for power loss
            progress = 0.1 + 0.9 * (i / len(binary))
            if self.power.check_power_loss(progress):
                self.flash.disable_write()
                self.update_in_progress = False
                return False
            
            chunk = binary[i:i + chunk_size]
            if not self.flash.write(offset + i, chunk):
                self.flash.disable_write()
                self.update_in_progress = False
                return False
            
            self.update_progress = progress
        
        self.flash.disable_write()
        self.update_in_progress = False
        self.update_progress = 1.0
        
        # Mark new partition as active
        self.active_partition = target
        
        if target == 'A':
            self.partition_a_image = new_image
            self.partition_a_valid = True
        else:
            self.partition_b_image = new_image
            self.partition_b_valid = True
        
        return True
    
    def simulate_power_loss(self, at_progress: float):
        """
        Simulate power loss during update.
        
        Args:
            at_progress: Progress point (0.0 to 1.0) where power loss occurs
        """
        self.power.schedule_power_loss(at_progress)
    
    def corrupt_flash_region(self, offset: int, length: int):
        """
        Corrupt a flash region (for testing).
        
        Args:
            offset: Flash offset
            length: Number of bytes to corrupt
        """
        self.flash.corrupt_region(offset, length)
    
    def get_partition_info(self) -> List[PartitionInfo]:
        """
        Get information about all partitions.
        
        Returns:
            List of PartitionInfo
        """
        partitions = []
        
        # Partition A
        valid, image, _ = self._validate_partition('A')
        version = image.header.version_string if image else "unknown"
        partitions.append(PartitionInfo(
            name="Partition A",
            offset=self.PARTITION_A_OFFSET,
            size=self.PARTITION_SIZE,
            active=self.active_partition == 'A',
            valid=valid,
            version=version
        ))
        
        # Partition B
        valid, image, _ = self._validate_partition('B')
        version = image.header.version_string if image else "unknown"
        partitions.append(PartitionInfo(
            name="Partition B",
            offset=self.PARTITION_B_OFFSET,
            size=self.PARTITION_SIZE,
            active=self.active_partition == 'B',
            valid=valid,
            version=version
        ))
        
        return partitions
