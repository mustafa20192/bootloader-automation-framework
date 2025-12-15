# Architecture Overview

## System Design

The Bootloader Firmware Automation Framework is designed with modularity, testability, and real-world applicability in mind.

## Core Components

### 1. Flash Memory Simulation (`flash_memory.py`)

Simulates physical flash memory behavior:
- **Sector-based architecture**: Mimics real flash with erasable sectors
- **Read/Write/Erase operations**: Full flash operation support
- **Wear leveling tracking**: Monitors erase counts per sector
- **Corruption simulation**: Inject faults for testing
- **State management**: Tracks flash state (ready, busy, error)

**Key Features**:
- Configurable size and sector layout
- CRC32 and SHA256 checksum calculation
- Erased state verification
- Write-enable protection

### 2. Image Manager (`image_manager.py`)

Handles firmware image structure and validation:
- **Image Header**: Magic number, version, size, hash, metadata
- **Image Creation**: Generate images with proper headers
- **Validation**: Header and integrity checking
- **Serialization**: Binary format support

**Image Header Structure** (128 bytes):
```
Offset  Size  Field
0x00    4     Magic number (0xFEEDC0DE)
0x04    2     Version major
0x06    2     Version minor
0x08    2     Version patch
0x0A    4     Image size
0x0E    4     Load address
0x12    4     Entry point
0x16    4     Image type
0x1A    4     Hash algorithm
0x1E    4     Hash length
0x22    32    Hash value
0x42    4     Timestamp
0x46    4     Flags
0x4A    32    Reserved
```

### 3. Power Controller (`power_controller.py`)

Simulates power-related events:
- **Power states**: ON, OFF, BROWNOUT, RESETTING
- **Power events**: Power-on, power-off, reset, brownout
- **Watchdog timer**: Configurable timeout and feed mechanism
- **Power loss scheduling**: Inject power loss at specific progress points

### 4. Bootloader (`bootloader.py`)

Main bootloader logic with A/B partition support:
- **Dual partitions**: A/B partition scheme for redundancy
- **Boot sequence**: INIT → VALIDATING → LOADING → JUMPING → RUNNING
- **Update mechanism**: Write to inactive partition, switch on success
- **Automatic rollback**: Fall back to last known good partition
- **State tracking**: Full state history for debugging

**Memory Layout** (1MB flash):
```
0x00000000 - 0x00000FFF : Metadata (4KB)
0x00010000 - 0x0007FFFF : Partition A (448KB)
0x00080000 - 0x000EFFFF : Partition B (448KB)
```

## Boot Sequence

```
┌─────────────┐
│    INIT     │  Initialize hardware, check power
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ VALIDATING  │  Validate active partition image
└──────┬──────┘
       │
       ├─ Valid ────────┐
       │                ▼
       │         ┌─────────────┐
       │         │   LOADING   │  Load image to memory
       │         └──────┬──────┘
       │                │
       │                ▼
       │         ┌─────────────┐
       │         │   JUMPING   │  Jump to entry point
       │         └──────┬──────┘
       │                │
       │                ▼
       │         ┌─────────────┐
       │         │   RUNNING   │  Application executing
       │         └─────────────┘
       │
       └─ Invalid ─────┐
                       ▼
                ┌─────────────┐
                │ROLLING BACK │  Try backup partition
                └──────┬──────┘
                       │
                       ├─ Success ──> LOADING
                       │
                       └─ Failure ──> ERROR
```

## Update Process

```
1. Start Update
   │
   ├─ Determine target partition (inactive)
   │
   ├─ Erase target partition
   │
   ├─ Write new image in chunks
   │  │
   │  └─ Check for power loss at each chunk
   │     │
   │     ├─ Power loss ──> Abort update
   │     │                 Old partition still valid
   │     │
   │     └─ Continue ────> Next chunk
   │
   ├─ Verify write success
   │
   └─ Switch active partition
```

## Rollback Mechanism

```
Boot Attempt
│
├─ Validate active partition
│  │
│  ├─ Valid ──────────────> Boot successful
│  │
│  └─ Invalid ─────────────> Try rollback
│                            │
│                            ├─ Validate backup partition
│                            │  │
│                            │  ├─ Valid ──> Switch & boot
│                            │  │
│                            │  └─ Invalid ─> FAIL
│                            │
│                            └─ Track rollback count
```

## Error Handling

The framework provides comprehensive error codes:
- `NONE`: No error
- `INVALID_HEADER`: Image header validation failed
- `INTEGRITY_FAILURE`: Hash/CRC mismatch
- `VERSION_MISMATCH`: Incompatible version
- `NO_VALID_IMAGE`: No bootable partition found
- `POWER_LOSS`: Power failure during operation
- `FLASH_ERROR`: Flash operation failure
- `WATCHDOG_TIMEOUT`: Watchdog timer expired

## Testing Strategy

### Unit Tests
- Individual component validation
- Edge case coverage
- Boundary condition testing

### Integration Tests
- Component interaction validation
- Full boot sequence testing
- Update and rollback scenarios

### Stress Tests
- Multiple power loss events
- Rapid update cycles
- Extreme corruption scenarios

## Extension Points

The architecture supports easy extension:
1. **Custom hash algorithms**: Add to `HashAlgorithm` enum
2. **Additional image types**: Extend `ImageType` enum
3. **Hardware interfaces**: Subclass `FlashMemory` for real hardware
4. **Custom bootloaders**: Extend `Bootloader` class
5. **Platform-specific metadata**: Use reserved header fields

## Performance Considerations

- **Boot time**: Target <100ms for typical images
- **Update time**: Depends on image size, ~1s per 100KB
- **Flash wear**: Wear leveling tracks erase counts
- **Memory footprint**: Configurable flash size, minimal runtime overhead
