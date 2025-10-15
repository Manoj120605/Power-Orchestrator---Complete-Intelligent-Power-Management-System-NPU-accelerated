# Create main.py - the main entry point for Power Orchestrator
main_content = '''"""
Power Orchestrator - Main Application Entry Point
Intelligent Power Management System with NPU Acceleration
"""

import asyncio
import logging
import sys
import threading
import time
import signal
from datetime import datetime
from pathlib import Path

# Import local modules
from config import *
from power_manager import PowerManager
from process_monitor import ProcessMonitor
from thermal_monitor import ThermalMonitor
from predictive_engine import PredictiveEngine
from performance_optimizer import PerformanceOptimizer
from utils import setup_logging, is_admin, ensure_admin_rights

class PowerOrchestrator:
    """Main orchestrator class that coordinates all power management components"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.running = False
        
        # Initialize all components
        self.power_manager = None
        self.process_monitor = None
        self.thermal_monitor = None
        self.predictive_engine = None
        self.performance_optimizer = None
        
        # Threading
        self.main_loop_thread = None
        self.monitoring_thread = None
        
        # System state
        self.current_mode = "BALANCED"
        self.last_optimization = datetime.now()
        
    async def initialize(self):
        """Initialize all system components"""
        try:
            self.logger.info("Initializing Power Orchestrator...")
            
            # Check admin privileges
            if not is_admin():
                self.logger.warning("Running without admin privileges. Some features may be limited.")
            
            # Initialize components in order
            self.power_manager = PowerManager()
            await self.power_manager.initialize()
            
            self.process_monitor = ProcessMonitor()
            await self.process_monitor.initialize()
            
            self.thermal_monitor = ThermalMonitor()
            await self.thermal_monitor.initialize()
            
            self.predictive_engine = PredictiveEngine()
            await self.predictive_engine.initialize()
            
            self.performance_optimizer = PerformanceOptimizer(
                self.power_manager,
                self.process_monitor,
                self.thermal_monitor,
                self.predictive_engine
            )
            await self.performance_optimizer.initialize()
            
            self.logger.info("Power Orchestrator initialized successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Power Orchestrator: {e}")
            return False
    
    async def start(self):
        """Start the power orchestrator"""
        if not await self.initialize():
            self.logger.error("Initialization failed. Exiting.")
            return False
        
        self.running = True
        self.logger.info("Starting Power Orchestrator...")
        
        # Start monitoring threads
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        # Start main orchestration loop
        self.main_loop_thread = threading.Thread(target=self._main_loop, daemon=True)
        self.main_loop_thread.start()
        
        self.logger.info("Power Orchestrator started successfully!")
        return True
    
    def stop(self):
        """Stop the power orchestrator"""
        self.logger.info("Stopping Power Orchestrator...")
        self.running = False
        
        # Stop components
        if self.power_manager:
            self.power_manager.stop()
        if self.process_monitor:
            self.process_monitor.stop()
        if self.thermal_monitor:
            self.thermal_monitor.stop()
        if self.predictive_engine:
            self.predictive_engine.stop()
        if self.performance_optimizer:
            self.performance_optimizer.stop()
        
        self.logger.info("Power Orchestrator stopped.")
    
    def _monitoring_loop(self):
        """Continuous monitoring loop"""
        while self.running:
            try:
                # Update system metrics
                if self.process_monitor:
                    self.process_monitor.update_metrics()
                
                if self.thermal_monitor:
                    self.thermal_monitor.update_temperatures()
                
                # Sleep for monitoring interval
                time.sleep(MONITORING_SETTINGS["UPDATE_INTERVAL"])
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(10)  # Wait longer on error
    
    def _main_loop(self):
        """Main orchestration logic loop"""
        while self.running:
            try:
                current_time = datetime.now()
                
                # Get current system state
                system_state = self._get_system_state()
                
                # Get predictions from NPU engine
                predictions = self.predictive_engine.get_predictions()
                
                # Determine optimal power mode
                optimal_mode = self._determine_optimal_mode(system_state, predictions)
                
                # Apply optimizations if needed
                if optimal_mode != self.current_mode or self._should_optimize():
                    await self._apply_optimizations(optimal_mode, system_state)
                
                # Update predictive models
                if current_time.hour != self.last_optimization.hour:
                    await self._update_models()
                    self.last_optimization = current_time
                
                # Sleep for optimization interval
                time.sleep(OPTIMIZATION_SETTINGS["OPTIMIZATION_INTERVAL"])
                
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}")
                time.sleep(30)  # Wait longer on error
    
    def _get_system_state(self):
        """Get current system state"""
        return {
            "cpu_usage": self.process_monitor.get_cpu_usage() if self.process_monitor else 0,
            "memory_usage": self.process_monitor.get_memory_usage() if self.process_monitor else 0,
            "temperature": self.thermal_monitor.get_cpu_temperature() if self.thermal_monitor else 0,
            "active_processes": self.process_monitor.get_active_processes() if self.process_monitor else [],
            "power_source": self.power_manager.get_power_source() if self.power_manager else "AC",
            "battery_level": self.power_manager.get_battery_level() if self.power_manager else 100,
            "current_power_plan": self.power_manager.get_current_plan() if self.power_manager else "BALANCED"
        }
    
    def _determine_optimal_mode(self, system_state, predictions):
        """Determine the optimal power mode based on system state and predictions"""
        # Emergency conditions first
        if system_state["temperature"] > THERMAL_SETTINGS["CRITICAL_TEMP_THRESHOLD"]:
            return "ECO"
        
        if system_state["battery_level"] < RESOURCE_LIMITS["EMERGENCY_MODE_BATTERY"]:
            return "ECO"
        
        # Check for gaming applications
        gaming_apps = self._detect_application_type(system_state["active_processes"], "GAMING")
        if gaming_apps and system_state["power_source"] == "AC":
            return "GAMING"
        
        # Check for high-performance tasks
        rendering_apps = self._detect_application_type(system_state["active_processes"], "3D_RENDERING")
        video_editing_apps = self._detect_application_type(system_state["active_processes"], "VIDEO_EDITING")
        
        if (rendering_apps or video_editing_apps) and system_state["power_source"] == "AC":
            return "PERFORMANCE"
        
        # Use predictions for future planning
        if predictions and predictions.get("high_load_predicted"):
            # Pre-emptively switch to performance mode
            if system_state["power_source"] == "AC":
                return "PERFORMANCE"
        
        # Default logic based on current load
        if system_state["cpu_usage"] > 80 and system_state["power_source"] == "AC":
            return "PERFORMANCE"
        elif system_state["power_source"] == "Battery" and system_state["battery_level"] < 30:
            return "ECO"
        else:
            return "BALANCED"
    
    def _detect_application_type(self, processes, app_type):
        """Detect if specific application types are running"""
        if not processes:
            return []
        
        patterns = APPLICATION_PATTERNS.get(app_type, [])
        detected = []
        
        for process in processes:
            process_name = process.get("name", "").lower()
            for pattern in patterns:
                if pattern.replace("*.exe", "").replace(".exe", "") in process_name:
                    detected.append(process)
                    break
        
        return detected
    
    def _should_optimize(self):
        """Check if optimization is needed"""
        return (datetime.now() - self.last_optimization).total_seconds() > OPTIMIZATION_SETTINGS["OPTIMIZATION_INTERVAL"]
    
    async def _apply_optimizations(self, mode, system_state):
        """Apply power optimizations"""
        try:
            self.logger.info(f"Applying optimization: switching to {mode} mode")
            
            # Switch power profile
            if self.power_manager:
                await self.power_manager.set_power_profile(mode)
            
            # Adjust thermal settings
            if self.thermal_monitor:
                await self.thermal_monitor.adjust_cooling_profile(mode, system_state["temperature"])
            
            # Optimize performance
            if self.performance_optimizer:
                await self.performance_optimizer.optimize(mode, system_state)
            
            self.current_mode = mode
            self.logger.info(f"Successfully switched to {mode} mode")
            
        except Exception as e:
            self.logger.error(f"Failed to apply optimizations: {e}")
    
    async def _update_models(self):
        """Update predictive models"""
        try:
            if self.predictive_engine:
                await self.predictive_engine.update_models()
            self.logger.info("Models updated successfully")
        except Exception as e:
            self.logger.error(f"Failed to update models: {e}")
    
    def get_status(self):
        """Get current orchestrator status"""
        return {
            "running": self.running,
            "current_mode": self.current_mode,
            "components": {
                "power_manager": bool(self.power_manager),
                "process_monitor": bool(self.process_monitor),
                "thermal_monitor": bool(self.thermal_monitor),
                "predictive_engine": bool(self.predictive_engine),
                "performance_optimizer": bool(self.performance_optimizer)
            },
            "last_optimization": self.last_optimization.isoformat() if self.last_optimization else None
        }

# Global orchestrator instance
orchestrator = None

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global orchestrator
    if orchestrator:
        orchestrator.stop()
    sys.exit(0)

def main():
    """Main entry point"""
    global orchestrator
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("="*50)
    logger.info("Power Orchestrator Starting...")
    logger.info(f"Version: {VERSION_INFO['VERSION']}")
    logger.info("="*50)
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create and start orchestrator
        orchestrator = PowerOrchestrator()
        
        # Start the orchestrator
        if asyncio.run(orchestrator.start()):
            logger.info("Power Orchestrator is running. Press Ctrl+C to stop.")
            
            # Keep the main thread alive
            while orchestrator.running:
                time.sleep(1)
        else:
            logger.error("Failed to start Power Orchestrator")
            return 1
    
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1
    finally:
        if orchestrator:
            orchestrator.stop()
    
    logger.info("Power Orchestrator shutdown complete.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
'''

with open("power_orchestrator/main.py", "w") as f:
    f.write(main_content)

print("Main.py created successfully!")