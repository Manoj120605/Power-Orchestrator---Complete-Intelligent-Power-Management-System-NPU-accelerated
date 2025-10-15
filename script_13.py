# Create the thermal profiles JSON configuration
thermal_profiles_content = '''{
  "SILENT": {
    "name": "Silent Mode",
    "description": "Minimal fan noise with passive cooling",
    "fan_speed": 30,
    "aggressive_throttling": false,
    "temperature_target": 75,
    "fan_curve": {
      "40": 20,
      "50": 25,
      "60": 30,
      "70": 40,
      "80": 60
    },
    "thermal_throttling_threshold": 85
  },
  "NORMAL": {
    "name": "Normal Mode",
    "description": "Balanced cooling with moderate fan speeds",
    "fan_speed": 60,
    "aggressive_throttling": false,
    "temperature_target": 70,
    "fan_curve": {
      "40": 30,
      "50": 40,
      "60": 50,
      "70": 65,
      "80": 80
    },
    "thermal_throttling_threshold": 80
  },
  "PERFORMANCE": {
    "name": "Performance Mode",
    "description": "Active cooling to maintain performance",
    "fan_speed": 80,
    "aggressive_throttling": false,
    "temperature_target": 65,
    "fan_curve": {
      "40": 40,
      "50": 50,
      "60": 65,
      "70": 80,
      "80": 90
    },
    "thermal_throttling_threshold": 75
  },
  "AGGRESSIVE": {
    "name": "Aggressive Mode",
    "description": "Maximum cooling with thermal throttling",
    "fan_speed": 100,
    "aggressive_throttling": true,
    "temperature_target": 60,
    "fan_curve": {
      "40": 50,
      "50": 60,
      "60": 75,
      "70": 90,
      "80": 100
    },
    "thermal_throttling_threshold": 70
  },
  "EMERGENCY": {
    "name": "Emergency Mode",
    "description": "Emergency thermal protection",
    "fan_speed": 100,
    "aggressive_throttling": true,
    "temperature_target": 55,
    "fan_curve": {
      "40": 80,
      "50": 90,
      "60": 100,
      "70": 100,
      "80": 100
    },
    "thermal_throttling_threshold": 65,
    "emergency_shutdown_threshold": 95
  }
}'''

with open("power_orchestrator/data/thermal_profiles.json", "w") as f:
    f.write(thermal_profiles_content)

print("Thermal profiles JSON created!")