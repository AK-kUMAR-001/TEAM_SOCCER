import numpy as np
import os

base_dir = r"C:\Users\Akshaya kumaran\Desktop\TeamTrack-main\data\trajectory_dataset\dummy"
subdirs = ["train", "val", "test"]

# Soccer field dimensions
FIELD_LENGTH = 105.0
FIELD_WIDTH = 68.0

def generate_match_simulation(length):
    """
    Generates a full match simulation.
    Agents:
    - 0-10: Team A (Green)
    - 11-21: Team B (Red)
    - 22: Referee
    - 23: Ball
    
    Returns: (length, 24 * 2) array.
    """
    
    # 1. Setup Initial Positions (Kick-off formation)
    # Team A (Left side)
    team_a_pos = []
    # GK
    team_a_pos.append([5, FIELD_WIDTH/2])
    # Defenders
    for i in range(4):
        team_a_pos.append([20, 10 + i * (FIELD_WIDTH-20)/3])
    # Midfielders
    for i in range(4):
        team_a_pos.append([40, 10 + i * (FIELD_WIDTH-20)/3])
    # Forwards
    for i in range(2):
        team_a_pos.append([50, 25 + i * 20])
        
    # Team B (Right side)
    team_b_pos = []
    # GK
    team_b_pos.append([FIELD_LENGTH-5, FIELD_WIDTH/2])
    # Defenders
    for i in range(4):
        team_b_pos.append([FIELD_LENGTH-20, 10 + i * (FIELD_WIDTH-20)/3])
    # Midfielders
    for i in range(4):
        team_b_pos.append([FIELD_LENGTH-40, 10 + i * (FIELD_WIDTH-20)/3])
    # Forwards
    for i in range(2):
        team_b_pos.append([FIELD_LENGTH-50, 25 + i * 20])

    # Referee (Center)
    ref_pos = [FIELD_LENGTH/2, FIELD_WIDTH/2 - 10]
    
    # Ball (Center)
    ball_pos = [FIELD_LENGTH/2, FIELD_WIDTH/2]

    # Combine all initial positions
    all_agents = team_a_pos + team_b_pos + [ref_pos] + [ball_pos]
    n_agents = len(all_agents) # 11 + 11 + 1 + 1 = 24
    
    current_positions = np.array(all_agents)
    # Initialize velocities
    velocities = np.zeros((n_agents, 2))
    
    # Ball target (who has the ball)
    ball_owner = -1 # -1 means free ball
    
    trajectory_data = []

    for t in range(length):
        # 2. Logic Update
        
        # Move Ball
        if ball_owner == -1:
            # Ball moves freely (friction)
            current_positions[-1] += velocities[-1]
            velocities[-1] *= 0.95 # Friction
        else:
            # Ball sticks to owner
            current_positions[-1] = current_positions[ball_owner] + np.random.uniform(-0.5, 0.5, 2)
            velocities[-1] = velocities[ball_owner]

        # Move Players
        for i in range(n_agents - 1): # Exclude ball
            # Target: Ball or Strategic Position
            target = current_positions[-1] # Default: Chase ball
            
            # Simple AI:
            # If GK (0 or 11), stay near goal
            if i == 0: target = [5, FIELD_WIDTH/2] # Team A GK
            elif i == 11: target = [FIELD_LENGTH-5, FIELD_WIDTH/2] # Team B GK
            elif i == 22: # Referee
                 target = current_positions[-1] # Follow ball but keep distance
            
            # Vector to target
            direction = target - current_positions[i]
            dist = np.linalg.norm(direction)
            
            if dist > 0:
                direction /= dist
            
            # Speed
            speed = 0.4 # Default speed
            if i == 22: speed = 0.3 # Ref is slower
            
            # Accelerate towards target
            velocities[i] += direction * 0.05
            
            # Cap speed
            current_speed = np.linalg.norm(velocities[i])
            if current_speed > speed:
                velocities[i] = (velocities[i] / current_speed) * speed
                
            # Move
            current_positions[i] += velocities[i]
            
            # Boundary check
            current_positions[i, 0] = np.clip(current_positions[i, 0], 0, FIELD_LENGTH)
            current_positions[i, 1] = np.clip(current_positions[i, 1], 0, FIELD_WIDTH)

        # Ball Logic (Kick)
        # If a player is close to ball, they become owner or kick it
        dist_to_ball = np.linalg.norm(current_positions[:-1] - current_positions[-1], axis=1)
        closest_player = np.argmin(dist_to_ball)
        
        if dist_to_ball[closest_player] < 2.0:
            # 10% chance to kick
            if np.random.rand() < 0.1:
                ball_owner = -1
                # Kick towards opponent goal
                if closest_player < 11: # Team A
                    goal_target = np.array([FIELD_LENGTH, FIELD_WIDTH/2])
                elif closest_player < 22: # Team B
                    goal_target = np.array([0, FIELD_WIDTH/2])
                else: # Ref (shouldn't kick)
                    goal_target = np.array([FIELD_LENGTH/2, FIELD_WIDTH/2])
                
                kick_dir = goal_target - current_positions[-1]
                kick_dir /= np.linalg.norm(kick_dir)
                velocities[-1] = kick_dir * 2.0 # Kick speed
            else:
                ball_owner = closest_player
        
        # Save frame
        # Flatten: [x0, y0, x1, y1, ...]
        trajectory_data.append(current_positions.flatten())
        
    return np.array(trajectory_data)

for subdir in subdirs:
    dir_path = os.path.join(base_dir, subdir)
    os.makedirs(dir_path, exist_ok=True)
    
    print(f"Generating full match data for {subdir}...")
    for i in range(5):
        # Generate 200 frames of data for 24 agents
        data = generate_match_simulation(200)
        
        # Save format: comma separated
        np.savetxt(os.path.join(dir_path, f"sample_{i}.txt"), data, delimiter=",", fmt="%.4f")

print("Full match dummy data generation complete.")