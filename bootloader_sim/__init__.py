"""Bootloader simulation package."""

from .bootloader import Bootloader, BootState, BootError, BootResult, PartitionInfo
from .flash_memory import FlashMemory, FlashState
from .image_manager import FirmwareImage, ImageHeader, ImageType, HashAlgorithm
from .power_controller import PowerController, PowerState, PowerEvent

__all__ = [
    'Bootloader',
    'BootState',
    'BootError',
    'BootResult',
    'PartitionInfo',
    'FlashMemory',
    'FlashState',
    'FirmwareImage',
    'ImageHeader',
    'ImageType',
    'HashAlgorithm',
    'PowerController',
    'PowerState',
    'PowerEvent',
]

__version__ = '0.1.0'
