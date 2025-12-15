"""Validation helper utilities."""

from typing import Tuple, Optional
import struct


def validate_version(version_string: str) -> Tuple[bool, str]:
    """
    Validate version string format.
    
    Args:
        version_string: Version string (e.g., "1.2.3")
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        parts = version_string.split('.')
        if len(parts) != 3:
            return False, "Version must have 3 parts (major.minor.patch)"
        
        for part in parts:
            value = int(part)
            if value < 0 or value > 65535:
                return False, "Version numbers must be 0-65535"
        
        return True, "Valid version"
    except ValueError:
        return False, "Version parts must be integers"


def validate_address_range(address: int, size: int, max_address: int) -> Tuple[bool, str]:
    """
    Validate memory address range.
    
    Args:
        address: Starting address
        size: Size in bytes
        max_address: Maximum valid address
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if address < 0:
        return False, "Address cannot be negative"
    
    if size <= 0:
        return False, "Size must be positive"
    
    if address + size > max_address:
        return False, f"Range exceeds maximum address (0x{max_address:X})"
    
    return True, "Valid address range"


def validate_alignment(address: int, alignment: int) -> Tuple[bool, str]:
    """
    Validate address alignment.
    
    Args:
        address: Address to check
        alignment: Required alignment (must be power of 2)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if alignment <= 0 or (alignment & (alignment - 1)) != 0:
        return False, "Alignment must be a power of 2"
    
    if address % alignment != 0:
        return False, f"Address 0x{address:X} not aligned to {alignment} bytes"
    
    return True, "Address is aligned"


def calculate_checksum(data: bytes, algorithm: str = 'crc32') -> bytes:
    """
    Calculate checksum of data.
    
    Args:
        data: Data to checksum
        algorithm: Algorithm to use ('crc32', 'sha256', 'sum8', 'sum16')
        
    Returns:
        Checksum bytes
    """
    import hashlib
    import zlib
    
    if algorithm == 'crc32':
        return struct.pack('<I', zlib.crc32(data) & 0xFFFFFFFF)
    elif algorithm == 'sha256':
        return hashlib.sha256(data).digest()
    elif algorithm == 'sum8':
        return bytes([sum(data) & 0xFF])
    elif algorithm == 'sum16':
        return struct.pack('<H', sum(data) & 0xFFFF)
    else:
        raise ValueError(f"Unknown algorithm: {algorithm}")


def verify_checksum(data: bytes, expected: bytes, algorithm: str = 'crc32') -> bool:
    """
    Verify data checksum.
    
    Args:
        data: Data to verify
        expected: Expected checksum
        algorithm: Algorithm used
        
    Returns:
        True if checksum matches
    """
    calculated = calculate_checksum(data, algorithm)
    return calculated == expected


def format_size(size_bytes: int) -> str:
    """
    Format size in human-readable form.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted string (e.g., "1.5 MB")
    """
    units = ['B', 'KB', 'MB', 'GB']
    size = float(size_bytes)
    unit_index = 0
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    return f"{size:.2f} {units[unit_index]}"


def format_duration(duration_ms: float) -> str:
    """
    Format duration in human-readable form.
    
    Args:
        duration_ms: Duration in milliseconds
        
    Returns:
        Formatted string
    """
    if duration_ms < 1000:
        return f"{duration_ms:.2f}ms"
    elif duration_ms < 60000:
        return f"{duration_ms/1000:.2f}s"
    else:
        minutes = int(duration_ms / 60000)
        seconds = (duration_ms % 60000) / 1000
        return f"{minutes}m {seconds:.1f}s"


def format_address(address: int) -> str:
    """
    Format address in hex.
    
    Args:
        address: Address value
        
    Returns:
        Formatted string (e.g., "0x08000000")
    """
    return f"0x{address:08X}"


def parse_hex_file(file_path: str) -> bytes:
    """
    Parse Intel HEX file.
    
    Args:
        file_path: Path to HEX file
        
    Returns:
        Binary data
    """
    # Simplified hex file parser
    data = bytearray()
    
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or not line.startswith(':'):
                continue
            
            # Parse record
            byte_count = int(line[1:3], 16)
            address = int(line[3:7], 16)
            record_type = int(line[7:9], 16)
            
            if record_type == 0:  # Data record
                for i in range(byte_count):
                    byte_val = int(line[9 + i*2:11 + i*2], 16)
                    data.append(byte_val)
            elif record_type == 1:  # End of file
                break
    
    return bytes(data)


class ProgressTracker:
    """Track operation progress."""
    
    def __init__(self, total: int):
        """
        Initialize progress tracker.
        
        Args:
            total: Total units of work
        """
        self.total = total
        self.current = 0
    
    def update(self, amount: int = 1):
        """Update progress."""
        self.current = min(self.current + amount, self.total)
    
    def get_progress(self) -> float:
        """Get progress as fraction (0.0 to 1.0)."""
        if self.total == 0:
            return 1.0
        return self.current / self.total
    
    def get_percentage(self) -> float:
        """Get progress as percentage (0 to 100)."""
        return self.get_progress() * 100
    
    def is_complete(self) -> bool:
        """Check if complete."""
        return self.current >= self.total
