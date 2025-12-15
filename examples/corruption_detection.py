"""
Example: Image corruption detection

Demonstrates how the bootloader detects and handles corrupted firmware images.
"""

from bootloader_sim import Bootloader, FlashMemory, FirmwareImage, BootError


def main():
    """Run corruption detection example."""
    print("=" * 60)
    print("Image Corruption Detection Example")
    print("=" * 60)
    
    # Setup
    flash = FlashMemory(size_kb=1024)
    bootloader = Bootloader(flash)
    
    # Create and load valid firmware
    print("\n1. Creating valid firmware v1.0.0...")
    firmware = FirmwareImage.create(
        data=b'\xFF\xEE\xDD\xCC' * 512,
        version=(1, 0, 0)
    )
    
    # Validate before corruption
    print("\n2. Validating image integrity...")
    valid, msg = firmware.validate_integrity()
    print(f"   Before corruption: {valid} - {msg}")
    
    # Load to bootloader
    bootloader.load_image('A', firmware)
    
    # Boot successfully
    print("\n3. First boot (valid image)...")
    result = bootloader.boot()
    print(f"   ✓ Boot successful: {result.active_version}")
    
    # Corrupt the flash
    print("\n4. Corrupting flash memory...")
    offset = bootloader.PARTITION_A_OFFSET + 256
    length = 128
    print(f"   Corrupting {length} bytes at offset 0x{offset:X}")
    bootloader.corrupt_flash_region(offset, length)
    
    # Try to boot with corrupted image
    print("\n5. Attempting boot with corrupted image...")
    result = bootloader.boot()
    
    if result.success:
        print(f"   ✗ Boot unexpectedly succeeded")
    else:
        print(f"   ✓ Boot failed as expected")
        print(f"   Error code: {result.error_code.name}")
        print(f"   Error message: {result.error_message}")
    
    # Load backup firmware to partition B
    print("\n6. Loading backup firmware to partition B...")
    backup_firmware = FirmwareImage.create(
        data=b'\x11\x22\x33\x44' * 512,
        version=(1, 0, 0)
    )
    bootloader.load_image('B', backup_firmware)
    
    # Boot with corrupted A, should rollback to B
    print("\n7. Booting with rollback to partition B...")
    bootloader.active_partition = 'A'  # Try A first
    result = bootloader.boot()
    
    if result.success:
        print(f"   ✓ Boot successful after rollback")
        print(f"   Active version: {result.active_version}")
        print(f"   Rollback occurred: {result.rollback_occurred}")
        print(f"   Active partition: {bootloader.active_partition}")
    else:
        print(f"   ✗ Boot failed even with backup")
    
    # Show partition status
    print("\n8. Partition Status:")
    partitions = bootloader.get_partition_info()
    for p in partitions:
        status = "✓ Valid" if p.valid else "✗ Corrupted"
        active = " [ACTIVE]" if p.active else ""
        print(f"   {status} {p.name}: {p.version}{active}")
    
    # Demonstrate different hash algorithms
    print("\n9. Testing different hash algorithms...")
    
    data = b'test firmware data' * 100
    
    # CRC32
    img_crc = FirmwareImage.create(data=data, version=(1, 0, 0))
    valid, msg = img_crc.validate_integrity()
    print(f"   CRC32: {valid}")
    
    # SHA256
    from bootloader_sim import HashAlgorithm
    img_sha = FirmwareImage.create(
        data=data, 
        version=(1, 0, 1),
        hash_algorithm=HashAlgorithm.SHA256
    )
    valid, msg = img_sha.validate_integrity()
    print(f"   SHA256: {valid}")
    
    # Corrupt and retest
    img_sha.corrupt_data(50, 10)
    valid, msg = img_sha.validate_integrity()
    print(f"   SHA256 (after corruption): {valid}")
    
    print("\n" + "=" * 60)
    print("Corruption detection example completed!")
    print("=" * 60)


if __name__ == '__main__':
    main()
