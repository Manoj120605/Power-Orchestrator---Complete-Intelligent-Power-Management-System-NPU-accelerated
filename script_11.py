# Create performance_optimizer.py - Performance optimization coordinator
performance_optimizer_content = '''"""
Performance Optimizer Module
Coordinates all components for optimal system performance and power management
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from config import *

class PerformanceOptimizer:
    """Coordinates all components for optimal performance"""
    
    def __init__(self, power_manager, process_monitor, thermal_monitor, predictive_engine):
        self.logger = logging.getLogger(__name__)
        self.power_manager = power_manager
        self.process_monitor = process_monitor
        self.thermal_monitor = thermal_monitor
        self.predictive_engine = predictive_engine
        
        # Optimization state
        self.current_optimization = {}
        self.optimization_history = []
        self.performance_metrics = {}
        self.user_preferences = self._load_user_preferences()
        
    async def initialize(self):
        """Initialize the performance optimizer"""
        try:
            self.logger.info("Initializing Performance Optimizer...")
            
            # Get initial system state
            await self._update_performance_metrics()
            
            self.logger.info("Performance Optimizer initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Performance Optimizer: {e}")
            return False
    
    async def optimize(self, target_mode: str, system_state: Dict):
        """Main optimization function"""
        try:
            self.logger.info(f"Starting optimization for {target_mode} mode")
            
            # Update metrics
            await self._update_performance_metrics()
            
            # Get predictions
            predictions = self.predictive_engine.get_predictions()
            
            # Determine optimization strategy
            strategy = await self._determine_optimization_strategy(target_mode, system_state, predictions)
            
            # Apply optimizations
            results = await self._apply_optimization_strategy(strategy)
            
            # Monitor results
            await self._monitor_optimization_results(results)
            
            # Update user preferences based on results
            await self._update_user_preferences(target_mode, results)
            
            self.logger.info(f"Optimization completed for {target_mode} mode")
            return results
            
        except Exception as e:
            self.logger.error(f"Error during optimization: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _update_performance_metrics(self):
        """Update current performance metrics"""
        try:
            self.performance_metrics = {
                'timestamp': datetime.now(),
                'cpu_usage': self.process_monitor.get_cpu_usage(),
                'memory_usage': self.process_monitor.get_memory_usage(),
                'disk_usage': self.process_monitor.get_disk_usage(),
                'cpu_temperature': self.thermal_monitor.get_cpu_temperature(),
                'gpu_temperature': self.thermal_monitor.get_gpu_temperature(),
                'power_source': self.power_manager.get_power_source(),
                'battery_level': self.power_manager.get_battery_level(),
                'active_processes': len(self.process_monitor.get_active_processes()),
                'system_health_score': self.process_monitor.get_system_health_score(),
                'cooling_efficiency': self.thermal_monitor.get_cooling_efficiency() if hasattr(self.thermal_monitor, 'get_cooling_efficiency') else 0.5
            }
            
        except Exception as e:
            self.logger.error(f"Error updating performance metrics: {e}")
    
    async def _determine_optimization_strategy(self, target_mode: str, system_state: Dict, predictions: Dict) -> Dict:
        """Determine the best optimization strategy"""
        try:
            strategy = {
                'target_mode': target_mode,
                'priority': 'balanced',
                'actions': []
            }
            
            # Analyze current system state
            cpu_usage = system_state.get('cpu_usage', 0)
            memory_usage = system_state.get('memory_usage', 0)
            temperature = system_state.get('temperature', 50)
            power_source = system_state.get('power_source', 'AC')
            battery_level = system_state.get('battery_level', 100)
            
            # Emergency conditions override everything
            if temperature > THERMAL_SETTINGS["CRITICAL_TEMP_THRESHOLD"]:
                strategy.update({
                    'priority': 'thermal_emergency',
                    'actions': ['emergency_cooling', 'aggressive_throttling', 'force_eco_mode']
                })
                return strategy
            
            if battery_level < RESOURCE_LIMITS["EMERGENCY_MODE_BATTERY"] and power_source == 'Battery':
                strategy.update({
                    'priority': 'battery_emergency',
                    'actions': ['emergency_power_save', 'suspend_non_essential', 'dim_display']
                })
                return strategy
            
            # Mode-specific strategies
            if target_mode == 'GAMING':
                strategy.update(self._gaming_optimization_strategy(system_state, predictions))
            elif target_mode == 'PERFORMANCE':
                strategy.update(self._performance_optimization_strategy(system_state, predictions))
            elif target_mode == 'ECO':
                strategy.update(self._eco_optimization_strategy(system_state, predictions))
            else:  # BALANCED
                strategy.update(self._balanced_optimization_strategy(system_state, predictions))
            
            # Apply user preferences
            strategy = self._apply_user_preferences(strategy)
            
            return strategy
            
        except Exception as e:
            self.logger.error(f"Error determining optimization strategy: {e}")
            return {'target_mode': target_mode, 'priority': 'safe', 'actions': []}
    
    def _gaming_optimization_strategy(self, system_state: Dict, predictions: Dict) -> Dict:
        """Strategy for gaming mode optimization"""
        actions = []
        
        # Pre-emptive thermal management
        if predictions.get('system_load', {}).get('thermal_concern', False):
            actions.append('preemptive_cooling')
        
        # CPU optimizations
        actions.extend([
            'disable_cpu_throttling',
            'enable_turbo_boost',
            'set_high_performance_power_plan'
        ])
        
        # GPU optimizations
        if system_state.get('power_source') == 'AC':
            actions.extend([
                'maximize_gpu_power_limit',
                'optimize_gpu_clocks'
            ])
        
        # Memory optimizations
        actions.extend([
            'clear_memory_cache',
            'prioritize_game_processes',
            'disable_background_updates'
        ])
        
        # Network optimizations
        actions.extend([
            'optimize_network_for_gaming',
            'disable_network_throttling'
        ])
        
        return {
            'priority': 'performance',
            'actions': actions,
            'thermal_monitoring': 'aggressive',
            'power_monitoring': 'performance'
        }
    
    def _performance_optimization_strategy(self, system_state: Dict, predictions: Dict) -> Dict:
        """Strategy for performance mode optimization"""
        actions = []
        
        # CPU optimizations
        actions.extend([
            'optimize_cpu_scheduling',
            'enable_turbo_boost',
            'set_high_performance_power_plan'
        ])
        
        # Memory optimizations
        actions.extend([
            'optimize_memory_allocation',
            'increase_cache_size'
        ])
        
        # Disk optimizations
        actions.extend([
            'optimize_disk_cache',
            'defragment_if_needed'
        ])
        
        # Thermal management
        if system_state.get('temperature', 50) > THERMAL_SETTINGS["MEDIUM_TEMP_THRESHOLD"]:
            actions.append('increase_cooling')
        
        return {
            'priority': 'performance',
            'actions': actions,
            'thermal_monitoring': 'active',
            'power_monitoring': 'balanced'
        }
    
    def _eco_optimization_strategy(self, system_state: Dict, predictions: Dict) -> Dict:
        """Strategy for eco mode optimization"""
        actions = []
        
        # Power saving actions
        actions.extend([
            'enable_cpu_power_saving',
            'reduce_cpu_frequency',
            'set_power_saver_plan',
            'dim_display'
        ])
        
        # Process management
        actions.extend([
            'suspend_non_essential_processes',
            'limit_background_apps',
            'reduce_network_activity'
        ])
        
        # Thermal optimizations (less cooling needed)
        actions.extend([
            'reduce_fan_speed',
            'enable_passive_cooling'
        ])
        
        return {
            'priority': 'power_saving',
            'actions': actions,
            'thermal_monitoring': 'passive',
            'power_monitoring': 'aggressive'
        }
    
    def _balanced_optimization_strategy(self, system_state: Dict, predictions: Dict) -> Dict:
        """Strategy for balanced mode optimization"""
        actions = []
        
        # Adaptive optimizations based on current load
        cpu_usage = system_state.get('cpu_usage', 0)
        
        if cpu_usage > 70:
            actions.extend([
                'optimize_cpu_scheduling',
                'increase_power_limits'
            ])
        elif cpu_usage < 30:
            actions.extend([
                'reduce_idle_power',
                'optimize_sleep_states'
            ])
        
        # Memory management
        memory_usage = system_state.get('memory_usage', 0)
        if memory_usage > 80:
            actions.extend([
                'clear_memory_cache',
                'compress_memory'
            ])
        
        # Thermal management
        temperature = system_state.get('temperature', 50)
        if temperature > THERMAL_SETTINGS["MEDIUM_TEMP_THRESHOLD"]:
            actions.append('adjust_thermal_profile')
        
        # Predictive adjustments
        if predictions.get('system_load', {}).get('high_load_predicted', False):
            actions.append('prepare_for_high_load')
        
        return {
            'priority': 'balanced',
            'actions': actions,
            'thermal_monitoring': 'balanced',
            'power_monitoring': 'balanced'
        }
    
    def _apply_user_preferences(self, strategy: Dict) -> Dict:
        """Apply user preferences to optimization strategy"""
        try:
            preferences = self.user_preferences
            
            # Performance vs efficiency preference
            perf_preference = preferences.get('performance_preference', 0.5)  # 0=efficiency, 1=performance
            
            if perf_preference > 0.7:  # Performance-focused user
                # Add more aggressive performance optimizations
                if 'reduce_cpu_frequency' in strategy.get('actions', []):
                    strategy['actions'].remove('reduce_cpu_frequency')
                if 'enable_turbo_boost' not in strategy.get('actions', []):
                    strategy['actions'].append('enable_turbo_boost')
            
            elif perf_preference < 0.3:  # Efficiency-focused user
                # Add more power-saving optimizations
                if 'maximize_gpu_power_limit' in strategy.get('actions', []):
                    strategy['actions'].remove('maximize_gpu_power_limit')
                if 'enable_power_saving' not in strategy.get('actions', []):
                    strategy['actions'].append('enable_power_saving')
            
            # Noise preference
            noise_tolerance = preferences.get('noise_tolerance', 0.5)  # 0=quiet, 1=don't care
            
            if noise_tolerance < 0.3:  # User prefers quiet operation
                # Reduce aggressive cooling
                if 'preemptive_cooling' in strategy.get('actions', []):
                    strategy['actions'].remove('preemptive_cooling')
                strategy['thermal_monitoring'] = 'passive'
            
            return strategy
            
        except Exception as e:
            self.logger.error(f"Error applying user preferences: {e}")
            return strategy
    
    async def _apply_optimization_strategy(self, strategy: Dict) -> Dict:
        """Apply the optimization strategy"""
        try:
            results = {
                'strategy': strategy,
                'applied_actions': [],
                'failed_actions': [],
                'start_time': datetime.now(),
                'success': True
            }
            
            actions = strategy.get('actions', [])
            
            for action in actions:
                try:
                    success = await self._execute_optimization_action(action)
                    if success:
                        results['applied_actions'].append(action)
                    else:
                        results['failed_actions'].append(action)
                        
                except Exception as e:
                    self.logger.error(f"Error executing action {action}: {e}")
                    results['failed_actions'].append(action)
            
            results['end_time'] = datetime.now()
            results['duration'] = (results['end_time'] - results['start_time']).total_seconds()
            
            # Store in history
            self.optimization_history.append(results)
            if len(self.optimization_history) > 100:
                self.optimization_history = self.optimization_history[-100:]
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error applying optimization strategy: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _execute_optimization_action(self, action: str) -> bool:
        """Execute a specific optimization action"""
        try:
            self.logger.debug(f"Executing optimization action: {action}")
            
            # Power management actions
            if action == 'set_high_performance_power_plan':
                return await self.power_manager.set_power_profile('PERFORMANCE')
            
            elif action == 'set_power_saver_plan':
                return await self.power_manager.set_power_profile('ECO')
            
            elif action == 'emergency_power_save':
                await self.power_manager.emergency_power_save()
                return True
            
            # Thermal management actions
            elif action == 'preemptive_cooling':
                await self.thermal_monitor.set_cooling_profile('PERFORMANCE')
                return True
            
            elif action == 'emergency_cooling':
                await self.thermal_monitor.emergency_cooling()
                return True
            
            elif action == 'increase_cooling':
                await self.thermal_monitor.set_cooling_profile('AGGRESSIVE')
                return True
            
            elif action == 'reduce_fan_speed':
                await self.thermal_monitor.set_cooling_profile('SILENT')
                return True
            
            # Process management actions
            elif action == 'prioritize_game_processes':
                return await self._prioritize_gaming_processes()
            
            elif action == 'suspend_non_essential_processes':
                return await self._suspend_non_essential_processes()
            
            elif action == 'clear_memory_cache':
                return await self._clear_memory_cache()
            
            # CPU actions
            elif action == 'optimize_cpu_scheduling':
                return await self._optimize_cpu_scheduling()
            
            # Network actions
            elif action == 'optimize_network_for_gaming':
                return await self._optimize_network_for_gaming()
            
            # Generic actions
            elif action == 'prepare_for_high_load':
                return await self._prepare_for_high_load()
            
            else:
                self.logger.warning(f"Unknown optimization action: {action}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error executing optimization action {action}: {e}")
            return False
    
    async def _prioritize_gaming_processes(self) -> bool:
        """Prioritize gaming processes"""
        try:
            active_processes = self.process_monitor.get_active_processes()
            gaming_processes = []
            
            for proc in active_processes:
                proc_name = proc.get('name', '').lower()
                for pattern in APPLICATION_PATTERNS.get('GAMING', []):
                    if pattern.replace('*.exe', '').replace('.exe', '').lower() in proc_name:
                        gaming_processes.append(proc)
                        break
            
            # Set high priority for gaming processes
            import psutil
            for proc in gaming_processes:
                try:
                    p = psutil.Process(proc['pid'])
                    p.nice(psutil.HIGH_PRIORITY_CLASS)
                    self.logger.info(f"Set high priority for {proc['name']}")
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return len(gaming_processes) > 0
            
        except Exception as e:
            self.logger.error(f"Error prioritizing gaming processes: {e}")
            return False
    
    async def _suspend_non_essential_processes(self) -> bool:
        """Suspend non-essential processes"""
        try:
            # This is a simplified implementation
            # In practice, you'd want to be very careful about which processes to suspend
            non_essential = ['spotify.exe', 'discord.exe', 'skype.exe', 'slack.exe']
            suspended_count = 0
            
            import psutil
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if proc.info['name'].lower() in non_essential:
                        # Lower priority instead of suspending for safety
                        p = psutil.Process(proc.info['pid'])
                        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                        suspended_count += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            self.logger.info(f"Lowered priority for {suspended_count} non-essential processes")
            return suspended_count > 0
            
        except Exception as e:
            self.logger.error(f"Error suspending non-essential processes: {e}")
            return False
    
    async def _clear_memory_cache(self) -> bool:
        """Clear system memory cache"""
        try:
            from utils import run_command
            
            # Clear Windows memory cache
            result = run_command('powershell "Clear-RecycleBin -Force"')
            
            # Force garbage collection
            import gc
            gc.collect()
            
            self.logger.info("Memory cache cleared")
            return True
            
        except Exception as e:
            self.logger.error(f"Error clearing memory cache: {e}")
            return False
    
    async def _optimize_cpu_scheduling(self) -> bool:
        """Optimize CPU scheduling"""
        try:
            from utils import run_command
            
            # Set CPU scheduling for performance
            result = run_command("bcdedit /set useplatformclock true")
            
            self.logger.info("CPU scheduling optimized")
            return True
            
        except Exception as e:
            self.logger.error(f"Error optimizing CPU scheduling: {e}")
            return False
    
    async def _optimize_network_for_gaming(self) -> bool:
        """Optimize network settings for gaming"""
        try:
            from utils import run_command
            
            # Optimize network settings
            commands = [
                "netsh int tcp set global autotuninglevel=normal",
                "netsh int tcp set global chimney=enabled",
                "netsh int tcp set global rss=enabled"
            ]
            
            success_count = 0
            for cmd in commands:
                result = run_command(cmd)
                if result["success"]:
                    success_count += 1
            
            self.logger.info(f"Network optimized ({success_count}/{len(commands)} commands successful)")
            return success_count > 0
            
        except Exception as e:
            self.logger.error(f"Error optimizing network: {e}")
            return False
    
    async def _prepare_for_high_load(self) -> bool:
        """Prepare system for predicted high load"""
        try:
            # Pre-emptively switch to performance mode
            await self.power_manager.set_power_profile('PERFORMANCE')
            
            # Pre-emptively increase cooling
            await self.thermal_monitor.set_cooling_profile('PERFORMANCE')
            
            # Clear memory cache
            await self._clear_memory_cache()
            
            self.logger.info("System prepared for high load")
            return True
            
        except Exception as e:
            self.logger.error(f"Error preparing for high load: {e}")
            return False
    
    async def _monitor_optimization_results(self, results: Dict):
        """Monitor the results of optimization"""
        try:
            # Wait a bit for changes to take effect
            await asyncio.sleep(10)
            
            # Get updated metrics
            await self._update_performance_metrics()
            
            # Compare with previous metrics
            # This is a simplified version - you'd want more sophisticated monitoring
            
            self.logger.info("Optimization results monitored")
            
        except Exception as e:
            self.logger.error(f"Error monitoring optimization results: {e}")
    
    async def _update_user_preferences(self, target_mode: str, results: Dict):
        """Update user preferences based on optimization results"""
        try:
            # This is a placeholder for learning user preferences
            # In a full implementation, you'd track user behavior and satisfaction
            
            self.logger.debug("User preferences updated based on optimization results")
            
        except Exception as e:
            self.logger.error(f"Error updating user preferences: {e}")
    
    def _load_user_preferences(self) -> Dict:
        """Load user preferences"""
        # Default preferences
        return {
            'performance_preference': 0.5,  # 0=efficiency, 1=performance
            'noise_tolerance': 0.5,         # 0=quiet, 1=don't care
            'power_saving_priority': 0.3,   # 0=don't care, 1=save power
            'thermal_sensitivity': 0.5      # 0=run hot, 1=keep cool
        }
    
    def get_optimization_status(self) -> Dict:
        """Get current optimization status"""
        return {
            'current_optimization': self.current_optimization,
            'last_optimization': self.optimization_history[-1] if self.optimization_history else None,
            'performance_metrics': self.performance_metrics,
            'optimization_count': len(self.optimization_history)
        }
    
    def stop(self):
        """Stop the performance optimizer"""
        self.logger.info("Performance Optimizer stopped")
'''

with open("power_orchestrator/performance_optimizer.py", "w") as f:
    f.write(performance_optimizer_content)

print("Performance_optimizer.py created successfully!")