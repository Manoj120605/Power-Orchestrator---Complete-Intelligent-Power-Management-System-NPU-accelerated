# Create power_manager.py - Core power management functionality
power_manager_content = '''"""
Power Manager Module
Core power management functionality for Windows systems
"""

import asyncio
import logging
import psutil
import subprocess
from datetime import datetime
from typing import Dict, Optional, List

from config import *
from utils import run_command, get_power_scheme, set_power_scheme

class PowerManager:
    """Manages system power settings and profiles"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.current_profile = "BALANCED"
        self.previous_profile = None
        self.power_history = []
        self.battery_info = {}
        self.ac_power_available = True
        
    async def initialize(self):
        """Initialize the power manager"""
        try:
            self.logger.info("Initializing Power Manager...")
            
            # Check current power scheme
            current_scheme = get_power_scheme()
            self.logger.info(f"Current Windows power scheme: {current_scheme}")
            
            # Update battery info
            await self.update_battery_info()
            
            # Check AC power status
            self.ac_power_available = self._check_ac_power()
            
            self.logger.info("Power Manager initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Power Manager: {e}")
            return False
    
    async def set_power_profile(self, profile_name: str):
        """Set system power profile"""
        try:
            if profile_name not in POWER_PROFILES:
                self.logger.error(f"Unknown power profile: {profile_name}")
                return False
            
            profile_config = POWER_PROFILES[profile_name]
            self.logger.info(f"Switching to power profile: {profile_config['name']}")
            
            # Store previous profile
            self.previous_profile = self.current_profile
            
            # Apply Windows power scheme
            await self._apply_windows_power_scheme(profile_name)
            
            # Apply CPU frequency scaling
            await self._set_cpu_frequency_scaling(profile_config.get("cpu_max_frequency", 100))
            
            # Apply GPU power limiting (if supported)
            await self._set_gpu_power_limit(profile_config.get("gpu_power_limit", 100))
            
            # Apply display brightness
            await self._set_display_brightness(profile_config.get("display_brightness", 100))
            
            # Apply network throttling
            if profile_config.get("network_throttle", False):
                await self._apply_network_throttling()
            else:
                await self._remove_network_throttling()
            
            # Limit background applications
            await self._limit_background_apps(profile_config.get("background_apps_limit", 50))
            
            self.current_profile = profile_name
            
            # Log power profile change
            self._log_power_change(self.previous_profile, profile_name, "automatic")
            
            self.logger.info(f"Successfully applied power profile: {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to set power profile {profile_name}: {e}")
            return False
    
    async def _apply_windows_power_scheme(self, profile_name: str):
        """Apply appropriate Windows power scheme"""
        scheme_mapping = {
            "ECO": "POWER_SAVER",
            "BALANCED": "BALANCED", 
            "PERFORMANCE": "HIGH_PERFORMANCE",
            "GAMING": "ULTIMATE_PERFORMANCE"
        }
        
        windows_scheme = scheme_mapping.get(profile_name, "BALANCED")
        
        if windows_scheme in WINDOWS_POWER_SCHEMES:
            success = set_power_scheme(windows_scheme)
            if success:
                self.logger.info(f"Applied Windows power scheme: {windows_scheme}")
            else:
                self.logger.warning(f"Failed to apply Windows power scheme: {windows_scheme}")
    
    async def _set_cpu_frequency_scaling(self, max_frequency_percent: int):
        """Set CPU maximum frequency scaling"""
        try:
            # Use powercfg to set CPU maximum frequency
            result = run_command(f"powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX {max_frequency_percent}")
            if result["success"]:
                # Apply the setting
                run_command("powercfg /setactive SCHEME_CURRENT")
                self.logger.info(f"Set CPU max frequency to {max_frequency_percent}%")
            else:
                self.logger.warning(f"Failed to set CPU frequency: {result['stderr']}")
                
        except Exception as e:
            self.logger.error(f"Error setting CPU frequency scaling: {e}")
    
    async def _set_gpu_power_limit(self, power_limit_percent: int):
        """Set GPU power limit (NVIDIA GPUs only)"""
        try:
            # Try to use nvidia-ml-py for NVIDIA GPUs
            try:
                import pynvml
                pynvml.nvmlInit()
                device_count = pynvml.nvmlDeviceGetCount()
                
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    
                    # Get max power draw
                    max_power = pynvml.nvmlDeviceGetPowerManagementDefaultLimitConstraints(handle)[1]
                    target_power = int(max_power * power_limit_percent / 100)
                    
                    # Set power limit
                    pynvml.nvmlDeviceSetPowerManagementLimitConstraints(handle, target_power, target_power)
                    self.logger.info(f"Set GPU {i} power limit to {power_limit_percent}% ({target_power}W)")
                    
            except ImportError:
                self.logger.debug("pynvml not available for GPU power management")
            except Exception as e:
                self.logger.warning(f"Failed to set GPU power limit: {e}")
                
        except Exception as e:
            self.logger.error(f"Error setting GPU power limit: {e}")
    
    async def _set_display_brightness(self, brightness_percent: int):
        """Set display brightness"""
        try:
            import wmi
            c = wmi.WMI(namespace="root/WMI")
            methods = c.WmiMonitorBrightnessMethods()[0]
            methods.WmiSetBrightness(brightness_percent, 0)
            self.logger.info(f"Set display brightness to {brightness_percent}%")
            
        except Exception as e:
            self.logger.warning(f"Failed to set display brightness: {e}")
            # Fallback: try using powercfg
            try:
                result = run_command(f"powercfg /setacvalueindex SCHEME_CURRENT SUB_VIDEO VIDEOCONLEVEL {brightness_percent}")
                if result["success"]:
                    run_command("powercfg /setactive SCHEME_CURRENT")
                    self.logger.info(f"Set display brightness via powercfg to {brightness_percent}%")
            except:
                pass
    
    async def _apply_network_throttling(self):
        """Apply network bandwidth throttling"""
        try:
            # Use netsh to set network throttling
            result = run_command("netsh int tcp set global autotuninglevel=restricted")
            if result["success"]:
                self.logger.info("Applied network throttling")
            else:
                self.logger.warning(f"Failed to apply network throttling: {result['stderr']}")
                
        except Exception as e:
            self.logger.error(f"Error applying network throttling: {e}")
    
    async def _remove_network_throttling(self):
        """Remove network bandwidth throttling"""
        try:
            result = run_command("netsh int tcp set global autotuninglevel=normal")
            if result["success"]:
                self.logger.info("Removed network throttling")
            else:
                self.logger.warning(f"Failed to remove network throttling: {result['stderr']}")
                
        except Exception as e:
            self.logger.error(f"Error removing network throttling: {e}")
    
    async def _limit_background_apps(self, app_limit: int):
        """Limit number of background applications"""
        try:
            # Get all running processes sorted by CPU usage
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
                try:
                    info = proc.info
                    if info['cpu_percent'] is not None and info['cpu_percent'] > 0:
                        processes.append(proc)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort by CPU usage (descending)
            processes.sort(key=lambda x: x.info['cpu_percent'], reverse=True)
            
            # Suspend processes beyond the limit (be very careful here)
            suspended_count = 0
            for proc in processes[app_limit:]:
                try:
                    # Only suspend non-critical processes
                    if proc.info['name'] not in MONITORING_SETTINGS["IGNORED_PROCESSES"]:
                        # For safety, we'll just lower priority instead of suspending
                        proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                        suspended_count += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if suspended_count > 0:
                self.logger.info(f"Lowered priority for {suspended_count} background processes")
                
        except Exception as e:
            self.logger.error(f"Error limiting background apps: {e}")
    
    async def update_battery_info(self):
        """Update battery information"""
        try:
            battery = psutil.sensors_battery()
            if battery:
                self.battery_info = {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "time_left": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None,
                    "timestamp": datetime.now()
                }
                self.ac_power_available = battery.power_plugged
            else:
                self.battery_info = {"percent": 100, "power_plugged": True, "time_left": None}
                self.ac_power_available = True
                
        except Exception as e:
            self.logger.error(f"Error updating battery info: {e}")
            self.battery_info = {"percent": 100, "power_plugged": True, "time_left": None}
    
    def _check_ac_power(self) -> bool:
        """Check if AC power is available"""
        try:
            battery = psutil.sensors_battery()
            return battery.power_plugged if battery else True
        except:
            return True  # Assume AC power if can't detect
    
    def get_power_source(self) -> str:
        """Get current power source"""
        return "AC" if self.ac_power_available else "Battery"
    
    def get_battery_level(self) -> int:
        """Get current battery level"""
        return self.battery_info.get("percent", 100)
    
    def get_current_plan(self) -> str:
        """Get current power plan"""
        return self.current_profile
    
    def _log_power_change(self, from_profile: str, to_profile: str, reason: str):
        """Log power profile changes"""
        change_record = {
            "timestamp": datetime.now().isoformat(),
            "from_profile": from_profile,
            "to_profile": to_profile,
            "reason": reason,
            "battery_level": self.get_battery_level(),
            "power_source": self.get_power_source()
        }
        
        self.power_history.append(change_record)
        
        # Keep only last 100 changes
        if len(self.power_history) > 100:
            self.power_history = self.power_history[-100:]
        
        self.logger.info(f"Power change logged: {from_profile} -> {to_profile} ({reason})")
    
    async def emergency_power_save(self):
        """Apply emergency power saving measures"""
        try:
            self.logger.warning("Applying emergency power save mode")
            
            # Force ECO mode
            await self.set_power_profile("ECO")
            
            # Additional emergency measures
            await self._set_cpu_frequency_scaling(25)  # Very low CPU frequency
            await self._set_display_brightness(10)     # Very low brightness
            await self._apply_network_throttling()     # Throttle network
            
            # Suspend non-essential processes
            await self._suspend_non_essential_processes()
            
            self.logger.info("Emergency power save mode applied")
            
        except Exception as e:
            self.logger.error(f"Error applying emergency power save: {e}")
    
    async def _suspend_non_essential_processes(self):
        """Suspend non-essential processes to save power"""
        try:
            suspended_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
                try:
                    if proc.info['name'] in ['spotify.exe', 'discord.exe', 'chrome.exe', 'firefox.exe']:
                        proc.suspend()
                        suspended_processes.append(proc.info['name'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if suspended_processes:
                self.logger.info(f"Suspended processes: {suspended_processes}")
                
        except Exception as e:
            self.logger.error(f"Error suspending non-essential processes: {e}")
    
    def get_power_statistics(self) -> Dict:
        """Get power consumption statistics"""
        return {
            "current_profile": self.current_profile,
            "power_source": self.get_power_source(),
            "battery_level": self.get_battery_level(),
            "battery_time_left": self.battery_info.get("time_left"),
            "profile_changes": len(self.power_history),
            "last_change": self.power_history[-1] if self.power_history else None
        }
    
    def stop(self):
        """Stop the power manager"""
        self.logger.info("Power Manager stopped")
'''

with open("power_orchestrator/power_manager.py", "w") as f:
    f.write(power_manager_content)

print("Power_manager.py created successfully!")