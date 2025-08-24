"""
Custom Emotional Territories for REPLICATIO_memoria
Museum-specific emotions that don't exist in psychology
"""

import numpy as np
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass
import math

Point = Tuple[float, float]
Stroke = List[Point]

@dataclass
class CustomEmotion:
    """Define a completely new emotional state"""
    name: str
    description: str
    visual_metaphor: str
    transformation: callable
    
class MuseumEmotions:
    """
    Emotions specifically created for the Saatchi Gallery installation
    These are emotions without names, felt but never articulated
    """
    
    @staticmethod
    def temporal_vertigo(strokes: List[Stroke], intensity: float) -> List[Stroke]:
        """
        The feeling of remembering something that hasn't happened yet
        Past and future collapse into a single moment
        """
        transformed = []
        
        for stroke in strokes:
            if len(stroke) < 2:
                continue
                
            # Create temporal echoes - past and future versions
            past_echo = []
            future_echo = []
            present = []
            
            for i, point in enumerate(stroke):
                # Time displacement based on position in stroke
                temporal_offset = np.sin(i * 0.1) * intensity * 30
                
                # Past echo - faded and displaced backward
                past_x = point[0] - temporal_offset
                past_y = point[1] + abs(temporal_offset) * 0.5
                past_echo.append((past_x, past_y))
                
                # Future echo - sharp and displaced forward  
                future_x = point[0] + temporal_offset
                future_y = point[1] - abs(temporal_offset) * 0.5
                future_echo.append((future_x, future_y))
                
                # Present - fragmented between past and future
                if np.random.random() < 0.7:  # Some points exist in present
                    present.append(point)
            
            # Add all temporal versions
            if len(past_echo) > 2:
                transformed.append(past_echo[::2])  # Sparse past
            if len(present) > 2:
                transformed.append(present)
            if len(future_echo) > 2:
                transformed.append(future_echo[::3])  # Even sparser future
        
        return transformed
    
    @staticmethod
    def emotional_parallax(strokes: List[Stroke], intensity: float) -> List[Stroke]:
        """
        The feeling of seeing your life from outside your body
        Multiple perspectives of the same memory simultaneously
        """
        transformed = []
        
        if not strokes:
            return []
        
        # Find center of all strokes (the "self")
        all_points = [p for s in strokes for p in s]
        if not all_points:
            return []
            
        center_x = np.mean([p[0] for p in all_points])
        center_y = np.mean([p[1] for p in all_points])
        center = (center_x, center_y)
        
        # Create multiple viewpoints
        num_perspectives = int(3 + intensity * 4)
        
        for perspective in range(num_perspectives):
            angle = (2 * np.pi * perspective) / num_perspectives
            
            # Each perspective sees the memory differently
            for stroke in strokes:
                if len(stroke) < 2:
                    continue
                    
                perspective_stroke = []
                for point in stroke:
                    # Rotate around center from different viewpoint
                    dx = point[0] - center[0]
                    dy = point[1] - center[1]
                    
                    # Apply perspective transformation
                    rotated_x = dx * np.cos(angle) - dy * np.sin(angle)
                    rotated_y = dx * np.sin(angle) + dy * np.cos(angle)
                    
                    # Parallax shift based on distance from center
                    distance = np.sqrt(dx*dx + dy*dy)
                    parallax = distance * 0.01 * intensity
                    
                    new_x = center[0] + rotated_x + parallax * np.cos(angle)
                    new_y = center[1] + rotated_y + parallax * np.sin(angle)
                    
                    # Fade based on perspective distance
                    if np.random.random() < (1.0 - perspective * 0.2):
                        perspective_stroke.append((new_x, new_y))
                
                if len(perspective_stroke) > 2:
                    transformed.append(perspective_stroke)
        
        return transformed
    
    @staticmethod
    def phantom_touch(strokes: List[Stroke], intensity: float) -> List[Stroke]:
        """
        The memory of being touched by someone who no longer exists
        The absence that feels like presence
        """
        transformed = []
        
        for stroke in strokes:
            if len(stroke) < 3:
                continue
            
            # Create the "phantom" - what's missing but still felt
            phantom = []
            real = []
            
            for i, point in enumerate(stroke):
                # The phantom appears in the gaps
                if i % 3 == 0:  # Every third point becomes phantom
                    # Phantom points drift like smoke
                    drift_x = np.random.normal(0, intensity * 10)
                    drift_y = -abs(np.random.normal(0, intensity * 5))  # Upward drift
                    
                    phantom_point = (point[0] + drift_x, point[1] + drift_y)
                    phantom.append(phantom_point)
                    
                    # Create "touch memory" - small circular motions
                    for j in range(3):
                        angle = j * 2 * np.pi / 3
                        touch_x = phantom_point[0] + 5 * np.cos(angle)
                        touch_y = phantom_point[1] + 5 * np.sin(angle)
                        phantom.append((touch_x, touch_y))
                else:
                    # Real memory points
                    real.append(point)
            
            if real:
                transformed.append(real)
            if phantom:
                # Phantom appears in fragments
                for i in range(0, len(phantom), 4):
                    fragment = phantom[i:i+3]
                    if len(fragment) > 1:
                        transformed.append(fragment)
        
        return transformed
    
    @staticmethod
    def pre_language_howl(strokes: List[Stroke], intensity: float) -> List[Stroke]:
        """
        The emotion before words existed
        Pure feeling without semantic structure
        """
        transformed = []
        
        # Deconstruct into pre-linguistic gestures
        for stroke in strokes:
            if len(stroke) < 2:
                continue
            
            # Break down into primal marks
            gesture_energy = []
            
            for i in range(len(stroke) - 1):
                p1, p2 = stroke[i], stroke[i + 1]
                
                # Extract the raw gesture
                dx = p2[0] - p1[0]
                dy = p2[1] - p1[1]
                gesture_force = np.sqrt(dx*dx + dy*dy)
                
                # Amplify by emotional intensity
                amplification = 1.0 + intensity * 3.0
                
                # Create howl-like repetitions
                for repeat in range(int(1 + intensity * 5)):
                    # Each repetition gets more primal
                    decay = 1.0 / (repeat + 1)
                    noise = np.random.normal(0, repeat * 2)
                    
                    howl_x = p1[0] + dx * amplification * decay + noise
                    howl_y = p1[1] + dy * amplification * decay + noise
                    
                    gesture_energy.append((howl_x, howl_y))
            
            # Fragment into bursts
            burst_size = max(2, int(10 * (1 - intensity)))
            for i in range(0, len(gesture_energy), burst_size):
                burst = gesture_energy[i:i + burst_size]
                if len(burst) > 1:
                    transformed.append(burst)
        
        return transformed
    
    @staticmethod
    def gravitational_longing(strokes: List[Stroke], intensity: float) -> List[Stroke]:
        """
        The pull toward something that was never there
        Missing what never existed
        """
        transformed = []
        
        # Create gravitational centers of absence
        num_absences = int(1 + intensity * 3)
        absence_centers = []
        
        for _ in range(num_absences):
            # Random points of gravitational pull
            center = (np.random.uniform(50, 250), np.random.uniform(50, 370))
            absence_centers.append(center)
        
        for stroke in strokes:
            if len(stroke) < 2:
                continue
            
            warped = []
            for point in stroke:
                # Calculate pull from each absence
                total_pull_x = 0
                total_pull_y = 0
                
                for center in absence_centers:
                    dx = center[0] - point[0]
                    dy = center[1] - point[1]
                    distance = np.sqrt(dx*dx + dy*dy) + 1  # Avoid division by zero
                    
                    # Gravitational force (inverse square law)
                    force = intensity * 1000 / (distance * distance)
                    force = min(force, 1.0)  # Cap the force
                    
                    total_pull_x += dx * force
                    total_pull_y += dy * force
                
                # Apply the gravitational distortion
                new_x = point[0] + total_pull_x
                new_y = point[1] + total_pull_y
                
                # Some points escape gravity
                if np.random.random() < (1.0 - intensity * 0.3):
                    warped.append((new_x, new_y))
                else:
                    # Create orbit traces around absence
                    nearest_center = min(absence_centers, 
                                       key=lambda c: np.sqrt((c[0]-point[0])**2 + (c[1]-point[1])**2))
                    angle = np.random.uniform(0, 2 * np.pi)
                    radius = np.random.uniform(10, 30)
                    orbit_x = nearest_center[0] + radius * np.cos(angle)
                    orbit_y = nearest_center[1] + radius * np.sin(angle)
                    warped.append((orbit_x, orbit_y))
            
            if warped:
                transformed.append(warped)
        
        # Add traces of the absent centers
        for center in absence_centers:
            # Create void markers - circles that aren't there
            void_trace = []
            for angle in np.linspace(0, 2*np.pi, 8):
                x = center[0] + 20 * np.cos(angle)
                y = center[1] + 20 * np.sin(angle)
                void_trace.append((x, y))
            if len(void_trace) > 3:
                # Only partial circles - the absence
                transformed.append(void_trace[::2])
        
        return transformed

# Registry of custom emotions
CUSTOM_EMOTIONS = {
    'temporal_vertigo': CustomEmotion(
        name='temporal_vertigo',
        description='Remembering the future, forgetting the present',
        visual_metaphor='Time folding in on itself',
        transformation=MuseumEmotions.temporal_vertigo
    ),
    'emotional_parallax': CustomEmotion(
        name='emotional_parallax',
        description='Seeing yourself from outside',
        visual_metaphor='Multiple perspectives collapsing',
        transformation=MuseumEmotions.emotional_parallax
    ),
    'phantom_touch': CustomEmotion(
        name='phantom_touch',
        description='Feeling the absence as presence',
        visual_metaphor='Smoke remembering its fire',
        transformation=MuseumEmotions.phantom_touch
    ),
    'pre_language_howl': CustomEmotion(
        name='pre_language_howl',
        description='Emotion before words',
        visual_metaphor='Primal marks, pure gesture',
        transformation=MuseumEmotions.pre_language_howl
    ),
    'gravitational_longing': CustomEmotion(
        name='gravitational_longing',
        description='Missing what never was',
        visual_metaphor='Orbiting an absence',
        transformation=MuseumEmotions.gravitational_longing
    )
}

def apply_custom_emotion(strokes: List[Stroke], 
                         emotion_name: str, 
                         intensity: float) -> Tuple[List[Stroke], Dict[str, Any]]:
    """
    Apply a custom emotional transformation
    """
    if emotion_name not in CUSTOM_EMOTIONS:
        raise ValueError(f"Unknown custom emotion: {emotion_name}")
    
    emotion = CUSTOM_EMOTIONS[emotion_name]
    transformed = emotion.transformation(strokes, intensity)
    
    metadata = {
        'custom_emotion': emotion.name,
        'description': emotion.description,
        'visual_metaphor': emotion.visual_metaphor,
        'intensity': intensity,
        'strokes_in': len(strokes),
        'strokes_out': len(transformed)
    }
    
    return transformed, metadata

def discover_emotion_between(emotion1: str, emotion2: str, 
                            strokes: List[Stroke],
                            ratio: float = 0.5) -> Tuple[List[Stroke], str]:
    """
    Discover a new emotion in the space between two known emotions
    This creates genuinely new emotional territories
    """
    # Get both custom emotions
    if emotion1 in CUSTOM_EMOTIONS and emotion2 in CUSTOM_EMOTIONS:
        # Blend two custom emotions
        result1, _ = apply_custom_emotion(strokes, emotion1, 1.0 - ratio)
        result2, _ = apply_custom_emotion(strokes, emotion2, ratio)
        
        # Interweave the results
        blended = []
        max_len = max(len(result1), len(result2))
        
        for i in range(max_len):
            if i < len(result1) and np.random.random() < (1 - ratio):
                blended.append(result1[i])
            if i < len(result2) and np.random.random() < ratio:
                blended.append(result2[i])
        
        # Name this new emotion
        new_name = f"{emotion1}_{emotion2}_synthesis"
        
        return blended, new_name
    
    return strokes, "undefined_emotion"

# Test function
if __name__ == "__main__":
    # Create test strokes
    test_strokes = [
        [(i*10, 100 + 30*np.sin(i*0.3)) for i in range(20)],
        [(i*10, 200 + 20*np.cos(i*0.2)) for i in range(20)],
        [(100, i*10) for i in range(20)]
    ]
    
    print("Testing Custom Emotional Territories")
    print("=" * 50)
    
    for emotion_name, emotion in CUSTOM_EMOTIONS.items():
        print(f"\n{emotion.name}:")
        print(f"  {emotion.description}")
        print(f"  Visual: {emotion.visual_metaphor}")
        
        result, metadata = apply_custom_emotion(test_strokes, emotion_name, 0.7)
        print(f"  Result: {metadata['strokes_in']} → {metadata['strokes_out']} strokes")
    
    print("\n" + "=" * 50)
    print("Discovering emotion between temporal_vertigo and phantom_touch:")
    hybrid, name = discover_emotion_between('temporal_vertigo', 'phantom_touch', 
                                           test_strokes, 0.5)
    print(f"  New emotion: {name}")
    print(f"  Strokes: {len(hybrid)}")