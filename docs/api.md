# API Reference

## Bootloader Module

### Bootloader Class

```python
class Bootloader:
    """Main bootloader with A/B partition support."""
```

#### Constructor

```python
def __init__(self, flash: FlashMemory, power_controller: Optional[PowerController] = None)
```

**Parameters**:
- `flash`: FlashMemory instance
- `power_controller`: Optional PowerController (creates new if None)

#### Methods

##### boot()

```python
def boot(self) -> BootResult
```

Execute boot sequence.

**Returns**: `BootResult` with boot status

##### load_image()

```python
def load_image(self, partition: str, image: FirmwareImage) -> bool
```

Load firmware image to partition.

**Parameters**:
- `partition`: Target partition ('A' or 'B')
- `image`: FirmwareImage to load

**Returns**: True if successful

##### start_update()

```python
def start_update(self, new_image: FirmwareImage) -> bool
```

Start firmware update process.

**Parameters**:
- `new_image`: New firmware image

**Returns**: True if update completed successfully

##### simulate_power_loss()

```python
def simulate_power_loss(self, at_progress: float)
```

Simulate power loss during update.

**Parameters**:
- `at_progress`: Progress point (0.0 to 1.0) where power loss occurs

##### get_partition_info()

```python
def get_partition_info(self) -> List[PartitionInfo]
```

Get information about all partitions.

**Returns**: List of PartitionInfo objects

---

## Flash Memory Module

### FlashMemory Class

```python
class FlashMemory:
    """Simulates flash memory behavior."""
```

#### Constructor

```python
def __init__(self, size_kb: int = 1024, sector_size_kb: int = 4, erase_value: int = 0xFF)
```

**Parameters**:
- `size_kb`: Total flash size in kilobytes
- `sector_size_kb`: Sector size in kilobytes
- `erase_value`: Value of erased flash (typically 0xFF)

#### Methods

##### read()

```python
def read(self, offset: int, length: int) -> bytes
```

Read data from flash memory.

##### write()

```python
def write(self, offset: int, data: bytes) -> bool
```

Write data to flash memory.

##### erase_sector()

```python
def erase_sector(self, sector_index: int) -> bool
```

Erase a flash sector.

##### get_checksum()

```python
def get_checksum(self, offset: int, length: int) -> int
```

Calculate CRC32 checksum of a region.

##### get_hash()

```python
def get_hash(self, offset: int, length: int) -> str
```

Calculate SHA256 hash of a region.

---

## Image Manager Module

### FirmwareImage Class

```python
class FirmwareImage:
    """Firmware image with header and data."""
```

#### Class Methods

##### create()

```python
@classmethod
def create(cls, data: bytes, version: tuple = (1, 0, 0),
           image_type: ImageType = ImageType.APPLICATION,
           hash_algorithm: HashAlgorithm = HashAlgorithm.CRC32,
           load_address: int = 0x08000000,
           entry_point: int = 0x08000000) -> 'FirmwareImage'
```

Create a firmware image with header.

##### from_binary()

```python
@classmethod
def from_binary(cls, binary: bytes) -> 'FirmwareImage'
```

Load firmware image from binary blob.

#### Instance Methods

##### validate_header()

```python
def validate_header(self) -> tuple[bool, str]
```

Validate image header.

**Returns**: Tuple of (is_valid, error_message)

##### validate_integrity()

```python
def validate_integrity(self) -> tuple[bool, str]
```

Validate image data integrity using hash.

**Returns**: Tuple of (is_valid, error_message)

##### to_binary()

```python
def to_binary(self) -> bytes
```

Serialize complete image to binary.

---

## Power Controller Module

### PowerController Class

```python
class PowerController:
    """Simulates power control and power-loss scenarios."""
```

#### Methods

##### power_on()

```python
def power_on(self) -> PowerEvent
```

Power on the system.

##### power_off()

```python
def power_off(self) -> PowerEvent
```

Power off the system.

##### reset()

```python
def reset(self) -> PowerEvent
```

Reset the system.

##### enable_watchdog()

```python
def enable_watchdog(self, timeout_ms: int = 1000)
```

Enable watchdog timer.

##### feed_watchdog()

```python
def feed_watchdog()
```

Reset watchdog counter.

---

## Data Structures

### BootResult

```python
@dataclass
class BootResult:
    success: bool
    boot_time_ms: float
    active_version: str
    error_code: BootError
    error_message: str
    rollback_occurred: bool
    boot_count: int
    state_history: List[BootState]
```

### PartitionInfo

```python
@dataclass
class PartitionInfo:
    name: str
    offset: int
    size: int
    active: bool
    valid: bool
    version: str
```

### ImageHeader

```python
@dataclass
class ImageHeader:
    magic: int
    version_major: int
    version_minor: int
    version_patch: int
    image_size: int
    load_address: int
    entry_point: int
    image_type: ImageType
    hash_algorithm: HashAlgorithm
    hash_value: bytes
    timestamp: int
    flags: int
```

---

## Enumerations

### BootState

```python
class BootState(Enum):
    INIT = "init"
    VALIDATING = "validating"
    LOADING = "loading"
    JUMPING = "jumping"
    UPDATING = "updating"
    ROLLING_BACK = "rolling_back"
    ERROR = "error"
    RUNNING = "running"
```

### BootError

```python
class BootError(Enum):
    NONE = 0
    INVALID_HEADER = 1
    INTEGRITY_FAILURE = 2
    VERSION_MISMATCH = 3
    NO_VALID_IMAGE = 4
    POWER_LOSS = 5
    FLASH_ERROR = 6
    WATCHDOG_TIMEOUT = 7
```

### ImageType

```python
class ImageType(Enum):
    BOOTLOADER = "bootloader"
    APPLICATION = "application"
    COMBINED = "combined"
```

### HashAlgorithm

```python
class HashAlgorithm(Enum):
    CRC32 = "crc32"
    SHA256 = "sha256"
    NONE = "none"
```

---

## Usage Examples

### Basic Boot

```python
from bootloader_sim import Bootloader, FlashMemory, FirmwareImage

flash = FlashMemory(size_kb=1024)
bootloader = Bootloader(flash)

firmware = FirmwareImage.create(
    data=b'\x00\x01\x02\x03' * 1024,
    version=(1, 0, 0)
)

bootloader.load_image('A', firmware)
result = bootloader.boot()

print(f"Boot success: {result.success}")
print(f"Version: {result.active_version}")
```

### Firmware Update

```python
new_firmware = FirmwareImage.create(
    data=b'\xAA\xBB\xCC\xDD' * 1024,
    version=(2, 0, 0)
)

success = bootloader.start_update(new_firmware)
if success:
    result = bootloader.boot()
    print(f"Updated to: {result.active_version}")
```

### Power Loss Simulation

```python
bootloader.simulate_power_loss(at_progress=0.5)
bootloader.power.power_on()
success = bootloader.start_update(new_firmware)
# Update will fail at 50% progress
```
