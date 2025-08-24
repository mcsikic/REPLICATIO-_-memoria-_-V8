# entropy_memory_engine.py
"""
Entropy-based Memory Formation Engine
Based on scientific research on entropy and memory formation

The engine implements:
1. Entropic Associative Memory (EAM) principles
2. Thermodynamic memory trace formation
3. Information-theoretic entropy calculations
4. Time-based entropy evolution
"""

import numpy as np
from typing import List, Tuple, Dict, Any
import math
from scipy import signal
from scipy.spatial.distance import cdist

class EntropicMemoryEngine:
    """
    Implements entropy-based memory formation and degradation
    following principles from information theory and thermodynamics
    """
    
    def __init__(self):
        self.entropy_history = []
        self.memory_register = {}  # Associative Memory Register (AMR)
        
    def calculate_shannon_entropy(self, data: np.ndarray) -> float:
        """
        Calculate Shannon entropy of a data distribution
        H(X) = -Σ p(x) * log2(p(x))
        """
        # Normalize data to probabilities
        if data.size == 0:
            return 0
        
        # Create histogram
        hist, _ = np.histogram(data, bins=50)
        hist = hist[hist > 0]  # Remove zero bins
        
        # Convert to probabilities
        prob = hist / hist.sum()
        
        # Calculate entropy
        entropy = -np.sum(prob * np.log2(prob + 1e-10))
        return entropy
    
    def calculate_spatial_entropy(self, points: List[Tuple[float, float]]) -> float:
        """
        Calculate spatial entropy based on point distribution
        Higher entropy = more disorder/randomness in spatial arrangement
        """
        if len(points) < 2:
            return 0
        
        points_array = np.array(points)
        
        # Calculate pairwise distances
        distances = cdist(points_array, points_array)
        
        # Get upper triangle (unique distances)
        upper_distances = distances[np.triu_indices_from(distances, k=1)]
        
        # Calculate entropy of distance distribution
        return self.calculate_shannon_entropy(upper_distances)
    
    def thermodynamic_trace_formation(self, strokes: List[List[Tuple[float, float]]], 
                                     temperature: float = 1.0,
                                     time_hours: float = 0) -> List[List[Tuple[float, float]]]:
        """
        Model thermodynamic memory trace formation
        - Lower temperature = more stable memories (less entropy increase)
        - Higher temperature = faster degradation (more entropy increase)
        - Time increases entropy following thermodynamic arrow
        """
        transformed_strokes = []
        
        # Calculate time-based entropy increase (following 2nd law)
        entropy_increase = np.log1p(time_hours) * temperature
        
        for stroke in strokes:
            if len(stroke) < 2:
                transformed_strokes.append(stroke)
                continue
            
            points = np.array(stroke)
            
            # Apply thermodynamic noise (Brownian motion simulation)
            thermal_noise = np.random.normal(0, temperature * np.sqrt(entropy_increase + 0.1), points.shape)
            
            # Add correlation decay (memory trace degradation)
            correlation_factor = np.exp(-entropy_increase * 0.1)
            
            # Transform points
            transformed = points * correlation_factor + thermal_noise
            
            # Apply information loss (coarse-graining)
            if entropy_increase > 0.5:
                # Reduce resolution as entropy increases
                decimation_factor = int(1 + entropy_increase)
                if decimation_factor < len(transformed):
                    indices = np.linspace(0, len(transformed)-1, len(transformed)//decimation_factor, dtype=int)
                    transformed = transformed[indices]
            
            transformed_strokes.append([(x, y) for x, y in transformed])
        
        return transformed_strokes
    
    def entropic_associative_memory(self, strokes: List[List[Tuple[float, float]]],
                                   memory_key: str,
                                   operation: str = 'register') -> Any:
        """
        Implement Entropic Associative Memory (EAM) operations:
        - λ-register: Store information in indeterminate form
        - η-recognition: Pattern recognition based on entropy
        - β-retrieval: Retrieve stored patterns
        """
        
        if operation == 'register':
            # λ-register operation: Store with entropy signature
            entropy_signature = []
            for stroke in strokes:
                entropy_signature.append(self.calculate_spatial_entropy(stroke))
            
            self.memory_register[memory_key] = {
                'strokes': strokes,
                'entropy_signature': entropy_signature,
                'total_entropy': np.mean(entropy_signature)
            }
            return entropy_signature
        
        elif operation == 'recognition':
            # η-recognition: Find similar patterns based on entropy
            if memory_key not in self.memory_register:
                return None
            
            stored = self.memory_register[memory_key]
            current_entropy = []
            for stroke in strokes:
                current_entropy.append(self.calculate_spatial_entropy(stroke))
            
            # Calculate entropy similarity
            similarity = 1.0 / (1.0 + np.abs(np.mean(current_entropy) - stored['total_entropy']))
            return similarity
        
        elif operation == 'retrieval':
            # β-retrieval: Retrieve with entropy-based reconstruction
            if memory_key not in self.memory_register:
                return strokes
            
            stored = self.memory_register[memory_key]
            return stored['strokes']
    
    def entropy_driven_transformation(self, strokes: List[List[Tuple[float, float]]],
                                    entropy_target: float = 0.5,
                                    iterations: int = 10) -> List[List[Tuple[float, float]]]:
        """
        Transform strokes to achieve target entropy level
        Low entropy = ordered, crystalline patterns
        High entropy = disordered, fluid patterns
        """
        current_strokes = [stroke.copy() for stroke in strokes]
        
        for iteration in range(iterations):
            current_entropy = np.mean([self.calculate_spatial_entropy(s) for s in current_strokes])
            
            # Calculate entropy difference
            entropy_diff = entropy_target - current_entropy
            
            transformed_strokes = []
            for stroke in current_strokes:
                if len(stroke) < 2:
                    transformed_strokes.append(stroke)
                    continue
                
                points = np.array(stroke)
                
                if entropy_diff > 0:
                    # Increase entropy: Add noise and randomization
                    noise = np.random.normal(0, abs(entropy_diff) * 2, points.shape)
                    points = points + noise
                    
                    # Random point shuffling for high entropy
                    if entropy_diff > 0.3:
                        shuffle_idx = np.random.permutation(len(points))[:len(points)//4]
                        points[shuffle_idx] = points[np.random.permutation(shuffle_idx)]
                else:
                    # Decrease entropy: Smoothing and ordering
                    # Apply moving average
                    window = min(5, len(points))
                    if window > 1:
                        points[:, 0] = np.convolve(points[:, 0], np.ones(window)/window, mode='same')
                        points[:, 1] = np.convolve(points[:, 1], np.ones(window)/window, mode='same')
                    
                    # Snap to grid for very low entropy
                    if entropy_target < 0.2:
                        grid_size = 5
                        points = np.round(points / grid_size) * grid_size
                
                transformed_strokes.append([(x, y) for x, y in points])
            
            current_strokes = transformed_strokes
            
            # Check if target reached
            new_entropy = np.mean([self.calculate_spatial_entropy(s) for s in current_strokes])
            if abs(new_entropy - entropy_target) < 0.05:
                break
        
        return current_strokes
    
    def multimodal_entropy_fusion(self, strokes_list: List[List[List[Tuple[float, float]]]],
                                 modalities: List[str]) -> List[List[Tuple[float, float]]]:
        """
        Fuse multiple perceptual modalities based on their entropy contributions
        Following EAM principle of multimodal memory storage
        """
        if not strokes_list:
            return []
        
        # Calculate entropy for each modality
        modality_entropies = []
        for strokes in strokes_list:
            entropy = np.mean([self.calculate_spatial_entropy(s) for s in strokes])
            modality_entropies.append(entropy)
        
        # Normalize entropies to weights
        total_entropy = sum(modality_entropies)
        weights = [e/total_entropy if total_entropy > 0 else 1/len(modality_entropies) 
                  for e in modality_entropies]
        
        # Weighted fusion of strokes
        fused_strokes = []
        max_strokes = max(len(s) for s in strokes_list)
        
        for i in range(max_strokes):
            fused_stroke = []
            for j, strokes in enumerate(strokes_list):
                if i < len(strokes) and strokes[i]:
                    # Weight contribution by entropy
                    weighted_stroke = [(p[0] * weights[j], p[1] * weights[j]) 
                                     for p in strokes[i]]
                    if not fused_stroke:
                        fused_stroke = weighted_stroke
                    else:
                        # Combine strokes
                        for k in range(min(len(fused_stroke), len(weighted_stroke))):
                            fused_stroke[k] = (fused_stroke[k][0] + weighted_stroke[k][0],
                                             fused_stroke[k][1] + weighted_stroke[k][1])
            
            if fused_stroke:
                fused_strokes.append(fused_stroke)
        
        return fused_strokes
    
    def generate_entropy_timeline(self, strokes: List[List[Tuple[float, float]]],
                                 time_stages: List[float],
                                 emotion: str = "neutral") -> Tuple[List[List[List[Tuple[float, float]]]], Dict]:
        """
        Generate memory evolution timeline based on entropy increase over time
        Following thermodynamic arrow of time
        """
        stages = []
        metadata = {
            'initial_entropy': np.mean([self.calculate_spatial_entropy(s) for s in strokes]),
            'stages': []
        }
        
        # Emotion affects temperature (rate of entropy increase)
        emotion_temperatures = {
            'anxiety': 1.5,      # High temperature, rapid degradation
            'melancholy': 0.8,   # Low temperature, slow change
            'euphoria': 2.0,     # Very high, chaotic changes
            'nostalgia': 0.6,    # Very low, preserved memories
            'confusion': 1.8,    # High disorder
            'clarity': 0.3,      # Low entropy, crystalline
            'neutral': 1.0
        }
        
        temperature = emotion_temperatures.get(emotion, 1.0)
        
        for time_hours in time_stages:
            # Apply thermodynamic trace formation
            stage_strokes = self.thermodynamic_trace_formation(
                strokes, temperature, time_hours
            )
            
            # Calculate entropy metrics
            stage_entropy = np.mean([self.calculate_spatial_entropy(s) for s in stage_strokes])
            
            # Store in associative memory
            memory_key = f"{emotion}_t{time_hours}"
            self.entropic_associative_memory(stage_strokes, memory_key, 'register')
            
            stages.append(stage_strokes)
            metadata['stages'].append({
                'time_hours': time_hours,
                'entropy': stage_entropy,
                'entropy_increase': stage_entropy - metadata['initial_entropy'],
                'temperature': temperature,
                'memory_key': memory_key
            })
        
        metadata['final_entropy'] = metadata['stages'][-1]['entropy']
        metadata['total_entropy_increase'] = metadata['final_entropy'] - metadata['initial_entropy']
        
        return stages, metadata

# Global engine instance
ENTROPY_ENGINE = EntropicMemoryEngine()