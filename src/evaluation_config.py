"""
PondGuard Evaluation Configuration

All aeration response values are experimental assumptions,
not measured physical aerator performance.
"""

# Dataset
DATASET_PATH = "../outputs/pondguard_evaluation_segment31.csv"

# Agent policy thresholds
LOW_DO_THRESHOLD = 2.0
RECOVERY_DO_THRESHOLD = 4.0
MAX_ALLOWED_GAP_SECONDS = 60

# Consecutive reading requirements
MIN_CONSECUTIVE_LOW_READINGS = 5
MIN_CONSECUTIVE_NORMAL_READINGS = 5

# Experimental aeration response model
# Assumption: DO increases by 0.01 units per second
AERATION_DO_INCREASE_PER_SECOND = 0.01

# Prevent unrealistic DO growth
MAX_SIMULATED_DO = 12.0

# Simulation settings
INITIAL_AERATOR_ON = False
INITIAL_SIMULATED_DO = None

# Output
OUTPUT_PATH = "../outputs/pondguard_evaluation_results.csv"
