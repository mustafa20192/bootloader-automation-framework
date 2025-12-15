"""
Example: Firmware update and rollback

Demonstrates firmware update with power loss and automatic rollback.
"""

from bootloader_sim import Bootloader, FlashMemory, FirmwareImage


def main():
    """Run firmware update example."""
    print("=" * 60)
    print("Firmware Update with Rollback Example")
    print("=" * 60)
    
    # Setup
    flash = FlashMemory(size_kb=1024)
    bootloader = Bootloader(flash)
    
    # Create initial firmware v1.0.0
    print("\n1. Creating initial firmware v1.0.0...")
    firmware_v1 = FirmwareImage.create(
        data=b'\x11\x22\x33\x44' * 1024,
        version=(1, 0, 0)
    )
    bootloader.load_image('A', firmware_v1)
    bootloader.active_partition = 'A'
    
    # Boot with v1.0.0
    print("\n2. Booting with v1.0.0...")
    result = bootloader.boot()
    print(f"   ✓ Booted successfully: {result.active_version}")
    
    # Create new firmware v2.0.0
    print("\n3. Creating new firmware v2.0.0...")
    firmware_v2 = FirmwareImage.create(
        data=b'\xAA\xBB\xCC\xDD' * 1024,
        version=(2, 0, 0)
    )
    
    # Attempt update with power loss at 50%
    print("\n4. Attempting update to v2.0.0...")
    print("   (Simulating power loss at 50% progress)")
    bootloader.simulate_power_loss(at_progress=0.5)
    bootloader.power.power_on()
    
    success = bootloader.start_update(firmware_v2)
    if success:
        print("   ✗ Update unexpectedly succeeded")
    else:
        print("   ✓ Update failed as expected (power loss)")
    
    # Try to boot - should rollback to v1.0.0
    print("\n5. Attempting boot after failed update...")
    bootloader.power.power_on()
    result = bootloader.boot()
    
    if result.success:
        print(f"   ✓ Boot successful after rollback")
        print(f"   Active version: {result.active_version}")
        print(f"   Rollback occurred: {result.rollback_occurred}")
    else:
        print(f"   ✗ Boot failed: {result.error_message}")
    
    # Retry update without power loss
    print("\n6. Retrying update to v2.0.0...")
    print("   (No power loss this time)")
    bootloader.power.power_on()
    
    success = bootloader.start_update(firmware_v2)
    if success:
        print("   ✓ Update completed successfully")
    else:
        print("   ✗ Update failed")
        return
    
    # Boot with new version
    print("\n7. Booting with updated firmware...")
    result = bootloader.boot()
    print(f"   ✓ Boot successful: {result.active_version}")
    print(f"   Boot time: {result.boot_time_ms:.2f}ms")
    
    # Show final partition state
    print("\n8. Final Partition State:")
    partitions = bootloader.get_partition_info()
    for p in partitions:
        status = "✓" if p.valid else "✗"
        active = " [ACTIVE]" if p.active else ""
        print(f"   {status} {p.name}: {p.version}{active}")
    
    print("\n" + "=" * 60)
    print("Update and rollback example completed!")
    print("=" * 60)


if __name__ == '__main__':
    main()
