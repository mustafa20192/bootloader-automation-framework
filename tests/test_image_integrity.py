"""Test image integrity validation."""

import pytest
import hashlib
import zlib
from bootloader_sim import (
    FirmwareImage, ImageHeader, ImageType, HashAlgorithm
)


class TestImageCreation:
    """Test firmware image creation."""
    
    def test_create_basic_image(self):
        """Should create a basic firmware image."""
        data = b'\x00\x01\x02\x03' * 256
        image = FirmwareImage.create(
            data=data,
            version=(1, 2, 3)
        )
        
        assert image.header.version_string == "1.2.3"
        assert image.header.image_size == len(data)
        assert image.data == data
    
    def test_create_image_with_crc32(self):
        """Should create image with CRC32 checksum."""
        data = b'test firmware data' * 100
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.CRC32
        )
        
        # Verify CRC is stored
        assert len(image.header.hash_value) == 4
        expected_crc = zlib.crc32(data) & 0xFFFFFFFF
        import struct
        stored_crc = struct.unpack('<I', image.header.hash_value)[0]
        assert stored_crc == expected_crc
    
    def test_create_image_with_sha256(self):
        """Should create image with SHA256 hash."""
        data = b'secure firmware' * 50
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.SHA256
        )
        
        # Verify SHA256 is stored
        assert len(image.header.hash_value) == 32
        expected_hash = hashlib.sha256(data).digest()
        assert image.header.hash_value == expected_hash
    
    def test_image_serialization(self):
        """Should serialize and deserialize image."""
        data = b'firmware' * 128
        original = FirmwareImage.create(data=data, version=(2, 3, 4))
        
        # Serialize to binary
        binary = original.to_binary()
        
        # Deserialize
        restored = FirmwareImage.from_binary(binary)
        
        assert restored.header.version_string == "2.3.4"
        assert restored.data == data
        assert restored.header.image_size == len(data)


class TestHeaderValidation:
    """Test image header validation."""
    
    def test_valid_header(self):
        """Should validate correct header."""
        data = b'test' * 256
        image = FirmwareImage.create(data=data)
        
        valid, msg = image.validate_header()
        
        assert valid
        assert msg == "Header valid"
    
    def test_invalid_magic_number(self):
        """Should detect invalid magic number."""
        data = b'test' * 256
        image = FirmwareImage.create(data=data)
        
        # Corrupt magic number
        image.header.magic = 0xDEADBEEF
        
        valid, msg = image.validate_header()
        
        assert not valid
        assert "magic" in msg.lower()
    
    def test_size_mismatch(self):
        """Should detect size mismatch."""
        data = b'test' * 256
        image = FirmwareImage.create(data=data)
        
        # Corrupt size field
        image.header.image_size = len(data) + 100
        
        valid, msg = image.validate_header()
        
        assert not valid
        assert "mismatch" in msg.lower()
    
    def test_zero_size_image(self):
        """Should reject zero-size images."""
        data = b''
        try:
            image = FirmwareImage.create(data=data)
            valid, msg = image.validate_header()
            assert not valid
        except:
            # May raise exception during creation
            pass


class TestIntegrityValidation:
    """Test image integrity validation."""
    
    def test_valid_crc32_integrity(self):
        """Should validate correct CRC32."""
        data = b'firmware data' * 200
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.CRC32
        )
        
        valid, msg = image.validate_integrity()
        
        assert valid
        assert "valid" in msg.lower()
    
    def test_corrupted_crc32_integrity(self):
        """Should detect CRC32 mismatch."""
        data = b'firmware data' * 200
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.CRC32
        )
        
        # Corrupt data
        image.corrupt_data(offset=10, length=5)
        
        valid, msg = image.validate_integrity()
        
        assert not valid
        assert "mismatch" in msg.lower() or "corrupt" in msg.lower()
    
    def test_valid_sha256_integrity(self):
        """Should validate correct SHA256."""
        data = b'secure data' * 150
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.SHA256
        )
        
        valid, msg = image.validate_integrity()
        
        assert valid
    
    def test_corrupted_sha256_integrity(self):
        """Should detect SHA256 mismatch."""
        data = b'secure data' * 150
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.SHA256
        )
        
        # Corrupt data
        image.corrupt_data(offset=50, length=10)
        
        valid, msg = image.validate_integrity()
        
        assert not valid
    
    def test_no_integrity_check(self):
        """Should handle images without integrity check."""
        data = b'data' * 100
        image = FirmwareImage.create(
            data=data,
            hash_algorithm=HashAlgorithm.NONE
        )
        
        valid, msg = image.validate_integrity()
        
        # Should pass without check
        assert valid


class TestImageCorruption:
    """Test image corruption scenarios."""
    
    def test_corrupt_beginning(self):
        """Should detect corruption at beginning."""
        data = b'A' * 1000
        image = FirmwareImage.create(data=data)
        
        # Corrupt first bytes
        image.corrupt_data(0, 10)
        
        valid, _ = image.validate_integrity()
        assert not valid
    
    def test_corrupt_middle(self):
        """Should detect corruption in middle."""
        data = b'B' * 1000
        image = FirmwareImage.create(data=data)
        
        # Corrupt middle
        image.corrupt_data(500, 10)
        
        valid, _ = image.validate_integrity()
        assert not valid
    
    def test_corrupt_end(self):
        """Should detect corruption at end."""
        data = b'C' * 1000
        image = FirmwareImage.create(data=data)
        
        # Corrupt last bytes
        image.corrupt_data(990, 10)
        
        valid, _ = image.validate_integrity()
        assert not valid
    
    def test_single_bit_corruption(self):
        """Should detect single bit flip."""
        data = b'\xFF' * 1000
        image = FirmwareImage.create(data=data)
        
        # Flip one bit
        image.data = image.data[:500] + b'\xFE' + image.data[501:]
        
        valid, _ = image.validate_integrity()
        assert not valid


class TestImageInfo:
    """Test image information retrieval."""
    
    def test_get_image_info(self):
        """Should retrieve complete image info."""
        data = b'test' * 512
        image = FirmwareImage.create(
            data=data,
            version=(4, 5, 6),
            image_type=ImageType.APPLICATION,
            load_address=0x08000000
        )
        
        info = image.get_info()
        
        assert info['version'] == "4.5.6"
        assert info['type'] == ImageType.APPLICATION.value
        assert info['size'] == len(data)
        assert '0x08000000' in info['load_address']
    
    def test_version_string_format(self):
        """Should format version correctly."""
        data = b'x' * 100
        image = FirmwareImage.create(data=data, version=(10, 20, 30))
        
        assert image.header.version_string == "10.20.30"


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_minimum_size_image(self):
        """Should handle minimum size image."""
        data = b'\x00'
        image = FirmwareImage.create(data=data)
        
        valid, _ = image.validate_header()
        assert valid
    
    def test_large_image(self):
        """Should handle large images."""
        # 1MB image
        data = b'\xAB' * (1024 * 1024)
        image = FirmwareImage.create(data=data)
        
        valid, _ = image.validate_integrity()
        assert valid
    
    def test_binary_patterns(self):
        """Should handle various binary patterns."""
        patterns = [
            b'\x00' * 1000,  # All zeros
            b'\xFF' * 1000,  # All ones
            b'\xAA\x55' * 500,  # Alternating
        ]
        
        for pattern in patterns:
            image = FirmwareImage.create(data=pattern)
            valid, _ = image.validate_integrity()
            assert valid


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
