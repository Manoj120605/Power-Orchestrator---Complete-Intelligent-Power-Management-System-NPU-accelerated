# Create the power profiles JSON configuration
power_profiles_content = '''{
  "ECO": {
    "name": "Eco Mode",
    "description": "Maximum power efficiency with reduced performance",
    "cpu_max_frequency": 50,
    "gpu_power_limit": 30,
    "display_brightness": 30,
    "network_throttle": true,
    "background_apps_limit": 5,
    "sleep_timeout": 5,
    "hibernate_timeout": 15,
    "disk_timeout": 10
  },
  "BALANCED": {
    "name": "Balanced Mode",
    "description": "Optimal balance between performance and power efficiency",
    "cpu_max_frequency": 80,
    "gpu_power_limit": 70,
    "display_brightness": 70,
    "network_throttle": false,
    "background_apps_limit": 15,
    "sleep_timeout": 10,
    "hibernate_timeout": 30,
    "disk_timeout": 20
  },
  "PERFORMANCE": {
    "name": "Performance Mode",
    "description": "Maximum performance with higher power consumption",
    "cpu_max_frequency": 100,
    "gpu_power_limit": 100,
    "display_brightness": 100,
    "network_throttle": false,
    "background_apps_limit": 50,
    "sleep_timeout": 30,
    "hibernate_timeout": 60,
    "disk_timeout": 0
  },
  "GAMING": {
    "name": "Gaming Mode",
    "description": "Optimized for gaming with maximum performance and thermal management",
    "cpu_max_frequency": 100,
    "gpu_power_limit": 100,
    "display_brightness": 80,
    "network_throttle": false,
    "background_apps_limit": 10,
    "priority_boost": true,
    "thermal_boost": true,
    "sleep_timeout": 0,
    "hibernate_timeout": 0,
    "disk_timeout": 0,
    "game_mode": true,
    "network_optimization": true
  }
}'''

with open("power_orchestrator/data/power_profiles.json", "w") as f:
    f.write(power_profiles_content)

print("Power profiles JSON created!")