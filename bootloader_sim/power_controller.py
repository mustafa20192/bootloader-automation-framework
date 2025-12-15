"""Power control simulation for bootloader testing."""

import random
from enum import Enum
from typing import Optional


class PowerState(Enum):
    """System power state."""
    ON = "on"
    OFF = "off"
    BROWNOUT = "brownout"
    RESETTING = "resetting"


class PowerEvent(Enum):
    """Power-related events."""
    POWER_ON = "power_on"
    POWER_OFF = "power_off"
    RESET = "reset"
    BROWNOUT_DETECTED = "brownout"
    WATCHDOG_RESET = "watchdog"


class PowerController:
    """
    Simulates power control and power-loss scenarios.
    
    Features:
    - Power cycling
    - Brownout detection
    - Reset simulation
    - Watchdog timer
    - Power-loss interruption
    """
    
    def __init__(self):
        """Initialize power controller."""
        self.state = PowerState.OFF
        self.voltage = 0.0  # Simulated supply voltage
        self.nominal_voltage = 3.3  # Nominal voltage (V)
        self.brownout_threshold = 2.7  # Brownout threshold (V)
        self.watchdog_enabled = False
        self.watchdog_timeout_ms = 1000
        self.watchdog_counter = 0
        self.power_event_history = []
        self.power_loss_pending = False
        self.power_loss_at_progress = None
        
    def power_on(self) -> PowerEvent:
        """
        Power on the system.
        
        Returns:
            Power event
        """
        if self.state == PowerState.OFF:
            self.voltage = self.nominal_voltage
            self.state = PowerState.ON
            event = PowerEvent.POWER_ON
            self.power_event_history.append(event)
            return event
        return None
    
    def power_off(self) -> PowerEvent:
        """
        Power off the system.
        
        Returns:
            Power event
        """
        if self.state == PowerState.ON:
            self.voltage = 0.0
            self.state = PowerState.OFF
            event = PowerEvent.POWER_OFF
            self.power_event_history.append(event)
            return event
        return None
    
    def reset(self) -> PowerEvent:
        """
        Reset the system.
        
        Returns:
            Power event
        """
        self.state = PowerState.RESETTING
        self.watchdog_counter = 0
        event = PowerEvent.RESET
        self.power_event_history.append(event)
        
        # Transition back to ON state
        self.state = PowerState.ON
        return event
    
    def simulate_brownout(self) -> Optional[PowerEvent]:
        """
        Simulate a brownout condition.
        
        Returns:
            Power event if brownout detected
        """
        self.voltage = self.brownout_threshold - 0.1
        self.state = PowerState.BROWNOUT
        event = PowerEvent.BROWNOUT_DETECTED
        self.power_event_history.append(event)
        return event
    
    def restore_voltage(self):
        """Restore voltage to nominal level."""
        if self.state == PowerState.BROWNOUT:
            self.voltage = self.nominal_voltage
            self.state = PowerState.ON
    
    def enable_watchdog(self, timeout_ms: int = 1000):
        """
        Enable watchdog timer.
        
        Args:
            timeout_ms: Watchdog timeout in milliseconds
        """
        self.watchdog_enabled = True
        self.watchdog_timeout_ms = timeout_ms
        self.watchdog_counter = 0
    
    def disable_watchdog(self):
        """Disable watchdog timer."""
        self.watchdog_enabled = False
    
    def feed_watchdog(self):
        """Reset watchdog counter."""
        if self.watchdog_enabled:
            self.watchdog_counter = 0
    
    def tick_watchdog(self, elapsed_ms: int) -> Optional[PowerEvent]:
        """
        Advance watchdog timer.
        
        Args:
            elapsed_ms: Time elapsed in milliseconds
            
        Returns:
            Watchdog reset event if timeout occurred
        """
        if not self.watchdog_enabled:
            return None
        
        self.watchdog_counter += elapsed_ms
        
        if self.watchdog_counter >= self.watchdog_timeout_ms:
            event = PowerEvent.WATCHDOG_RESET
            self.power_event_history.append(event)
            self.watchdog_counter = 0
            return event
        
        return None
    
    def schedule_power_loss(self, at_progress: float):
        """
        Schedule a power loss at a specific progress point.
        
        Args:
            at_progress: Progress point (0.0 to 1.0) where power loss occurs
        """
        if 0.0 <= at_progress <= 1.0:
            self.power_loss_pending = True
            self.power_loss_at_progress = at_progress
    
    def check_power_loss(self, current_progress: float) -> bool:
        """
        Check if power loss should occur.
        
        Args:
            current_progress: Current operation progress (0.0 to 1.0)
            
        Returns:
            True if power loss should occur
        """
        if (self.power_loss_pending and 
            current_progress >= self.power_loss_at_progress):
            self.power_loss_pending = False
            self.power_off()
            return True
        return False
    
    def inject_random_power_event(self, probability: float = 0.01) -> Optional[PowerEvent]:
        """
        Randomly inject a power event.
        
        Args:
            probability: Probability of event occurring (0.0 to 1.0)
            
        Returns:
            Power event if one occurred
        """
        if random.random() < probability:
            events = [
                (self.simulate_brownout, 0.3),
                (self.reset, 0.5),
                (self.power_off, 0.2)
            ]
            
            # Weighted random choice
            r = random.random()
            cumulative = 0.0
            for func, weight in events:
                cumulative += weight
                if r < cumulative:
                    return func()
        
        return None
    
    def get_state(self) -> dict:
        """
        Get current power state.
        
        Returns:
            Dictionary with power state information
        """
        return {
            "state": self.state.value,
            "voltage": self.voltage,
            "nominal_voltage": self.nominal_voltage,
            "brownout_threshold": self.brownout_threshold,
            "watchdog_enabled": self.watchdog_enabled,
            "watchdog_counter": self.watchdog_counter,
            "watchdog_timeout": self.watchdog_timeout_ms
        }
    
    def get_event_history(self) -> list:
        """
        Get power event history.
        
        Returns:
            List of power events
        """
        return [event.value for event in self.power_event_history]
    
    def clear_history(self):
        """Clear power event history."""
        self.power_event_history.clear()
    
    def is_powered(self) -> bool:
        """Check if system is powered on."""
        return self.state == PowerState.ON
