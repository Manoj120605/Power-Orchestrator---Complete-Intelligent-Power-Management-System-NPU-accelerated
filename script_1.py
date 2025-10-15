# Create requirements.txt file
requirements_content = """
# Core dependencies
psutil>=5.9.0
numpy>=1.21.0
scikit-learn>=1.3.0
pandas>=1.5.0
sqlite3
json
threading
asyncio
datetime
logging
os
sys
platform
time
schedule>=1.2.0

# NPU acceleration (Intel)
intel-npu-acceleration-library>=1.0.0

# Windows specific
pywin32>=306
wmi>=1.5.1

# Machine learning
torch>=2.0.0
transformers>=4.30.0

# Optional for advanced features
opencv-python>=4.8.0
matplotlib>=3.7.0
seaborn>=0.12.0

# Thermal monitoring
openhardwaremonitor-python>=0.1.0

# GUI (optional)
tkinter

# Configuration
pyyaml>=6.0
"""

with open("power_orchestrator/requirements.txt", "w") as f:
    f.write(requirements_content.strip())

print("Requirements.txt created successfully!")