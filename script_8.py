# Create thermal_monitor.py - Thermal management and cooling control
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
            
            # Log temperatures periodically
            if len(self.temperature_history) % 12 == 0:  # Every 12 readings (1 minute if 5s interval)
                self.logger.info(f"Temperatures - CPU: {processed_temps.get('cpu')}°C, "
                               f"GPU: {processed_temps.get('gpu')}°C, Profile: {self.cooling_profile}")
            
        except Exception as e:
            self.logger.error(f"Error updating temperatures: {e}")
    
    async def _get_cpu_temperature_fallback(self) -> Optional[float]:
        """Fallback method to get CPU temperature"""
        try:
            # Try using wmic command
            result = run_command('wmic /namespace:\\\\root\\wmi PATH MSAcpi_ThermalZoneTemperature get CurrentTemperature')
            if result["success"] and "CurrentTemperature" in result["stdout"]:
                lines = result["stdout"].strip().split('\\n')
                for line in lines[1:]:  # Skip header
                    line = line.strip()
                    if line and line.isdigit():
                        # Convert from tenths of Kelvin to Celsius
                        temp_celsius = int(line) / 10 - 273.15
                        return temp_celsius
            
            # Try using PowerShell
            ps_command = 'Get-WmiObject -Namespace "root/wmi" -Class MSAcpi_ThermalZoneTemperature | Select-Object CurrentTemperature'
            result = run_command(f'powershell "{ps_command}"')
            if result["success"] and "CurrentTemperature" in result["stdout"]:
                lines = result["stdout"].strip().split('\\n')
                for line in lines:
                    if line.strip().isdigit():
                        temp_celsius = int(line.strip()) / 10 - 273.15
                        return temp_celsius
            
        except Exception as e:
            self.logger.debug(f"CPU temperature fallback failed: {e}")
        
        return None
    
    async def _check_thermal_alerts(self):
        """Check for thermal alerts and take action"""
        try:
            cpu_temp = self.current_temperatures.get('cpu')
            gpu_temp = self.current_temperatures.get('gpu')
            current_time = datetime.now()
            
            if cpu_temp is not None:
                # Check CPU temperature thresholds
                if cpu_temp >= THERMAL_SETTINGS["CRITICAL_TEMP_THRESHOLD"]:
                    alert = {
                        'timestamp': current_time,
                        'type': 'critical',
                        'component': 'cpu',
                        'temperature': cpu_temp,
                        'threshold': THERMAL_SETTINGS["CRITICAL_TEMP_THRESHOLD"],
                        'message': f'CRITICAL: CPU temperature {cpu_temp}°C exceeds critical threshold'
                    }
                    self.thermal_alerts.append(alert)
                    self.logger.critical(alert['message'])
                    
                    # Emergency cooling
                    await self.emergency_cooling()
                    
                elif cpu_temp >= THERMAL_SETTINGS["HIGH_TEMP_THRESHOLD"]:
                    if self.cooling_profile != "AGGRESSIVE":
                        alert = {
                            'timestamp': current_time,
                            'type': 'high',
                            'component': 'cpu',
                            'temperature': cpu_temp,
                            'threshold': THERMAL_SETTINGS["HIGH_TEMP_THRESHOLD"],
                            'message': f'HIGH: CPU temperature {cpu_temp}°C exceeds high threshold'
                        }
                        self.thermal_alerts.append(alert)
                        self.logger.warning(alert['message'])
                        
                        # Switch to aggressive cooling
                        await self.set_cooling_profile("AGGRESSIVE")
                
                elif cpu_temp >= THERMAL_SETTINGS["MEDIUM_TEMP_THRESHOLD"]:
                    if self.cooling_profile in ["SILENT", "NORMAL"]:
                        # Switch to performance cooling
                        await self.set_cooling_profile("PERFORMANCE")
            
            # Similar checks for GPU
            if gpu_temp is not None:
                gpu_critical = THERMAL_SETTINGS["CRITICAL_TEMP_THRESHOLD"] + 5  # GPUs usually run hotter
                
                if gpu_temp >= gpu_critical:
                    alert = {
                        'timestamp': current_time,
                        'type': 'critical',
                        'component': 'gpu',
                        'temperature': gpu_temp,
                        'threshold': gpu_critical,
                        'message': f'CRITICAL: GPU temperature {gpu_temp}°C exceeds critical threshold'
                    }
                    self.thermal_alerts.append(alert)
                    self.logger.critical(alert['message'])
                    
                    await self.emergency_cooling()
            
            # Clean up old alerts (keep last 100)
            if len(self.thermal_alerts) > 100:
                self.thermal_alerts = self.thermal_alerts[-100:]
            
        except Exception as e:
            self.logger.error(f"Error checking thermal alerts: {e}")
    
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
            # Method 1: Try using speedfan command line (if installed)
            result = run_command(f'speedfan -s{speed_percent}')
            if result["success"]:
                self.logger.info(f"Set fan speed to {speed_percent}% via SpeedFan")
                return
            
            # Method 2: Try using WMI/PowerShell
            ps_command = f'''
            $namespace = "root/wmi"
            $class = "MSAcpi_ThermalZoneTemperature"
            try {{
                $wmi = Get-WmiObject -Namespace $namespace -Class $class
                # This is a placeholder - actual fan control varies by hardware
                Write-Host "Fan control via WMI not implemented for this hardware"
            }} catch {{
                Write-Host "WMI fan control not available"
            }}
            '''
            
            result = run_command(f'powershell -Command "{ps_command}"')
            
            # Method 3: Try hardware-specific commands
            await self._try_hardware_specific_fan_control(speed_percent)
            
        except Exception as e:
            self.logger.warning(f"Could not set fan speeds: {e}")
    
    async def _try_hardware_specific_fan_control(self, speed_percent: int):
        """Try hardware-specific fan control methods"""
        try:
            # Dell systems
            result = run_command(f'smbios-thermal-ctl --set-thermal-mode={speed_percent}')
            if result["success"]:
                self.logger.info(f"Set thermal mode via Dell SMBIOS")
                return
            
            # HP systems
            result = run_command(f'hpuefi -s thermalprofile {speed_percent}')
            if result["success"]:
                self.logger.info(f"Set thermal profile via HP UEFI")
                return
            
            # Generic ACPI attempt
            acpi_command = f'echo {speed_percent} > /proc/acpi/fan/*/state'
            result = run_command(acpi_command)
            
        except Exception as e:
            self.logger.debug(f"Hardware-specific fan control not available: {e}")
    
    async def _apply_thermal_throttling(self):
        """Apply aggressive CPU thermal throttling"""
        try:
            # Reduce CPU maximum frequency
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 50")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
                self.logger.info("Applied thermal CPU throttling (50% max frequency)")
            
            # Reduce turbo boost
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE 0")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
                self.logger.info("Disabled CPU turbo boost for thermal management")
            
        except Exception as e:
            self.logger.error(f"Error applying thermal throttling: {e}")
    
    async def _remove_thermal_throttling(self):
        """Remove thermal throttling"""
        try:
            # Restore CPU maximum frequency
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 100")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
            
            # Re-enable turbo boost
            result = run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE 2")
            if result["success"]:
                run_command("powercfg /setactive SCHEME_CURRENT")
            
        except Exception as e:
            self.logger.error(f"Error removing thermal throttling: {e}")
    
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
            
            # Disable turbo boost
            run_command("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE 0")
            run_command("powercfg /setactive SCHEME_CURRENT")
            
            # Lower GPU clocks if possible
            await self._emergency_gpu_throttling()
            
            self.cooling_profile = "EMERGENCY"
            self.fan_speed = 100
            
            self.logger.critical("Emergency cooling applied")
            
        except Exception as e:
            self.logger.error(f"Error applying emergency cooling: {e}")
    
    async def _emergency_gpu_throttling(self):
        """Emergency GPU throttling"""
        try:
            # Try NVIDIA GPU throttling
            try:
                import pynvml
                pynvml.nvmlInit()
                device_count = pynvml.nvmlDeviceGetCount()
                
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    
                    # Set very conservative power limit
                    try:
                        min_power = pynvml.nvmlDeviceGetPowerManagementDefaultLimitConstraints(handle)[0]
                        pynvml.nvmlDeviceSetPowerManagementLimitConstraints(handle, min_power, min_power)
                        self.logger.info(f"Applied emergency power limit to GPU {i}")
                    except:
                        pass
                        
            except ImportError:
                pass
            
        except Exception as e:
            self.logger.debug(f"Emergency GPU throttling not available: {e}")
    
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
    
    def get_cpu_temperature(self) -> Optional[float]:
        """Get current CPU temperature"""
        return self.current_temperatures.get('cpu')
    
    def get_gpu_temperature(self) -> Optional[float]:
        """Get current GPU temperature"""
        return self.current_temperatures.get('gpu')
    
    def get_temperature_trends(self, minutes_back: int = 30) -> Dict:
        """Get temperature trends"""
        try:
            cutoff_time = datetime.now() - timedelta(minutes=minutes_back)
            
            recent_temps = [
                record for record in self.temperature_history
                if record['timestamp'] > cutoff_time
            ]
            
            if not recent_temps:
                return {}
            
            trends = {}
            
            # CPU temperature trend
            cpu_temps = [r['cpu'] for r in recent_temps if r['cpu'] is not None]
            if cpu_temps:
                trends['cpu'] = {
                    'current': cpu_temps[-1],
                    'average': sum(cpu_temps) / len(cpu_temps),
                    'maximum': max(cpu_temps),
                    'minimum': min(cpu_temps),
                    'trend': 'rising' if cpu_temps[-1] > cpu_temps[0] else 'falling'
                }
            
            # GPU temperature trend
            gpu_temps = [r['gpu'] for r in recent_temps if r['gpu'] is not None]
            if gpu_temps:
                trends['gpu'] = {
                    'current': gpu_temps[-1],
                    'average': sum(gpu_temps) / len(gpu_temps),
                    'maximum': max(gpu_temps),
                    'minimum': min(gpu_temps),
                    'trend': 'rising' if gpu_temps[-1] > gpu_temps[0] else 'falling'
                }
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error getting temperature trends: {e}")
            return {}
    
    def get_thermal_alerts(self, hours_back: int = 24) -> List[Dict]:
        """Get recent thermal alerts"""
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        return [
            alert for alert in self.thermal_alerts
            if alert['timestamp'] > cutoff_time
        ]
    
    def predict_thermal_load(self, minutes_ahead: int = 15) -> Dict:
        """Predict thermal load based on trends"""
        try:
            trends = self.get_temperature_trends(30)
            predictions = {}
            
            for component, trend_data in trends.items():
                current = trend_data['current']
                average = trend_data['average']
                trend_direction = trend_data['trend']
                
                if trend_direction == 'rising':
                    # Predict continued rise
                    predicted = current + (current - average) * 0.5
                else:
                    # Predict gradual cooling
                    predicted = current - (current - average) * 0.3
                
                predictions[component] = max(0, predicted)
            
            return predictions
            
        except Exception as e:
            self.logger.error(f"Error predicting thermal load: {e}")
            return {}
    
    def get_cooling_efficiency(self) -> float:
        """Calculate cooling system efficiency"""
        try:
            trends = self.get_temperature_trends(10)
            
            if not trends:
                return 0.5  # Default neutral efficiency
            
            efficiency_score = 100.0
            
            for component, trend_data in trends.items():
                current = trend_data['current']
                maximum = trend_data['maximum']
                
                # Lower score if running hot
                if component == 'cpu':
                    if current > THERMAL_SETTINGS["HIGH_TEMP_THRESHOLD"]:
                        efficiency_score -= 30
                    elif current > THERMAL_SETTINGS["MEDIUM_TEMP_THRESHOLD"]:
                        efficiency_score -= 15
                
                # Factor in temperature stability
                temp_range = maximum - trend_data['minimum']
                if temp_range > 20:  # High temperature variation
                    efficiency_score -= 10
            
            return max(0, min(100, efficiency_score)) / 100.0
            
        except Exception as e:
            self.logger.error(f"Error calculating cooling efficiency: {e}")
            return 0.5
    
    def stop(self):
        """Stop the thermal monitor"""
        self.monitoring_active = False
        self.logger.info("Thermal Monitor stopped")
'''

with open("power_orchestrator/thermal_monitor.py", "w") as f:
    f.write(thermal_monitor_content)

print("Thermal_monitor.py created successfully!")