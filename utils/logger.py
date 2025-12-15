"""Logging infrastructure for bootloader testing."""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
import json


class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output."""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'
    }
    
    def format(self, record):
        """Format log record with colors."""
        log_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        record.levelname = f"{log_color}{record.levelname}{self.COLORS['RESET']}"
        return super().format(record)


class TestLogger:
    """
    Test logging manager for bootloader testing.
    
    Features:
    - Console and file logging
    - JSON structured logs
    - Test result tracking
    - Colored output
    """
    
    def __init__(self, name: str = "bootloader_test", log_dir: str = "logs"):
        """
        Initialize test logger.
        
        Args:
            name: Logger name
            log_dir: Directory for log files
        """
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()
        
        # Console handler with colors
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = ColoredFormatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (detailed)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = self.log_dir / f"{name}_{timestamp}.log"
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
        
        # JSON log file
        self.json_log_file = self.log_dir / f"{name}_{timestamp}.json"
        self.json_logs = []
        
        # Test tracking
        self.test_results = []
        self.current_test = None
        
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.logger.debug(message)
        self._add_json_log('DEBUG', message, kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message)
        self._add_json_log('INFO', message, kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.logger.warning(message)
        self._add_json_log('WARNING', message, kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self.logger.error(message)
        self._add_json_log('ERROR', message, kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self.logger.critical(message)
        self._add_json_log('CRITICAL', message, kwargs)
    
    def _add_json_log(self, level: str, message: str, extra: dict):
        """Add structured JSON log entry."""
        entry = {
            'timestamp': datetime.now().isoformat(),
            'level': level,
            'message': message,
            'test': self.current_test,
            **extra
        }
        self.json_logs.append(entry)
    
    def start_test(self, test_name: str):
        """Mark start of a test."""
        self.current_test = test_name
        self.info(f"Starting test: {test_name}")
    
    def end_test(self, test_name: str, passed: bool, duration: float, error: Optional[str] = None):
        """Mark end of a test."""
        result = {
            'test_name': test_name,
            'passed': passed,
            'duration_ms': duration * 1000,
            'error': error,
            'timestamp': datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "PASSED" if passed else "FAILED"
        self.info(f"Test {status}: {test_name} ({duration*1000:.2f}ms)")
        
        if error:
            self.error(f"Error: {error}")
        
        self.current_test = None
    
    def log_boot_result(self, result):
        """Log boot result details."""
        from bootloader_sim import BootResult
        
        self.info(f"Boot Result: success={result.success}, version={result.active_version}")
        self.debug(f"  Boot time: {result.boot_time_ms:.2f}ms")
        self.debug(f"  Rollback: {result.rollback_occurred}")
        self.debug(f"  Error: {result.error_code.name}")
        
        if result.error_message:
            self.warning(f"  Error message: {result.error_message}")
    
    def log_image_validation(self, image, is_valid: bool, message: str):
        """Log image validation result."""
        info = image.get_info()
        self.info(f"Image validation: {is_valid}")
        self.debug(f"  Version: {info['version']}")
        self.debug(f"  Size: {info['size']} bytes")
        self.debug(f"  Message: {message}")
    
    def log_partition_state(self, partitions):
        """Log partition state information."""
        self.info("Partition State:")
        for p in partitions:
            status = "✓" if p.valid else "✗"
            active = " [ACTIVE]" if p.active else ""
            self.info(f"  {status} {p.name}: {p.version}{active}")
    
    def get_summary(self) -> dict:
        """
        Get test summary.
        
        Returns:
            Dictionary with test statistics
        """
        total = len(self.test_results)
        passed = sum(1 for r in self.test_results if r['passed'])
        failed = total - passed
        
        if total > 0:
            durations = [r['duration_ms'] for r in self.test_results]
            avg_duration = sum(durations) / len(durations)
        else:
            avg_duration = 0
        
        return {
            'total_tests': total,
            'passed': passed,
            'failed': failed,
            'pass_rate': (passed / total * 100) if total > 0 else 0,
            'avg_duration_ms': avg_duration,
            'total_duration_ms': sum(r['duration_ms'] for r in self.test_results)
        }
    
    def print_summary(self):
        """Print test summary to console."""
        summary = self.get_summary()
        
        self.info("=" * 60)
        self.info("TEST SUMMARY")
        self.info("=" * 60)
        self.info(f"Total Tests: {summary['total_tests']}")
        self.info(f"Passed: {summary['passed']}")
        self.info(f"Failed: {summary['failed']}")
        self.info(f"Pass Rate: {summary['pass_rate']:.1f}%")
        self.info(f"Average Duration: {summary['avg_duration_ms']:.2f}ms")
        self.info(f"Total Duration: {summary['total_duration_ms']:.2f}ms")
        self.info("=" * 60)
    
    def save_json_logs(self):
        """Save JSON logs to file."""
        with open(self.json_log_file, 'w') as f:
            json.dump({
                'logs': self.json_logs,
                'test_results': self.test_results,
                'summary': self.get_summary()
            }, f, indent=2)
        
        self.info(f"JSON logs saved to: {self.json_log_file}")
    
    def close(self):
        """Close logger and save logs."""
        self.save_json_logs()
        self.print_summary()
        
        # Close handlers
        for handler in self.logger.handlers:
            handler.close()
            self.logger.removeHandler(handler)


# Global logger instance
_global_logger: Optional[TestLogger] = None


def get_logger(name: str = "bootloader_test") -> TestLogger:
    """
    Get global logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        TestLogger instance
    """
    global _global_logger
    if _global_logger is None:
        _global_logger = TestLogger(name)
    return _global_logger


def close_logger():
    """Close global logger."""
    global _global_logger
    if _global_logger is not None:
        _global_logger.close()
        _global_logger = None
