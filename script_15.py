# Create the thermal prediction model
thermal_predictor_content = '''"""
Thermal Prediction Model
Advanced thermal behavior prediction for proactive cooling management
"""

import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from collections import deque

class ThermalPredictor:
    """Advanced thermal prediction model"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.temperature_history = deque(maxlen=500)
        self.load_history = deque(maxlen=500)
        self.thermal_coefficients = {
            'cpu_thermal_constant': 0.6,
            'gpu_thermal_constant': 0.4,
            'ambient_factor': 0.1,
            'cooling_efficiency': 0.7
        }
        
    def add_data_point(self, cpu_usage: float, gpu_usage: float, temperature: float, 
                      cooling_profile: str, timestamp: datetime = None):
        """Add new data point for thermal learning"""
        try:
            if timestamp is None:
                timestamp = datetime.now()
            
            data_point = {
                'timestamp': timestamp,
                'cpu_usage': cpu_usage,
                'gpu_usage': gpu_usage,
                'temperature': temperature,
                'cooling_profile': cooling_profile
            }
            
            self.temperature_history.append(data_point)
            
            # Update thermal coefficients based on observations
            self._update_thermal_model()
            
        except Exception as e:
            self.logger.error(f"Error adding thermal data point: {e}")
    
    def predict_temperature(self, cpu_load: float, gpu_load: float, 
                          cooling_profile: str, minutes_ahead: int = 10) -> Dict:
        """Predict temperature based on expected load"""
        try:
            # Base temperature prediction
            base_temp = self._calculate_base_temperature(cpu_load, gpu_load)
            
            # Cooling adjustment
            cooling_factor = self._get_cooling_factor(cooling_profile)
            predicted_temp = base_temp * cooling_factor
            
            # Thermal inertia (temperature doesn't change instantly)
            current_temp = self._get_current_temperature()
            if current_temp:
                # Weighted average with thermal inertia
                time_factor = min(1.0, minutes_ahead / 15.0)  # 15 minutes for full effect
                predicted_temp = current_temp + (predicted_temp - current_temp) * time_factor
            
            # Ambient temperature adjustment (simplified)
            ambient_adjustment = self._get_ambient_adjustment()
            predicted_temp += ambient_adjustment
            
            # Calculate confidence based on data availability
            confidence = self._calculate_prediction_confidence()
            
            # Determine thermal risk level
            risk_level = self._assess_thermal_risk(predicted_temp)
            
            return {
                'predicted_temperature': max(25, min(100, predicted_temp)),
                'confidence': confidence,
                'risk_level': risk_level,
                'cooling_recommendation': self._recommend_cooling_action(predicted_temp),
                'time_to_threshold': self._estimate_time_to_threshold(predicted_temp, cpu_load),
                'prediction_method': 'thermal_model'
            }
            
        except Exception as e:
            self.logger.error(f"Error predicting temperature: {e}")
            return self._fallback_thermal_prediction()
    
    def _calculate_base_temperature(self, cpu_load: float, gpu_load: float) -> float:
        """Calculate base temperature from component loads"""
        try:
            # Thermal model: T = T_ambient + (CPU_load * C_cpu) + (GPU_load * C_gpu)
            ambient_temp = 25.0  # Assume 25°C ambient
            
            cpu_contribution = cpu_load * self.thermal_coefficients['cpu_thermal_constant']
            gpu_contribution = gpu_load * self.thermal_coefficients['gpu_thermal_constant']
            
            base_temp = ambient_temp + cpu_contribution + gpu_contribution
            
            return base_temp
            
        except Exception as e:
            self.logger.error(f"Error calculating base temperature: {e}")
            return 50.0  # Fallback temperature
    
    def _get_cooling_factor(self, cooling_profile: str) -> float:
        """Get cooling effectiveness factor"""
        cooling_factors = {
            'SILENT': 1.2,      # Less effective cooling
            'NORMAL': 1.0,      # Baseline
            'PERFORMANCE': 0.85, # Better cooling
            'AGGRESSIVE': 0.7,   # Much better cooling
            'EMERGENCY': 0.6     # Maximum cooling
        }
        
        return cooling_factors.get(cooling_profile, 1.0)
    
    def _get_current_temperature(self) -> Optional[float]:
        """Get most recent temperature reading"""
        if self.temperature_history:
            return self.temperature_history[-1]['temperature']
        return None
    
    def _get_ambient_adjustment(self) -> float:
        """Get ambient temperature adjustment"""
        # This would ideally use actual ambient temperature sensors
        # For now, use time-based estimation
        current_hour = datetime.now().hour
        
        if 10 <= current_hour <= 16:  # Daytime - warmer
            return 2.0
        elif 22 <= current_hour or current_hour <= 6:  # Night - cooler
            return -2.0
        else:  # Morning/evening
            return 0.0
    
    def _calculate_prediction_confidence(self) -> float:
        """Calculate confidence in thermal prediction"""
        try:
            # Base confidence on amount of historical data
            data_points = len(self.temperature_history)
            base_confidence = min(1.0, data_points / 100.0)  # Max confidence with 100+ points
            
            # Reduce confidence if data is stale
            if self.temperature_history:
                latest_data = self.temperature_history[-1]['timestamp']
                age_minutes = (datetime.now() - latest_data).total_seconds() / 60
                age_penalty = min(0.5, age_minutes / 60.0)  # Reduce by up to 50% for 1+ hour old data
                base_confidence *= (1.0 - age_penalty)
            
            return max(0.1, base_confidence)
            
        except Exception as e:
            self.logger.error(f"Error calculating prediction confidence: {e}")
            return 0.5
    
    def _assess_thermal_risk(self, predicted_temp: float) -> str:
        """Assess thermal risk level"""
        if predicted_temp >= 85:
            return 'CRITICAL'
        elif predicted_temp >= 75:
            return 'HIGH'
        elif predicted_temp >= 65:
            return 'MODERATE'
        else:
            return 'LOW'
    
    def _recommend_cooling_action(self, predicted_temp: float) -> str:
        """Recommend cooling action based on predicted temperature"""
        if predicted_temp >= 85:
            return 'emergency_cooling'
        elif predicted_temp >= 80:
            return 'aggressive_cooling'
        elif predicted_temp >= 70:
            return 'increase_cooling'
        elif predicted_temp >= 60:
            return 'maintain_cooling'
        else:
            return 'reduce_cooling'
    
    def _estimate_time_to_threshold(self, predicted_temp: float, current_load: float) -> Optional[int]:
        """Estimate time to reach thermal threshold"""
        try:
            threshold_temp = 80.0  # High temperature threshold
            
            if predicted_temp <= threshold_temp:
                return None  # Won't reach threshold
            
            # Simple linear estimation (in practice, use thermal time constants)
            current_temp = self._get_current_temperature() or 50.0
            temp_rise_rate = (predicted_temp - current_temp) / 10.0  # Per minute
            
            if temp_rise_rate <= 0:
                return None
            
            time_to_threshold = (threshold_temp - current_temp) / temp_rise_rate
            return max(1, int(time_to_threshold))
            
        except Exception as e:
            self.logger.error(f"Error estimating time to threshold: {e}")
            return None
    
    def _update_thermal_model(self):
        """Update thermal model coefficients based on observed data"""
        try:
            if len(self.temperature_history) < 10:
                return  # Not enough data
            
            # Simple adaptive learning (in practice, use more sophisticated methods)
            recent_data = list(self.temperature_history)[-20:]  # Last 20 points
            
            # Calculate average thermal response
            total_cpu_thermal = 0
            total_gpu_thermal = 0
            count = 0
            
            for data in recent_data:
                if data['temperature'] > 30:  # Valid temperature reading
                    cpu_contribution = data['cpu_usage'] * 0.01 * (data['temperature'] - 25)
                    gpu_contribution = data['gpu_usage'] * 0.01 * (data['temperature'] - 25)
                    
                    total_cpu_thermal += cpu_contribution
                    total_gpu_thermal += gpu_contribution
                    count += 1
            
            if count > 0:
                avg_cpu_thermal = total_cpu_thermal / count
                avg_gpu_thermal = total_gpu_thermal / count
                
                # Update coefficients with learning rate
                learning_rate = 0.1
                
                if avg_cpu_thermal > 0:
                    self.thermal_coefficients['cpu_thermal_constant'] = (
                        (1 - learning_rate) * self.thermal_coefficients['cpu_thermal_constant'] +
                        learning_rate * min(1.0, avg_cpu_thermal)
                    )
                
                if avg_gpu_thermal > 0:
                    self.thermal_coefficients['gpu_thermal_constant'] = (
                        (1 - learning_rate) * self.thermal_coefficients['gpu_thermal_constant'] +
                        learning_rate * min(1.0, avg_gpu_thermal)
                    )
            
        except Exception as e:
            self.logger.error(f"Error updating thermal model: {e}")
    
    def _fallback_thermal_prediction(self) -> Dict:
        """Fallback thermal prediction"""
        return {
            'predicted_temperature': 55.0,
            'confidence': 0.2,
            'risk_level': 'MODERATE',
            'cooling_recommendation': 'maintain_cooling',
            'time_to_threshold': None,
            'prediction_method': 'fallback'
        }
    
    def predict_cooling_requirements(self, workload_profile: Dict, duration_minutes: int) -> Dict:
        """Predict cooling requirements for a planned workload"""
        try:
            cpu_load = workload_profile.get('cpu_usage', 50)
            gpu_load = workload_profile.get('gpu_usage', 30)
            
            # Predict temperature progression over time
            temp_progression = []
            current_temp = self._get_current_temperature() or 45.0
            
            for minute in range(0, duration_minutes, 5):  # Every 5 minutes
                predicted = self.predict_temperature(cpu_load, gpu_load, 'NORMAL', minute)
                temp_progression.append({
                    'time': minute,
                    'temperature': predicted['predicted_temperature']
                })
                current_temp = predicted['predicted_temperature']
            
            # Find maximum temperature
            max_temp = max(point['temperature'] for point in temp_progression)
            
            # Recommend cooling profile
            if max_temp >= 85:
                recommended_profile = 'AGGRESSIVE'
            elif max_temp >= 75:
                recommended_profile = 'PERFORMANCE'
            elif max_temp >= 65:
                recommended_profile = 'NORMAL'
            else:
                recommended_profile = 'SILENT'
            
            return {
                'temperature_progression': temp_progression,
                'max_predicted_temperature': max_temp,
                'recommended_cooling_profile': recommended_profile,
                'thermal_headroom': max(0, 80 - max_temp),
                'cooling_preparation_needed': max_temp > 70,
                'estimated_cooling_power': self._estimate_cooling_power_needed(max_temp)
            }
            
        except Exception as e:
            self.logger.error(f"Error predicting cooling requirements: {e}")
            return {
                'max_predicted_temperature': 60.0,
                'recommended_cooling_profile': 'NORMAL',
                'thermal_headroom': 20.0,
                'cooling_preparation_needed': False
            }
    
    def _estimate_cooling_power_needed(self, max_temp: float) -> str:
        """Estimate cooling power requirements"""
        if max_temp >= 85:
            return 'maximum'
        elif max_temp >= 75:
            return 'high'
        elif max_temp >= 65:
            return 'moderate'
        else:
            return 'low'
    
    def get_thermal_trends(self) -> Dict:
        """Get thermal trends analysis"""
        try:
            if not self.temperature_history:
                return {'trend': 'no_data'}
            
            recent_temps = [point['temperature'] for point in list(self.temperature_history)[-10:]]
            
            if len(recent_temps) < 3:
                return {'trend': 'insufficient_data'}
            
            # Calculate trend
            temp_change = recent_temps[-1] - recent_temps[0]
            
            if temp_change > 5:
                trend = 'rising_fast'
            elif temp_change > 2:
                trend = 'rising'
            elif temp_change < -5:
                trend = 'falling_fast'
            elif temp_change < -2:
                trend = 'falling'
            else:
                trend = 'stable'
            
            return {
                'trend': trend,
                'temperature_change': temp_change,
                'current_temperature': recent_temps[-1],
                'average_temperature': sum(recent_temps) / len(recent_temps),
                'temperature_stability': abs(max(recent_temps) - min(recent_temps))
            }
            
        except Exception as e:
            self.logger.error(f"Error getting thermal trends: {e}")
            return {'trend': 'error'}

# Global instance
thermal_predictor = ThermalPredictor()
'''

with open("power_orchestrator/models/thermal_predictor.py", "w") as f:
    f.write(thermal_predictor_content)

print("Thermal predictor model created!")