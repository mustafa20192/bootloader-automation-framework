"""Firmware image management and validation."""

import hashlib
import struct
import zlib
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum


class ImageType(Enum):
    """Firmware image type."""
    BOOTLOADER = "bootloader"
    APPLICATION = "application"
    COMBINED = "combined"


class HashAlgorithm(Enum):
    """Supported hash algorithms."""
    CRC32 = "crc32"
    SHA256 = "sha256"
    NONE = "none"


@dataclass
class ImageHeader:
    """Firmware image header structure."""
    magic: int  # Magic number for validation
    version_major: int
    version_minor: int
    version_patch: int
    image_size: int  # Size of firmware in bytes
    load_address: int  # Where to load in memory
    entry_point: int  # Execution start address
    image_type: ImageType
    hash_algorithm: HashAlgorithm
    hash_value: bytes  # Hash/CRC of image data
    timestamp: int  # Build timestamp
    flags: int  # Additional flags
    reserved: bytes = b'\x00' * 32  # Reserved for future use
    
    # Standard header size: I(4) + H(2)*3 + I(4)*7 + 32 + I(4) + 32 = 104 bytes
    HEADER_SIZE = 104
    MAGIC_NUMBER = 0xFEEDC0DE
    
    @property
    def version_string(self) -> str:
        """Get version as string."""
        return f"{self.version_major}.{self.version_minor}.{self.version_patch}"
    
    def to_bytes(self) -> bytes:
        """Serialize header to bytes."""
        return struct.pack(
            '<IHHIIIIIII32sI32s',
            self.magic,
            self.version_major,
            self.version_minor,
            self.version_patch,
            self.image_size,
            self.load_address,
            self.entry_point,
            list(ImageType).index(self.image_type),
            list(HashAlgorithm).index(self.hash_algorithm),
            len(self.hash_value),
            self.hash_value.ljust(32, b'\x00'),
            self.timestamp,
            self.reserved
        )
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'ImageHeader':
        """Deserialize header from bytes."""
        if len(data) < cls.HEADER_SIZE:
            raise ValueError("Insufficient data for header")
        
        unpacked = struct.unpack('<IHHIIIIIII32sI32s', data[:cls.HEADER_SIZE])
        
        hash_len = unpacked[9]
        hash_value = unpacked[10][:hash_len]
        
        return cls(
            magic=unpacked[0],
            version_major=unpacked[1],
            version_minor=unpacked[2],
            version_patch=unpacked[3],
            image_size=unpacked[4],
            load_address=unpacked[5],
            entry_point=unpacked[6],
            image_type=list(ImageType)[unpacked[7]],
            hash_algorithm=list(HashAlgorithm)[unpacked[8]],
            hash_value=hash_value,
            timestamp=unpacked[11],
            flags=0,
            reserved=unpacked[12]
        )


class FirmwareImage:
    """
    Firmware image with header and data.
    
    Handles image creation, validation, and manipulation.
    """
    
    def __init__(self, header: ImageHeader, data: bytes):
        """
        Initialize firmware image.
        
        Args:
            header: Image header
            data: Firmware binary data
        """
        self.header = header
        self.data = data
        
    @classmethod
    def create(cls, data: bytes, version: tuple = (1, 0, 0),
               image_type: ImageType = ImageType.APPLICATION,
               hash_algorithm: HashAlgorithm = HashAlgorithm.CRC32,
               load_address: int = 0x08000000,
               entry_point: int = 0x08000000) -> 'FirmwareImage':
        """
        Create a firmware image with header.
        
        Args:
            data: Firmware binary data
            version: Version tuple (major, minor, patch)
            image_type: Type of firmware image
            hash_algorithm: Hash algorithm to use
            load_address: Load address in memory
            entry_point: Execution entry point
            
        Returns:
            FirmwareImage instance
        """
        import time
        
        # Calculate hash
        if hash_algorithm == HashAlgorithm.CRC32:
            hash_value = struct.pack('<I', zlib.crc32(data) & 0xFFFFFFFF)
        elif hash_algorithm == HashAlgorithm.SHA256:
            hash_value = hashlib.sha256(data).digest()
        else:
            hash_value = b''
        
        # Create header
        header = ImageHeader(
            magic=ImageHeader.MAGIC_NUMBER,
            version_major=version[0],
            version_minor=version[1],
            version_patch=version[2],
            image_size=len(data),
            load_address=load_address,
            entry_point=entry_point,
            image_type=image_type,
            hash_algorithm=hash_algorithm,
            hash_value=hash_value,
            timestamp=int(time.time()),
            flags=0
        )
        
        return cls(header, data)
    
    @classmethod
    def from_binary(cls, binary: bytes) -> 'FirmwareImage':
        """
        Load firmware image from binary blob.
        
        Args:
            binary: Complete binary including header
            
        Returns:
            FirmwareImage instance
        """
        header = ImageHeader.from_bytes(binary)
        data = binary[ImageHeader.HEADER_SIZE:ImageHeader.HEADER_SIZE + header.image_size]
        return cls(header, data)
    
    def to_binary(self) -> bytes:
        """
        Serialize complete image to binary.
        
        Returns:
            Binary blob with header and data
        """
        return self.header.to_bytes() + self.data
    
    def validate_header(self) -> tuple[bool, str]:
        """
        Validate image header.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if self.header.magic != ImageHeader.MAGIC_NUMBER:
            return False, f"Invalid magic number: 0x{self.header.magic:08X}"
        
        if self.header.image_size != len(self.data):
            return False, f"Size mismatch: header={self.header.image_size}, actual={len(self.data)}"
        
        if self.header.image_size == 0:
            return False, "Image size cannot be zero"
        
        return True, "Header valid"
    
    def validate_integrity(self) -> tuple[bool, str]:
        """
        Validate image data integrity using hash.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # First validate header
        valid, msg = self.validate_header()
        if not valid:
            return False, msg
        
        # Calculate hash based on algorithm
        if self.header.hash_algorithm == HashAlgorithm.CRC32:
            calculated = struct.pack('<I', zlib.crc32(self.data) & 0xFFFFFFFF)
        elif self.header.hash_algorithm == HashAlgorithm.SHA256:
            calculated = hashlib.sha256(self.data).digest()
        elif self.header.hash_algorithm == HashAlgorithm.NONE:
            return True, "No integrity check configured"
        else:
            return False, f"Unknown hash algorithm: {self.header.hash_algorithm}"
        
        # Compare hashes
        if calculated != self.header.hash_value:
            return False, "Hash mismatch - image corrupted"
        
        return True, "Image integrity valid"
    
    def corrupt_data(self, offset: int, length: int):
        """
        Corrupt image data (for testing).
        
        Args:
            offset: Offset into image data
            length: Number of bytes to corrupt
        """
        if offset < 0 or offset + length > len(self.data):
            raise ValueError("Corruption range out of bounds")
        
        import random
        corruption = bytes([random.randint(0, 255) for _ in range(length)])
        self.data = self.data[:offset] + corruption + self.data[offset + length:]
    
    def get_info(self) -> dict:
        """
        Get image information.
        
        Returns:
            Dictionary with image details
        """
        return {
            "version": self.header.version_string,
            "type": self.header.image_type.value,
            "size": self.header.image_size,
            "load_address": f"0x{self.header.load_address:08X}",
            "entry_point": f"0x{self.header.entry_point:08X}",
            "hash_algorithm": self.header.hash_algorithm.value,
            "timestamp": self.header.timestamp
        }
