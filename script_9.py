# Fix the thermal_monitor.py file with corrected PowerShell command
thermal_monitor_content = '''"""
Thermal Monitor Module
Monitors system temperatures and manages cooling
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import deque

from config import *
from utils import get_system_temperatures, run_command

class ThermalMonitor:
    """Monitors system temperatures and manages cooling"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.current_temperatures = {}
        self.temperature_history = deque(maxlen=1000)
        self.cooling_profile = "NORMAL"
        self.fan_speed = 60
        self.thermal_alerts = []
        self.monitoring_active = False
        self.last_cooling_adjustment = datetime.now()
        
    async def initialize(self):
        """Initialize the thermal monitor"""
        try:
            self.logger.info("Initializing Thermal Monitor...")
            
            # Get initial temperature readings
            await self.update_temperatures()
            
            # Set initial cooling profile
            await self.set_cooling_profile("NORMAL")
            
            self.monitoring_active = True
            
            self.logger.info("Thermal Monitor initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Thermal Monitor: {e}")
            return False
    
    async def update_temperatures(self):
        """Update current temperature readings"""
        try:
            temperatures = get_system_temperatures()
            current_time = datetime.now()
            
            # Process temperature data
            processed_temps = {}
            
            if temperatures:
                # Extract CPU temperature (prioritize specific sensors)
                cpu_temp = None
                gpu_temp = None
                
                for sensor_name, temp_value in temperatures.items():
                    if temp_value is not None:
                        if 'cpu' in sensor_name.lower() or 'core' in sensor_name.lower():
                            if cpu_temp is None or temp_value > cpu_temp:
                                cpu_temp = temp_value
                        elif 'gpu' in sensor_name.lower() or 'graphics' in sensor_name.lower():
                            if gpu_temp is None or temp_value > gpu_temp:
                                gpu_temp = temp_value
                
                processed_temps.update({
                    'cpu': cpu_temp,
                    'gpu': gpu_temp,
                    'sensors': temperatures
                })
            else:
                # Fallback: try to get CPU temperature via other methods
                cpu_temp = await self._get_cpu_temperature_fallback()
                processed_temps = {
                    'cpu': cpu_temp,
                    'gpu': None,
                    'sensors': {}
                }
            
            self.current_temperatures = processed_temps
            
            # Store in history
            temp_record = {
                'timestamp': current_time,
                'cpu': processed_temps.get('cpu'),
                'gpu': processed_temps.get('gpu'),
                'cooling_profile': self.cooling_profile,
                'fan_speed': self.fan_speed
            }
            
            self.temperature_history.append(temp_record)
            
            # Check for thermal alerts
            await self._check_thermal_alerts()
            
        except Exception as e:
            self.logger.error(f"Error updating temperatures: {e}")
    
    async def _get_cpu_temperature_fallback(self) -> Optional[float]:
        """Fallback method to get CPU temperature"""
        try:
            # Try using wmic command
            result = run_command('wmic /namespace:\\\\\\\root\\\wmi PATH MSAcpi_ThermalZoneTemperature get CurrentTemperature')
            if result["success"] and "CurrentTemperature" in result["stdout"]:
                lines = result["stdout"].strip().split('\\n')
                for line in lines[1:]:  # Skip header
                    line = line.strip()
                    if line and line.isdigit():
                        # Convert from tenths of Kelvin to Celsius
                        temp_celsius = int(line) / 10 - 273.15
                        return temp_celsius
            
        except Exception as e:
            self.logger.debug(f"CPU temperature fallback failed: {e}")
        
        return None
    
    async def set_cooling_profile(self, profile_name: str):
        """Set cooling profile"""
        try:
            if profile_name not in THERMAL_SETTINGS["COOLING_PROFILES"]:
                self.logger.error(f"Unknown cooling profile: {profile_name}")
                return False
            
            profile_config = THERMAL_SETTINGS["COOLING_PROFILES"][profile_name]
            fan_speed = profile_config["fan_speed"]
            aggressive_throttling = profile_config["aggressive_throttling"]
            
            self.logger.info(f"Setting cooling profile to {profile_name} (Fan: {fan_speed}%)")
            
            # Set fan speeds
            await self._set_fan_speeds(fan_speed)
            
            # Apply CPU throttling if needed
            if aggressive_throttling:
                await self._apply_thermal_throttling()
            else:
                await self._remove_thermal_throttling()
            
            self.cooling_profile = profile_name
            self.fan_speed = fan_speed
            self.last_cooling_adjustment = datetime.now()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error setting cooling profile: {e}")
            return False
    
    async def _set_fan_speeds(self, speed_percent: int):
        """Set system fan speeds"""
        try:
            self.logger.info(f"Setting fan speed to {speed_percent}% (Note: Hardware-specific implementation needed)")
            # Placeholder for hardware-specific fan control
            # Actual implementation would depend on the specific hardware
            
        except Exception as e:
            self.logger.warning(f"Could not set fan speeds: {e}")
    
    async def _apply_thermal_throttling(self):
        """Apply aggressive CPU thermal throttling"""
        try:
            # Reduce CPU maximum frequency
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 50")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
                self.logger.info("Applied thermal CPU throttling (50% max frequency)")
            
        except Exception as e:
            self.logger.error(f"Error applying thermal throttling: {e}")
    
    async def _remove_thermal_throttling(self):
        """Remove thermal throttling"""
        try:
            # Restore CPU maximum frequency
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 100")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
            
        except Exception as e:
            self.logger.error(f"Error removing thermal throttling: {e}")
    
    async def _check_thermal_alerts(self):
        """Check for thermal alerts and take action"""
        try:
            cpu_temp = self.current_temperatures.get('cpu')
            current_time = datetime.now()
            
            if cpu_temp is not None:
                if cpu_temp >= THERMAL_SETTINGS["CRITICAL_TEMP_THRESHOLD"]:
                    alert = {
                        'timestamp': current_time,
                        'type': 'critical',
                        'component': 'cpu',
                        'temperature': cpu_temp,
                        'message': f'CRITICAL: CPU temperature {cpu_temp}°C'
                    }
                    self.thermal_alerts.append(alert)
                    self.logger.critical(alert['message'])
                    await self.emergency_cooling()
                    
                elif cpu_temp >= THERMAL_SETTINGS["HIGH_TEMP_THRESHOLD"]:
                    if self.cooling_profile != "AGGRESSIVE":
                        await self.set_cooling_profile("AGGRESSIVE")
                        
                elif cpu_temp >= THERMAL_SETTINGS["MEDIUM_TEMP_THRESHOLD"]:
                    if self.cooling_profile in ["SILENT", "NORMAL"]:
                        await self.set_cooling_profile("PERFORMANCE")
            
        except Exception as e:
            self.logger.error(f"Error checking thermal alerts: {e}")
    
    async def emergency_cooling(self):
        """Apply emergency cooling measures"""
        try:
            self.logger.critical("Applying emergency cooling measures!")
            
            # Maximum fan speed
            await self._set_fan_speeds(100)
            
            # Aggressive CPU throttling
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 25")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
            
            self.cooling_profile = "EMERGENCY"
            self.fan_speed = 100
            
        except Exception as e:
            self.logger.error(f"Error applying emergency cooling: {e}")
    
    def get_cpu_temperature(self) -> Optional[float]:
        """Get current CPU temperature"""
        return self.current_temperatures.get('cpu')
    
    def get_gpu_temperature(self) -> Optional[float]:
        """Get current GPU temperature"""
        return self.current_temperatures.get('gpu')
    
    async def adjust_cooling_profile(self, power_mode: str, current_temp: float = None):
        """Adjust cooling profile based on power mode and temperature"""
        try:
            if current_temp is None:
                current_temp = self.get_cpu_temperature()
            
            # Determine appropriate cooling profile
            if current_temp is not None and current_temp >= THERMAL_SETTINGS["HIGH_TEMP_THRESHOLD"]:
                target_profile = "AGGRESSIVE"
            elif power_mode == "GAMING":
                target_profile = "PERFORMANCE"
            elif power_mode == "PERFORMANCE":
                target_profile = "PERFORMANCE"
            elif power_mode == "ECO":
                target_profile = "SILENT"
            else:
                target_profile = "NORMAL"
            
            # Only change if different and not too recent
            time_since_last = (datetime.now() - self.last_cooling_adjustment).total_seconds()
            if target_profile != self.cooling_profile and time_since_last > 30:
                await self.set_cooling_profile(target_profile)
            
        except Exception as e:
            self.logger.error(f"Error adjusting cooling profile: {e}")
    
    def stop(self):
        """Stop the thermal monitor"""
        self.monitoring_active = False
        self.logger.info("Thermal Monitor stopped")
'''

with open("power_orchestrator/thermal_monitor.py", "w") as f:
    f.write(thermal_monitor_content)

print("Thermal_monitor.py created successfully!")