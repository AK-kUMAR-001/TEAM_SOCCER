import numpy as np
import os

data_dir = os.path.abspath("data/trajectory_dataset/dummy")
os.makedirs(data_dir, exist_ok=True)

# Generate dummy data
# Shape: (100, 44) -> 100 timesteps, 22 agents * 2 coordinates
data = np.random.rand(100, 44)
np.savetxt(os.path.join(data_dir, "dummy_match.txt"), data, delimiter=",")
print(f"Created dummy data at {os.path.join(data_dir, 'dummy_match.txt')}")
