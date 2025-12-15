"""
Example: Basic boot validation

Demonstrates basic bootloader boot sequence validation.
"""

from bootloader_sim import Bootloader, FlashMemory, FirmwareImage


def main():
    """Run basic boot example."""
    print("=" * 60)
    print("Bootloader Boot Sequence Example")
    print("=" * 60)
    
    # 1. Create flash memory (1MB)
    print("\n1. Initializing flash memory (1MB)...")
    flash = FlashMemory(size_kb=1024, sector_size_kb=4)
    print(f"   Flash size: {flash.total_size} bytes")
    print(f"   Sector size: {flash.sector_size} bytes")
    
    # 2. Create bootloader
    print("\n2. Initializing bootloader...")
    bootloader = Bootloader(flash)
    print("   Bootloader initialized")
    
    # 3. Create firmware image
    print("\n3. Creating firmware image v1.0.0...")
    firmware_data = b'\x00\x01\x02\x03\x04\x05\x06\x07' * 512  # 4KB
    firmware = FirmwareImage.create(
        data=firmware_data,
        version=(1, 0, 0)
    )
    print(f"   Image created: {firmware.header.version_string}")
    print(f"   Image size: {firmware.header.image_size} bytes")
    
    # 4. Load firmware to partition A
    print("\n4. Loading firmware to partition A...")
    success = bootloader.load_image('A', firmware)
    if success:
        print("   ✓ Firmware loaded successfully")
    else:
        print("   ✗ Firmware load failed")
        return
    
    # 5. Boot from partition A
    print("\n5. Booting system...")
    result = bootloader.boot()
    
    # 6. Display results
    print("\n6. Boot Results:")
    print(f"   Success: {result.success}")
    print(f"   Version: {result.active_version}")
    print(f"   Boot time: {result.boot_time_ms:.2f}ms")
    print(f"   Rollback occurred: {result.rollback_occurred}")
    print(f"   Error code: {result.error_code.name}")
    print(f"   State transitions: {' → '.join([s.value for s in result.state_history])}")
    
    # 7. Show partition info
    print("\n7. Partition Information:")
    partitions = bootloader.get_partition_info()
    for p in partitions:
        status = "✓ Valid" if p.valid else "✗ Invalid"
        active = " [ACTIVE]" if p.active else ""
        print(f"   {p.name}: {status}, Version: {p.version}{active}")
    
    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == '__main__':
    main()
