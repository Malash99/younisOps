#!/usr/bin/env python3
"""
Create CSV Metadata from JSON Dataset
Generate both CSV (for fast analysis) and keep JSON (for detailed access)
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path

def json_to_csv_metadata(dataset_path):
    """Convert JSON metadata to CSV for fast bulk access"""
    print("Creating CSV metadata from JSON dataset...")
    
    dataset_path = Path(dataset_path)
    
    # Load dataset info
    with open(dataset_path / "dataset_info.json", 'r') as f:
        dataset_info = json.load(f)
    
    print(f"Processing {len(dataset_info['frames'])} frames...")
    
    # Create CSV records
    csv_records = []
    
    for frame_info in dataset_info['frames']:
        frame_id = frame_info['frame_id']
        
        # Load detailed JSON metadata
        json_file = dataset_path / "metadata" / f"frame_{frame_id:06d}.json"
        with open(json_file, 'r') as f:
            frame_data = json.load(f)
        
        # Extract key information for CSV
        record = {
            # Basic frame info
            'frame_id': frame_id,
            'timestamp': frame_data['timestamp'],
            'image_file': frame_data['image']['filename'],
            'image_width': frame_data['image']['resolution'][0],
            'image_height': frame_data['image']['resolution'][1],
            'encoding': frame_data['image']['encoding'],
            
            # Ground truth (camera frame)
            'gt_pos_x': frame_data['ground_truth']['position'][0],
            'gt_pos_y': frame_data['ground_truth']['position'][1], 
            'gt_pos_z': frame_data['ground_truth']['position'][2],
            'gt_quat_x': frame_data['ground_truth']['quaternion'][0],
            'gt_quat_y': frame_data['ground_truth']['quaternion'][1],
            'gt_quat_z': frame_data['ground_truth']['quaternion'][2],
            'gt_quat_w': frame_data['ground_truth']['quaternion'][3],
            
            # Thruster PWM commands (8 channels)
            'pwm_channel_0': frame_data['thruster']['pwm_channels'][0],
            'pwm_channel_1': frame_data['thruster']['pwm_channels'][1],
            'pwm_channel_2': frame_data['thruster']['pwm_channels'][2],
            'pwm_channel_3': frame_data['thruster']['pwm_channels'][3],
            'pwm_channel_4': frame_data['thruster']['pwm_channels'][4],
            'pwm_channel_5': frame_data['thruster']['pwm_channels'][5],
            'pwm_channel_6': frame_data['thruster']['pwm_channels'][6],
            'pwm_channel_7': frame_data['thruster']['pwm_channels'][7],
            'pwm_sync_quality': frame_data['thruster']['time_diff'],
            
            # IMU window summary (central reading)
            'imu_window_size': frame_data['imu_window']['size'],
            'imu_center_timestamp': frame_data['imu_window']['center_timestamp'],
        }
        
        # Add central IMU reading (middle of window)
        imu_readings = frame_data['imu_window']['readings']
        if imu_readings:
            central_imu = imu_readings[len(imu_readings)//2]  # Middle reading
            record.update({
                'imu_acc_x': central_imu['linear_acceleration'][0],
                'imu_acc_y': central_imu['linear_acceleration'][1],
                'imu_acc_z': central_imu['linear_acceleration'][2],
                'imu_gyro_x': central_imu['angular_velocity'][0],
                'imu_gyro_y': central_imu['angular_velocity'][1],
                'imu_gyro_z': central_imu['angular_velocity'][2],
            })
        
        # Add source bag info if available
        if 'source_bag' in frame_data:
            record['source_bag'] = frame_data['source_bag']
            record['bag_frame_id'] = frame_data.get('bag_frame_id', -1)
        
        csv_records.append(record)
    
    # Create DataFrame
    df = pd.DataFrame(csv_records)
    
    # Save CSV
    csv_file = dataset_path / "dataset_metadata.csv"
    df.to_csv(csv_file, index=False)
    
    print(f"CSV metadata saved: {csv_file}")
    print(f"CSV shape: {df.shape}")
    print(f"CSV columns: {len(df.columns)} columns")
    
    # Create summary statistics
    summary_stats = {
        'total_frames': len(df),
        'duration_seconds': df['timestamp'].max() - df['timestamp'].min(),
        'avg_frequency': len(df) / (df['timestamp'].max() - df['timestamp'].min()),
        'ground_truth_range': {
            'pos_x': [df['gt_pos_x'].min(), df['gt_pos_x'].max()],
            'pos_y': [df['gt_pos_y'].min(), df['gt_pos_y'].max()],
            'pos_z': [df['gt_pos_z'].min(), df['gt_pos_z'].max()]
        },
        'thruster_stats': {
            'pwm_min': int(df[[f'pwm_channel_{i}' for i in range(8)]].values.min()),
            'pwm_max': int(df[[f'pwm_channel_{i}' for i in range(8)]].values.max()),
            'pwm_avg_sync_quality': float(df['pwm_sync_quality'].mean())
        }
    }
    
    # Save summary
    with open(dataset_path / "dataset_summary.json", 'w') as f:
        json.dump(summary_stats, f, indent=2)
    
    print(f"\nDataset Summary:")
    print(f"- Total frames: {summary_stats['total_frames']}")
    print(f"- Duration: {summary_stats['duration_seconds']:.1f} seconds")
    print(f"- Frequency: {summary_stats['avg_frequency']:.1f} Hz")
    print(f"- Position range: X=[{summary_stats['ground_truth_range']['pos_x'][0]:.2f}, {summary_stats['ground_truth_range']['pos_x'][1]:.2f}]")
    
    return df, summary_stats

def create_usage_examples():
    """Create usage examples for both CSV and JSON access"""
    
    usage_examples = {
        'csv_usage': '''
# Fast CSV Access Examples
import pandas as pd
import numpy as np

# 1. Load entire dataset instantly
df = pd.read_csv('extracted_dataset/full_vito_dataset/dataset_metadata.csv')

# 2. Quick filtering and analysis
recent_frames = df[df['timestamp'] > df['timestamp'].median()]
high_motion = df[df['pwm_channel_0'].abs() > df['pwm_channel_0'].std()]

# 3. Trajectory plotting
import matplotlib.pyplot as plt
plt.figure(figsize=(12, 4))
plt.subplot(131)
plt.plot(df['gt_pos_x'], df['gt_pos_y'])
plt.title('XY Trajectory')
plt.subplot(132) 
plt.plot(df['timestamp'], df['gt_pos_z'])
plt.title('Z vs Time')
plt.subplot(133)
plt.plot(df['timestamp'], df['pwm_channel_0'])
plt.title('PWM Channel 0 vs Time')
plt.tight_layout()
plt.show()

# 4. Statistical analysis
print(f"Average speed: {np.diff(df[['gt_pos_x', 'gt_pos_y', 'gt_pos_z']].values, axis=0).mean():.3f}")
print(f"Thruster usage: PWM0 std={df['pwm_channel_0'].std():.1f} microseconds")

# 5. ML preprocessing
features = df[['imu_acc_x', 'imu_acc_y', 'imu_acc_z', 
              'imu_gyro_x', 'imu_gyro_y', 'imu_gyro_z',
              'pwm_channel_0', 'pwm_channel_1', 'pwm_channel_2']].values
targets = df[['gt_pos_x', 'gt_pos_y', 'gt_pos_z']].values
''',
        
        'json_usage': '''
# Detailed JSON Access Examples  
import json
import cv2

# 1. Load specific frame with full detail
frame_id = 42
with open(f'extracted_dataset/full_vito_dataset/metadata/frame_{frame_id:06d}.json') as f:
    frame_data = json.load(f)

# 2. Access complete IMU window (10 readings)
imu_window = frame_data['imu_window']['readings']
for i, reading in enumerate(imu_window):
    print(f"IMU {i}: t={reading['timestamp']:.3f}, acc={reading['linear_acceleration']}")

# 3. Load corresponding image
image_path = f"extracted_dataset/full_vito_dataset/images/{frame_data['image']['filename']}"
image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

# 4. Access all metadata
print(f"Frame {frame_id}:")
print(f"- Timestamp: {frame_data['timestamp']}")
print(f"- Image: {frame_data['image']['resolution']} {frame_data['image']['encoding']}")
print(f"- Ground truth: {frame_data['ground_truth']['position']}")
print(f"- Thruster: {frame_data['thruster']['force']}")
print(f"- IMU window: {len(frame_data['imu_window']['readings'])} readings")
''',
        
        'hybrid_usage': '''
# Best of Both: Hybrid CSV + JSON Usage
import pandas as pd
import json
import cv2

# 1. Use CSV for fast filtering
df = pd.read_csv('extracted_dataset/full_vito_dataset/dataset_metadata.csv')

# Find interesting frames
high_motion_frames = df[df['pwm_channel_0'].abs() > 1600]['frame_id'].tolist()

# 2. Use JSON for detailed analysis of interesting frames
for frame_id in high_motion_frames[:5]:  # First 5 high-motion frames
    # Load detailed JSON
    with open(f'extracted_dataset/full_vito_dataset/metadata/frame_{frame_id:06d}.json') as f:
        frame_data = json.load(f)
    
    # Load image
    image_path = f"extracted_dataset/full_vito_dataset/images/{frame_data['image']['filename']}"
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    
    # Analyze complete IMU sequence
    imu_sequence = [r['linear_acceleration'] for r in frame_data['imu_window']['readings']]
    
    print(f"High-motion frame {frame_id}: pwm0={frame_data['thruster']['pwm_channels'][0]} us")
    print(f"  IMU sequence length: {len(imu_sequence)}")
    print(f"  Image stats: min={image.min()}, max={image.max()}")
'''
    }
    
    return usage_examples

def main():
    """Create CSV metadata and usage examples"""
    print("="*60)
    print("CSV METADATA CREATOR")
    print("Best of Both: CSV for Speed + JSON for Detail")
    print("="*60)
    
    # Check if we have a dataset to convert
    dataset_paths = [
        "extracted_dataset/real_vito_dataset",
        "extracted_dataset/full_vito_dataset"
    ]
    
    dataset_path = None
    for path in dataset_paths:
        if Path(path).exists():
            dataset_path = path
            print(f"Found dataset: {dataset_path}")
            break
    
    if not dataset_path:
        print("No dataset found. Run the extractor first.")
        return False
    
    try:
        # Create CSV metadata
        df, summary = json_to_csv_metadata(dataset_path)
        
        # Create usage examples
        examples = create_usage_examples()
        
        # Save usage examples
        usage_file = Path(dataset_path) / "usage_examples.py"
        with open(usage_file, 'w') as f:
            f.write("#!/usr/bin/env python3\n")
            f.write('"""\nDataset Usage Examples\nBoth CSV and JSON access patterns\n"""\n\n')
            f.write("# CSV USAGE EXAMPLES\n")
            f.write(examples['csv_usage'])
            f.write("\n\n# JSON USAGE EXAMPLES\n")
            f.write(examples['json_usage'])
            f.write("\n\n# HYBRID USAGE (RECOMMENDED)\n")
            f.write(examples['hybrid_usage'])
        
        print(f"\nUsage examples saved: {usage_file}")
        
        print("\n" + "="*60)
        print("CSV + JSON HYBRID DATASET READY!")
        print("="*60)
        print("Benefits of hybrid approach:")
        print("+ CSV: Fast bulk analysis, filtering, plotting")
        print("+ JSON: Complete metadata, IMU windows, nested data")
        print("+ Usage examples: See usage_examples.py")
        print(f"+ Dataset summary: See dataset_summary.json")
        
        return True
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\nSUCCESS: Hybrid CSV+JSON metadata created!")
    else:
        print("\nFAILED: Check errors above")