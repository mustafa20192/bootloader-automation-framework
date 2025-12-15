"""Flash memory simulation for bootloader testing."""

import hashlib
import struct
from typing import Optional, Tuple
from enum import Enum


class FlashState(Enum):
    """Flash memory state."""
    READY = "ready"
    BUSY = "busy"
    ERROR = "error"
    CORRUPTED = "corrupted"


class FlashMemory:
    """
    Simulates flash memory behavior for bootloader testing.
    
    Features:
    - Read/write/erase operations
    - Sector-based architecture
    - Corruption simulation
    - Wear leveling tracking
    - Power-loss simulation
    """
    
    def __init__(self, size_kb: int = 1024, sector_size_kb: int = 4, 
                 erase_value: int = 0xFF):
        """
        Initialize flash memory.
        
        Args:
            size_kb: Total flash size in kilobytes
            sector_size_kb: Sector size in kilobytes (minimum erase unit)
            erase_value: Value of erased flash (typically 0xFF)
        """
        self.size_kb = size_kb
        self.sector_size_kb = sector_size_kb
        self.sector_size = sector_size_kb * 1024
        self.total_size = size_kb * 1024
        self.erase_value = erase_value
        
        # Initialize flash with erased state
        self.memory = bytearray([erase_value] * self.total_size)
        
        # Track sector erase counts (wear leveling)
        self.num_sectors = size_kb // sector_size_kb
        self.erase_counts = [0] * self.num_sectors
        
        # State tracking
        self.state = FlashState.READY
        self.write_enabled = False
        self.corrupted_regions = []  # List of (offset, length) tuples
        
    def read(self, offset: int, length: int) -> bytes:
        """
        Read data from flash memory.
        
        Args:
            offset: Starting address
            length: Number of bytes to read
            
        Returns:
            Bytes read from memory
            
        Raises:
            ValueError: If read is out of bounds
        """
        if offset < 0 or offset + length > self.total_size:
            raise ValueError(f"Read out of bounds: offset={offset}, length={length}")
            
        return bytes(self.memory[offset:offset + length])
    
    def write(self, offset: int, data: bytes) -> bool:
        """
        Write data to flash memory.
        
        Args:
            offset: Starting address
            data: Data to write
            
        Returns:
            True if write successful, False otherwise
        """
        if not self.write_enabled:
            return False
            
        if offset < 0 or offset + len(data) > self.total_size:
            return False
            
        if self.state != FlashState.READY:
            return False
        
        # Simulate write operation
        self.state = FlashState.BUSY
        
        # Flash writes can only change 1s to 0s (without erase)
        for i, byte in enumerate(data):
            current = self.memory[offset + i]
            # Bitwise AND simulates flash write behavior
            self.memory[offset + i] = current & byte
        
        self.state = FlashState.READY
        return True
    
    def erase_sector(self, sector_index: int) -> bool:
        """
        Erase a flash sector.
        
        Args:
            sector_index: Index of sector to erase
            
        Returns:
            True if erase successful, False otherwise
        """
        if sector_index < 0 or sector_index >= self.num_sectors:
            return False
            
        if self.state != FlashState.READY:
            return False
        
        self.state = FlashState.BUSY
        
        # Calculate sector boundaries
        start = sector_index * self.sector_size
        end = start + self.sector_size
        
        # Erase sector (set to erase_value)
        self.memory[start:end] = [self.erase_value] * self.sector_size
        
        # Track wear
        self.erase_counts[sector_index] += 1
        
        self.state = FlashState.READY
        return True
    
    def erase_range(self, offset: int, length: int) -> bool:
        """
        Erase a range of flash memory (sector-aligned).
        
        Args:
            offset: Starting address (must be sector-aligned)
            length: Number of bytes to erase (must be sector-aligned)
            
        Returns:
            True if erase successful, False otherwise
        """
        # Check alignment
        if offset % self.sector_size != 0:
            return False
        if length % self.sector_size != 0:
            return False
            
        # Calculate affected sectors
        start_sector = offset // self.sector_size
        num_sectors = length // self.sector_size
        
        # Erase each sector
        for i in range(num_sectors):
            if not self.erase_sector(start_sector + i):
                return False
                
        return True
    
    def enable_write(self):
        """Enable write operations (simulates write-enable command)."""
        self.write_enabled = True
    
    def disable_write(self):
        """Disable write operations."""
        self.write_enabled = False
    
    def corrupt_region(self, offset: int, length: int, pattern: Optional[bytes] = None):
        """
        Corrupt a region of flash memory.
        
        Args:
            offset: Starting address
            length: Number of bytes to corrupt
            pattern: Corruption pattern (random if None)
        """
        if offset < 0 or offset + length > self.total_size:
            return
        
        if pattern is None:
            # Random corruption
            import random
            pattern = bytes([random.randint(0, 255) for _ in range(length)])
        else:
            # Repeat pattern to fill length
            pattern = (pattern * ((length // len(pattern)) + 1))[:length]
        
        # Apply corruption
        self.memory[offset:offset + length] = pattern
        self.corrupted_regions.append((offset, length))
    
    def is_erased(self, offset: int, length: int) -> bool:
        """
        Check if a region is in erased state.
        
        Args:
            offset: Starting address
            length: Number of bytes to check
            
        Returns:
            True if all bytes are erased (equal to erase_value)
        """
        region = self.memory[offset:offset + length]
        return all(b == self.erase_value for b in region)
    
    def get_checksum(self, offset: int, length: int) -> int:
        """
        Calculate CRC32 checksum of a region.
        
        Args:
            offset: Starting address
            length: Number of bytes
            
        Returns:
            CRC32 checksum
        """
        import zlib
        data = self.read(offset, length)
        return zlib.crc32(data) & 0xFFFFFFFF
    
    def get_hash(self, offset: int, length: int) -> str:
        """
        Calculate SHA256 hash of a region.
        
        Args:
            offset: Starting address
            length: Number of bytes
            
        Returns:
            SHA256 hash as hex string
        """
        data = self.read(offset, length)
        return hashlib.sha256(data).hexdigest()
    
    def get_wear_info(self) -> dict:
        """
        Get wear leveling information.
        
        Returns:
            Dictionary with wear statistics
        """
        return {
            "max_erase_count": max(self.erase_counts),
            "min_erase_count": min(self.erase_counts),
            "avg_erase_count": sum(self.erase_counts) / len(self.erase_counts),
            "total_erases": sum(self.erase_counts),
            "sector_counts": self.erase_counts.copy()
        }
    
    def reset(self):
        """Reset flash to erased state (chip erase)."""
        self.memory = bytearray([self.erase_value] * self.total_size)
        self.state = FlashState.READY
        self.write_enabled = False
        self.corrupted_regions.clear()
