"""
Neurological Memory Engine
--------------------------
A scientifically-grounded memory formation and decay system based on
actual neuroscience research. No more toy filters.

Core Principles:
1. Hebbian Learning: "Neurons that fire together, wire together"
2. Attention-driven encoding: Saccadic movements, foveal vs peripheral
3. Emotional consolidation: Amygdala-hippocampus interaction
4. Temporal dynamics: Circadian rhythms, REM consolidation
5. Interference patterns: How memories corrupt each other

Author: MCSK + Claude
License: MIT
"""

import numpy as np
import math
from typing import List, Tuple, Dict, Optional, Set
from dataclasses import dataclass, field
from collections import defaultdict
import random
from scipy.spatial import KDTree
from scipy.stats import levy_stable
import logging

# Import entropy engine for enhanced memory formation
from entropy_memory_engine import ENTROPY_ENGINE

logger = logging.getLogger("neurological_memory")

# Type definitions
Point = Tuple[float, float]
Stroke = List[Point]
Connection = Tuple[int, int, float]  # stroke1_idx, stroke2_idx, strength

# Neuroscience-based constants
WORKING_MEMORY_CAPACITY = 7  # Miller's magical number
ATTENTION_FOVEA_RADIUS = 15.0  # mm, high-resolution area
ATTENTION_PERIPHERY_DECAY = 0.85  # Decay rate outside fovea
CONSOLIDATION_THRESHOLD = 0.3  # Minimum activation for long-term storage
REM_CYCLE_MINUTES = 90  # REM sleep cycle duration

# Emotional neurotransmitter profiles
NEUROTRANSMITTER_PROFILES = {
    'anxiety': {
        'cortisol': 0.9,      # Stress hormone, disrupts memory
        'norepinephrine': 0.8, # Hypervigilance
        'dopamine': 0.3,       # Reduced reward processing
        'serotonin': 0.2,      # Low mood regulation
        'acetylcholine': 0.7   # Increased attention switching
    },
    'melancholy': {
        'cortisol': 0.4,
        'norepinephrine': 0.2,  # Low arousal
        'dopamine': 0.1,        # Anhedonia
        'serotonin': 0.1,       # Depression marker
        'acetylcholine': 0.3
    },
    'euphoria': {
        'cortisol': 0.1,
        'norepinephrine': 0.6,
        'dopamine': 0.95,       # Reward system activation
        'serotonin': 0.8,       # Well-being
        'acetylcholine': 0.5
    },
    'dissolution': {
        'cortisol': 0.3,
        'norepinephrine': 0.1,
        'dopamine': 0.05,       # Complete withdrawal
        'serotonin': 0.05,
        'acetylcholine': 0.1    # Minimal attention
    },
    'tenderness': {
        'cortisol': 0.2,
        'norepinephrine': 0.4,
        'dopamine': 0.6,
        'serotonin': 0.7,       # Bonding
        'acetylcholine': 0.6,
        'oxytocin': 0.9        # Love hormone
    }
}

# Emotional interference matrix (how emotions affect each other)
EMOTIONAL_INTERFERENCE = {
    ('anxiety', 'anxiety'): 1.5,      # Anxiety amplifies itself
    ('anxiety', 'melancholy'): 0.7,   # Creates learned helplessness
    ('anxiety', 'euphoria'): -0.8,    # Cancels out
    ('melancholy', 'melancholy'): 1.2, # Depression spiral
    ('melancholy', 'euphoria'): -0.9, # Strong cancellation
    ('euphoria', 'euphoria'): 0.9,    # Diminishing returns
    ('tenderness', 'anxiety'): -0.5,  # Soothing effect
    ('dissolution', 'any'): 0.1,      # Dissolution erases everything
}


@dataclass
class NeuronCluster:
    """Represents a group of strokes that fire together"""
    stroke_indices: Set[int] = field(default_factory=set)
    activation_strength: float = 0.0
    last_fired: float = 0.0  # Time since last activation
    hebbian_weight: float = 1.0  # Connection strength
    spatial_center: Optional[Point] = None
    emotional_valence: Dict[str, float] = field(default_factory=dict)


@dataclass
class AttentionField:
    """Models visual attention with saccades and foveal/peripheral vision"""
    fixation_points: List[Point] = field(default_factory=list)
    saccade_pattern: List[Point] = field(default_factory=list)
    foveal_radius: float = ATTENTION_FOVEA_RADIUS
    peripheral_decay: float = ATTENTION_PERIPHERY_DECAY
    
    def generate_saccades(self, stroke: Stroke, emotion: str) -> List[Point]:
        """Generate saccadic eye movements based on emotion"""
        profile = NEUROTRANSMITTER_PROFILES.get(emotion, {})
        
        # Anxiety: rapid, erratic saccades
        if emotion == 'anxiety':
            num_saccades = int(len(stroke) * profile.get('acetylcholine', 0.5))
            saccades = []
            for _ in range(num_saccades):
                # Jump to random points, hypervigilant scanning
                idx = random.randint(0, len(stroke)-1)
                saccades.append(stroke[idx])
            return saccades
        
        # Melancholy: slow, limited saccades (psychomotor retardation)
        elif emotion == 'melancholy':
            num_saccades = max(2, int(len(stroke) * 0.1))
            # Focus on endpoints and middle
            indices = [0, len(stroke)//2, -1]
            return [stroke[i] for i in indices[:num_saccades]]
        
        # Euphoria: smooth pursuit with overshooting
        elif emotion == 'euphoria':
            saccades = []
            step = max(1, len(stroke) // 8)
            for i in range(0, len(stroke), step):
                point = stroke[i]
                # Overshoot due to excitement
                if i > 0:
                    overshoot = 1.2
                    dx = point[0] - stroke[i-step][0]
                    dy = point[1] - stroke[i-step][1]
                    point = (point[0] + dx * 0.2, point[1] + dy * 0.2)
                saccades.append(point)
            return saccades
        
        # Default: normal scanning
        step = max(1, len(stroke) // 5)
        return stroke[::step]
    
    def attention_weight(self, point: Point, fixation: Point) -> float:
        """Calculate attention weight based on distance from fixation"""
        dist = math.hypot(point[0] - fixation[0], point[1] - fixation[1])
        
        if dist <= self.foveal_radius:
            # Foveal vision: high resolution
            return 1.0
        else:
            # Peripheral vision: exponential decay
            return self.peripheral_decay ** (dist / self.foveal_radius)


class HebbianNetwork:
    """Implements Hebbian learning for stroke connections"""
    
    def __init__(self):
        self.clusters: List[NeuronCluster] = []
        self.connections: Dict[Tuple[int, int], float] = {}  # (cluster1, cluster2) -> weight
        self.activation_history: List[Set[int]] = []  # History of co-activations
    
    def build_from_strokes(self, strokes: List[Stroke], spatial_threshold: float = 10.0):
        """Build initial clusters based on spatial proximity"""
        # Flatten all points with stroke indices
        all_points = []
        stroke_map = {}
        for s_idx, stroke in enumerate(strokes):
            for point in stroke:
                all_points.append(point)
                stroke_map[len(all_points)-1] = s_idx
        
        if not all_points:
            return
        
        # Build spatial index
        kdtree = KDTree(all_points)
        
        # Find connected components (strokes near each other)
        visited = set()
        for idx, point in enumerate(all_points):
            if idx in visited:
                continue
            
            # Find all points within threshold
            neighbors = kdtree.query_ball_point(point, spatial_threshold)
            cluster_strokes = set()
            
            for n_idx in neighbors:
                visited.add(n_idx)
                cluster_strokes.add(stroke_map[n_idx])
            
            if cluster_strokes:
                cluster = NeuronCluster(
                    stroke_indices=cluster_strokes,
                    spatial_center=point,
                    activation_strength=1.0 / len(cluster_strokes)
                )
                self.clusters.append(cluster)
    
    def hebbian_update(self, active_clusters: Set[int], emotion: str):
        """Update connection weights based on co-activation"""
        # Record activation
        self.activation_history.append(active_clusters)
        
        # Update connections between all active clusters
        for c1 in active_clusters:
            for c2 in active_clusters:
                if c1 >= c2:
                    continue
                
                key = (c1, c2)
                # Hebbian rule: strengthen connections between co-active neurons
                current = self.connections.get(key, 0.0)
                
                # Emotion affects learning rate
                profile = NEUROTRANSMITTER_PROFILES.get(emotion, {})
                learning_rate = profile.get('dopamine', 0.5) * 0.1
                
                # Anti-Hebbian for dissolution (forgetting)
                if emotion == 'dissolution':
                    learning_rate *= -1
                
                self.connections[key] = min(1.0, current + learning_rate)
    
    def propagate_activation(self, initial_active: Set[int], steps: int = 3) -> Set[int]:
        """Propagate activation through network (memory recall)"""
        active = initial_active.copy()
        
        for _ in range(steps):
            new_active = set()
            for c1 in active:
                # Check all connections
                for (a, b), weight in self.connections.items():
                    if a == c1 and weight > CONSOLIDATION_THRESHOLD:
                        new_active.add(b)
                    elif b == c1 and weight > CONSOLIDATION_THRESHOLD:
                        new_active.add(a)
            
            active.update(new_active)
        
        return active


class PerlinNoise:
    """Organic noise generation for natural randomness"""
    
    def __init__(self, seed: int = 42):
        self.seed = seed
        self.grad = {}
        random.seed(seed)
    
    def _dot_grid_gradient(self, ix: int, iy: int, x: float, y: float) -> float:
        """Compute dot product of gradient and distance vectors"""
        # Generate gradient vector
        random.seed(self.seed + ix * 57 + iy * 131)
        angle = random.random() * 2 * math.pi
        gradient = (math.cos(angle), math.sin(angle))
        
        # Distance vector
        dx = x - ix
        dy = y - iy
        
        return dx * gradient[0] + dy * gradient[1]
    
    def noise(self, x: float, y: float) -> float:
        """Generate Perlin noise at given coordinates"""
        # Grid cell coordinates
        x0 = int(math.floor(x))
        x1 = x0 + 1
        y0 = int(math.floor(y))
        y1 = y0 + 1
        
        # Interpolation weights
        sx = x - x0
        sy = y - y0
        
        # Smooth the weights
        sx = sx * sx * (3 - 2 * sx)
        sy = sy * sy * (3 - 2 * sy)
        
        # Dot products
        n0 = self._dot_grid_gradient(x0, y0, x, y)
        n1 = self._dot_grid_gradient(x1, y0, x, y)
        ix0 = n0 * (1 - sx) + n1 * sx
        
        n0 = self._dot_grid_gradient(x0, y1, x, y)
        n1 = self._dot_grid_gradient(x1, y1, x, y)
        ix1 = n0 * (1 - sx) + n1 * sx
        
        return ix0 * (1 - sy) + ix1 * sy


class ChaoticAttractor:
    """Lorenz attractor for chaotic but structured randomness"""
    
    def __init__(self, x0: float = 0.1, y0: float = 0.0, z0: float = 0.0):
        self.x, self.y, self.z = x0, y0, z0
        self.sigma = 10.0
        self.rho = 28.0
        self.beta = 8.0 / 3.0
        self.dt = 0.01
    
    def step(self) -> Tuple[float, float, float]:
        """Single step of Lorenz system"""
        dx = self.sigma * (self.y - self.x)
        dy = self.x * (self.rho - self.z) - self.y
        dz = self.x * self.y - self.beta * self.z
        
        self.x += dx * self.dt
        self.y += dy * self.dt
        self.z += dz * self.dt
        
        return self.x, self.y, self.z
    
    def generate_sequence(self, n: int) -> List[float]:
        """Generate chaotic sequence"""
        sequence = []
        for _ in range(n):
            x, y, z = self.step()
            # Normalize to [0, 1]
            value = (math.tanh(x / 20) + 1) / 2
            sequence.append(value)
        return sequence


class TemporalDynamics:
    """Models time-based memory consolidation and decay"""
    
    def __init__(self):
        self.time_since_encoding = 0.0  # minutes
        self.rem_cycles = 0
        self.circadian_phase = 0.0  # 0-24 hours
    
    def consolidation_probability(self, emotion: str, intensity: float) -> float:
        """Probability of memory consolidation based on time and emotion"""
        profile = NEUROTRANSMITTER_PROFILES.get(emotion, {})
        
        # Cortisol disrupts consolidation
        cortisol = profile.get('cortisol', 0.5)
        base_prob = 1.0 - (cortisol * 0.5)
        
        # REM sleep consolidation (occurs every 90 minutes)
        rem_boost = 0.0
        if self.time_since_encoding > 0:
            rem_phase = (self.time_since_encoding % REM_CYCLE_MINUTES) / REM_CYCLE_MINUTES
            # Peak consolidation at REM peak
            rem_boost = math.sin(rem_phase * math.pi) * 0.3
        
        # Circadian influence (better consolidation during sleep hours)
        circadian_factor = 1.0
        if 22 <= self.circadian_phase or self.circadian_phase <= 6:
            circadian_factor = 1.3  # Sleep consolidation boost
        
        # Intensity creates flashbulb memories
        if intensity > 0.9:
            base_prob = min(1.0, base_prob * 1.5)
        
        return min(1.0, base_prob * circadian_factor + rem_boost)
    
    def forgetting_curve(self, time_hours: float, emotional_significance: float) -> float:
        """Ebbinghaus forgetting curve with emotional modulation"""
        # Standard forgetting: R = e^(-t/S)
        # S is stability, affected by emotional significance
        # Increased base stability for more realistic retention
        stability = 5.0 + emotional_significance * 20.0
        
        retention = math.exp(-time_hours / stability)
        
        # Traumatic memories (very high significance) resist forgetting
        if emotional_significance > 0.9:
            retention = max(retention, 0.7)  # Never forget trauma completely
        
        # Minimum retention to prevent total loss
        retention = max(retention, 0.05)  # Always keep at least 5%
        
        return retention


class TraumaModel:
    """Models PTSD and trauma-specific memory alterations"""
    
    def __init__(self):
        self.trauma_centers: List[Point] = []
        self.hypervigilance_radius = 50.0
        self.avoidance_zones: List[Tuple[Point, float]] = []
        self.intrusion_frequency = 0.0  # Flashback probability
    
    def process_traumatic_memory(self, strokes: List[Stroke], intensity: float) -> List[Stroke]:
        """Apply trauma-specific transformations"""
        if intensity < 0.7:
            return strokes  # Not traumatic enough
        
        processed = []
        
        for stroke in strokes:
            # Find trauma center (highest activation point)
            if stroke:
                center = stroke[len(stroke)//2]
                self.trauma_centers.append(center)
                
                # Hyperdetailed encoding near trauma (hypermnesia)
                trauma_stroke = []
                for point in stroke:
                    dist = math.hypot(point[0] - center[0], point[1] - center[1])
                    
                    if dist < self.hypervigilance_radius:
                        # Hyperdetailed memory - add extra points
                        trauma_stroke.append(point)
                        if len(trauma_stroke) > 1:
                            # Add interpolated point for hyperdetail
                            prev = trauma_stroke[-2]
                            mid = ((point[0] + prev[0])/2, (point[1] + prev[1])/2)
                            trauma_stroke.insert(-1, mid)
                    else:
                        # Dissociative amnesia - randomly drop points
                        if random.random() > 0.3:
                            trauma_stroke.append(point)
                
                if trauma_stroke:
                    processed.append(trauma_stroke)
        
        # Set intrusion frequency based on intensity
        self.intrusion_frequency = intensity * 0.5
        
        return processed
    
    def generate_intrusion(self, original: List[Stroke]) -> List[Stroke]:
        """Generate intrusive memory (flashback)"""
        if random.random() > self.intrusion_frequency:
            return original
        
        # Intrusive memories are fragmentary and intense
        intrusion = []
        for stroke in original:
            if random.random() < 0.3:  # Only some fragments intrude
                # Intensify the fragment
                intensified = []
                for point in stroke:
                    # Add tremor (reliving)
                    jitter = 2.0
                    new_point = (
                        point[0] + random.gauss(0, jitter),
                        point[1] + random.gauss(0, jitter)
                    )
                    intensified.append(new_point)
                intrusion.append(intensified)
        
        return intrusion


class NeurologicalMemoryEngine:
    """Main engine combining all neurological models"""
    
    def __init__(self):
        self.hebbian = HebbianNetwork()
        self.attention = AttentionField()
        self.temporal = TemporalDynamics()
        self.trauma = TraumaModel()
        self.perlin = PerlinNoise()
        self.chaos = ChaoticAttractor()
        self.logger = logger
    
    def encode_memory(
        self,
        strokes: List[Stroke],
        emotion: str,
        intensity: float,
        randomness: float
    ) -> Tuple[List[Stroke], Dict[str, any]]:
        """Encode strokes into memory with neurological realism"""
        
        metadata = {
            'emotion': emotion,
            'intensity': intensity,
            'clusters_formed': 0,
            'attention_focus': [],
            'consolidation_prob': 0,
            'trauma_detected': False
        }
        
        # Build Hebbian network from strokes
        self.hebbian.build_from_strokes(strokes)
        metadata['clusters_formed'] = len(self.hebbian.clusters)
        
        # Generate attention saccades for each stroke
        encoded_strokes = []
        active_clusters = set()
        
        for s_idx, stroke in enumerate(strokes):
            # Generate saccadic pattern based on emotion
            saccades = self.attention.generate_saccades(stroke, emotion)
            metadata['attention_focus'].extend(saccades)
            
            # Encode based on attention
            encoded_stroke = []
            for point in stroke:
                # Find nearest fixation point
                if saccades:
                    weights = [self.attention.attention_weight(point, fix) for fix in saccades]
                    max_weight = max(weights)
                    
                    # Points outside attention may be lost (intensity affects retention)
                    retention_threshold = randomness * 0.5 * (1.0 - intensity * 0.5)
                    if max_weight < retention_threshold:
                        if random.random() > max_weight + intensity * 0.3:
                            continue  # Point not encoded
                    
                    # Add Perlin noise based on attention, randomness, and intensity
                    # Higher intensity = more distortion in encoding
                    noise_amp = (1.0 - max_weight) * randomness * (2.0 + intensity * 8.0)
                    noise_x = self.perlin.noise(point[0] * 0.1, point[1] * 0.1) * noise_amp
                    noise_y = self.perlin.noise(point[0] * 0.1 + 100, point[1] * 0.1) * noise_amp
                    
                    encoded_point = (point[0] + noise_x, point[1] + noise_y)
                    encoded_stroke.append(encoded_point)
                
                # Track active clusters
                for c_idx, cluster in enumerate(self.hebbian.clusters):
                    if s_idx in cluster.stroke_indices:
                        active_clusters.add(c_idx)
            
            if encoded_stroke:
                encoded_strokes.append(encoded_stroke)
        
        # Hebbian weight update
        self.hebbian.hebbian_update(active_clusters, emotion)
        
        # Check for trauma
        if intensity > 0.8 and emotion in ['anxiety', 'dissolution']:
            encoded_strokes = self.trauma.process_traumatic_memory(encoded_strokes, intensity)
            metadata['trauma_detected'] = True
        
        # Calculate consolidation probability
        metadata['consolidation_prob'] = self.temporal.consolidation_probability(emotion, intensity)
        
        return encoded_strokes, metadata
    
    def recall_memory(
        self,
        strokes: List[Stroke],
        time_elapsed: float,  # hours
        recall_emotion: str,
        intensity: float = 0.5,
        randomness: float = 0.5,
        interference_emotions: List[str] = None
    ) -> Tuple[List[Stroke], Dict[str, any]]:
        """Recall memory with decay, interference, and distortion"""
        
        metadata = {
            'time_elapsed': time_elapsed,
            'recall_emotion': recall_emotion,
            'retention_rate': 0,
            'interference_level': 0,
            'intrusions': False
        }
        
        # Calculate base retention (intensity affects emotional significance)
        base_significance = NEUROTRANSMITTER_PROFILES.get(recall_emotion, {}).get('dopamine', 0.5)
        # Higher intensity = stronger emotional impact on memory
        emotional_significance = base_significance * (0.5 + intensity * 0.5)
        retention = self.temporal.forgetting_curve(time_elapsed, emotional_significance)
        metadata['retention_rate'] = retention
        
        recalled = []
        
        # Apply interference from other emotions
        if interference_emotions:
            for interferer in interference_emotions:
                key = tuple(sorted([recall_emotion, interferer]))
                interference = EMOTIONAL_INTERFERENCE.get(key, 0.0)
                metadata['interference_level'] += abs(interference)
                retention *= (1.0 - abs(interference) * 0.1)
        
        # Chaotic decay pattern
        chaos_sequence = self.chaos.generate_sequence(len(strokes))
        
        for s_idx, stroke in enumerate(strokes):
            # Check if stroke is retained (with some baseline retention)
            chaos_factor = chaos_sequence[s_idx % len(chaos_sequence)]
            # Mix deterministic retention with chaotic variation (affected by randomness)
            deterministic_weight = 1.0 - randomness * 0.5
            stroke_retention = retention * (deterministic_weight + (1.0 - deterministic_weight) * chaos_factor)
            
            # More lenient threshold for retention (intensity helps retention)
            if random.random() > stroke_retention + intensity * 0.2:
                continue  # Stroke forgotten
            
            # Recall with distortion
            recalled_stroke = []
            for point in stroke:
                # Memory distortion increases with time
                distortion = time_elapsed * 0.1
                
                # Emotion-specific recall distortion
                if recall_emotion == 'anxiety':
                    # Anxious recall adds jitter (scaled by time)
                    jitter = min(distortion * 2, 5.0)  # Cap jitter
                    point = (
                        point[0] + random.gauss(0, jitter),
                        point[1] + random.gauss(0, jitter)
                    )
                elif recall_emotion == 'melancholy':
                    # Depressive recall simplifies (loss of detail)
                    if random.random() < distortion * 0.05:  # Less aggressive
                        continue
                
                recalled_stroke.append(point)
            
            if recalled_stroke:
                recalled.append(recalled_stroke)
        
        # Check for intrusive memories (PTSD)
        if self.trauma.intrusion_frequency > 0:
            intrusions = self.trauma.generate_intrusion(strokes[:3])  # Intrude first few strokes
            if intrusions:
                recalled.extend(intrusions)
                metadata['intrusions'] = True
        
        return recalled, metadata
    
    def emotional_interference_pattern(
        self,
        emotion1: str,
        emotion2: str,
        ratio: float = 0.5
    ) -> Dict[str, float]:
        """Calculate interference pattern between two emotional states"""
        
        profile1 = NEUROTRANSMITTER_PROFILES.get(emotion1, {})
        profile2 = NEUROTRANSMITTER_PROFILES.get(emotion2, {})
        
        # Blend neurotransmitter profiles
        blended = {}
        all_chemicals = set(profile1.keys()) | set(profile2.keys())
        
        for chemical in all_chemicals:
            val1 = profile1.get(chemical, 0.0)
            val2 = profile2.get(chemical, 0.0)
            
            # Non-linear blending (competition)
            if chemical == 'cortisol':
                # Stress is additive
                blended[chemical] = min(1.0, val1 + val2)
            elif chemical in ['dopamine', 'serotonin']:
                # Mood chemicals compete
                blended[chemical] = val1 * (1 - ratio) + val2 * ratio
                # Opposing emotions cancel
                if abs(val1 - val2) > 0.5:
                    blended[chemical] *= 0.5
            else:
                # Linear blend for others
                blended[chemical] = val1 * (1 - ratio) + val2 * ratio
        
        return blended
    
    def generate_memory_narrative(
        self,
        original_strokes: int,
        retained_strokes: int,
        metadata: Dict
    ) -> str:
        """Generate a narrative description of the memory process"""
        
        narratives = []
        
        # Encoding narrative
        if metadata.get('trauma_detected'):
            narratives.append("Traumatic encoding detected. Hypervigilant attention with dissociative gaps.")
        elif metadata.get('intensity', 0) > 0.7:
            narratives.append("High emotional arousal during encoding. Enhanced consolidation expected.")
        else:
            narratives.append("Normal encoding with moderate attention.")
        
        # Consolidation narrative
        consol_prob = metadata.get('consolidation_prob', 0)
        if consol_prob > 0.7:
            narratives.append("Strong consolidation during REM sleep. Memory well-integrated.")
        elif consol_prob < 0.3:
            narratives.append("Poor consolidation. Fragmented memory trace.")
        
        # Retention narrative
        retention_rate = metadata.get('retention_rate', 0)
        lost_percentage = (1 - (retained_strokes / max(1, original_strokes))) * 100
        
        if lost_percentage > 70:
            narratives.append(f"Severe memory decay. {lost_percentage:.0f}% of details lost.")
        elif lost_percentage > 30:
            narratives.append(f"Moderate forgetting. {lost_percentage:.0f}% of details faded.")
        else:
            narratives.append(f"Well-preserved memory. Only {lost_percentage:.0f}% degradation.")
        
        # Interference narrative
        if metadata.get('interference_level', 0) > 0.5:
            narratives.append("Significant emotional interference detected. Memory corrupted by competing emotions.")
        
        # Intrusion narrative
        if metadata.get('intrusions'):
            narratives.append("Intrusive memory fragments detected. Possible PTSD signature.")
        
        return " ".join(narratives)


# Integration with existing system
def process_with_neurological_engine(
    strokes: List[Stroke],
    emotion: str,
    intensity: float,
    randomness: float,
    time_stages: List[float] = [0, 6, 24, 168],  # hours: immediate, 6h, 1day, 1week
    use_entropy: bool = True  # Enable entropy-based processing
) -> Tuple[List[List[Stroke]], Dict]:
    """Process strokes through neurological memory engine with entropy integration"""
    
    engine = NeurologicalMemoryEngine()
    
    # Initial encoding
    encoded, encode_meta = engine.encode_memory(strokes, emotion, intensity, randomness)
    
    # Apply entropy-based processing if enabled
    if use_entropy:
        # Generate entropy timeline
        entropy_stages, entropy_meta = ENTROPY_ENGINE.generate_entropy_timeline(
            encoded, time_stages, emotion
        )
        
        # Calculate initial entropy
        initial_entropy = ENTROPY_ENGINE.calculate_spatial_entropy(
            [(p[0], p[1]) for stroke in encoded for p in stroke]
        )
        
        results = []
        metadata = {
            'stages': [],
            'entropy_enabled': True,
            'initial_entropy': initial_entropy
        }
        
        # Merge neurological and entropy processing
        for i, hours in enumerate(time_stages):
            if i == 0:
                # Initial encoding
                results.append(encoded)
                metadata['stages'].append({
                    **encode_meta,
                    'entropy': initial_entropy,
                    'time_hours': 0
                })
            else:
                engine.temporal.time_since_encoding = hours * 60
                
                # Neurological recall
                recalled, recall_meta = engine.recall_memory(
                    encoded,
                    time_elapsed=hours,
                    recall_emotion=emotion,
                    intensity=intensity,
                    randomness=randomness
                )
                
                # Apply entropy transformation
                if i < len(entropy_stages):
                    # Blend neurological and entropy results
                    entropy_strokes = entropy_stages[i]
                    
                    # Weighted average based on time (entropy increases over time)
                    entropy_weight = min(0.8, hours / 168.0)  # Max 80% entropy at 1 week
                    neuro_weight = 1.0 - entropy_weight
                    
                    blended = []
                    for j in range(min(len(recalled), len(entropy_strokes))):
                        neuro_stroke = recalled[j] if j < len(recalled) else []
                        entropy_stroke = entropy_strokes[j] if j < len(entropy_strokes) else []
                        
                        if neuro_stroke and entropy_stroke:
                            # Blend strokes
                            blend_len = min(len(neuro_stroke), len(entropy_stroke))
                            blended_stroke = []
                            for k in range(blend_len):
                                x = neuro_stroke[k][0] * neuro_weight + entropy_stroke[k][0] * entropy_weight
                                y = neuro_stroke[k][1] * neuro_weight + entropy_stroke[k][1] * entropy_weight
                                blended_stroke.append((x, y))
                            blended.append(blended_stroke)
                        elif neuro_stroke:
                            blended.append(neuro_stroke)
                        elif entropy_stroke:
                            blended.append(entropy_stroke)
                    
                    results.append(blended)
                    
                    # Update metadata
                    stage_entropy = ENTROPY_ENGINE.calculate_spatial_entropy(
                        [(p[0], p[1]) for stroke in blended for p in stroke]
                    )
                    metadata['stages'].append({
                        **recall_meta,
                        'entropy': stage_entropy,
                        'entropy_increase': stage_entropy - initial_entropy,
                        'entropy_weight': entropy_weight,
                        'time_hours': hours
                    })
                else:
                    results.append(recalled)
                    metadata['stages'].append(recall_meta)
        
        metadata['final_entropy'] = metadata['stages'][-1].get('entropy', 0)
        metadata['total_entropy_increase'] = metadata['final_entropy'] - initial_entropy
        
    else:
        # Original neurological processing without entropy
        results = [encoded]
        metadata = {'stages': [encode_meta], 'entropy_enabled': False}
        
        for hours in time_stages[1:]:
            engine.temporal.time_since_encoding = hours * 60
            recalled, recall_meta = engine.recall_memory(
                encoded,
                time_elapsed=hours,
                recall_emotion=emotion,
                intensity=intensity,
                randomness=randomness
            )
            
            results.append(recalled)
            metadata['stages'].append(recall_meta)
            
            # Generate narrative
            narrative = engine.generate_memory_narrative(
                len(strokes),
                len(recalled),
                recall_meta
            )
            recall_meta['narrative'] = narrative
    
    return results, metadata