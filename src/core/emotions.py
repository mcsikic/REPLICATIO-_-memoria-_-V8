"""
Standard emotion definitions and transformations
"""

STANDARD_EMOTIONS = {
    "anxiety": {
        "temporal_flow": "fragmented",
        "spatial_coherence": 0.3,
        "body_schema": "contracted",
        "affective_tone": "anticipatory_dread",
        "perceptual_style": "hypervigilant_scanning",
        "narrative": "The world fragments into threatening shards"
    },
    "melancholy": {
        "temporal_flow": "slow_heavy",
        "spatial_coherence": 0.5,
        "body_schema": "sinking",
        "affective_tone": "weighted_absence",
        "perceptual_style": "downward_gaze",
        "narrative": "Everything falls through heavy time"
    },
    "euphoria": {
        "temporal_flow": "accelerated",
        "spatial_coherence": 0.9,
        "body_schema": "expanded",
        "affective_tone": "luminous_overflow",
        "perceptual_style": "panoramic_embrace",
        "narrative": "The world dances in crystalline joy"
    },
    "dissolution": {
        "temporal_flow": "liquefied",
        "spatial_coherence": 0.1,
        "body_schema": "boundaryless",
        "affective_tone": "ego_death",
        "perceptual_style": "complete_absorption",
        "narrative": "Boundaries dissolve into primordial flux"
    },
    "nostalgia": {
        "temporal_flow": "recursive",
        "spatial_coherence": 0.7,
        "body_schema": "reaching_backward",
        "affective_tone": "sweet_ache",
        "perceptual_style": "soft_focus",
        "narrative": "The past glows through translucent present"
    },
    "joy": {
        "temporal_flow": "rhythmic",
        "spatial_coherence": 0.8,
        "body_schema": "light",
        "affective_tone": "effervescent",
        "perceptual_style": "bright_clarity",
        "narrative": "Life sparkles with possibility"
    },
    "confusion": {
        "temporal_flow": "tangled",
        "spatial_coherence": 0.2,
        "body_schema": "disoriented",
        "affective_tone": "searching",
        "perceptual_style": "blurred_shifting",
        "narrative": "Meaning slips between fingers"
    },
    "serenity": {
        "temporal_flow": "still",
        "spatial_coherence": 0.85,
        "body_schema": "centered",
        "affective_tone": "equanimous",
        "perceptual_style": "clear_presence",
        "narrative": "Being rests in perfect stillness"
    },
    "longing": {
        "temporal_flow": "stretched",
        "spatial_coherence": 0.6,
        "body_schema": "reaching",
        "affective_tone": "aching_toward",
        "perceptual_style": "distant_focus",
        "narrative": "The heart extends toward absence"
    },
    "clarity": {
        "temporal_flow": "crystalline",
        "spatial_coherence": 0.95,
        "body_schema": "aligned",
        "affective_tone": "lucid",
        "perceptual_style": "sharp_definition",
        "narrative": "Truth reveals itself in precise lines"
    }
}