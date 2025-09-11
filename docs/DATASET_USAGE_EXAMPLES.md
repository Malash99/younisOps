# 📊 VITO Dataset Usage Examples

**Complete guide for using the Real VITO dataset with both CSV and JSON formats**

---

## 🚀 Quick Start Examples

### 1. **Fast CSV Access (Recommended for Analysis)**

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load entire dataset instantly
df = pd.read_csv('extracted_dataset/real_vito_dataset/dataset_metadata.csv')

print(f"Dataset: {len(df)} frames")
print(f"Columns: {df.columns.tolist()}")
print(f"Duration: {df['timestamp'].max() - df['timestamp'].min():.1f} seconds")
```

### 2. **Detailed JSON Access (For Complete Metadata)**

```python
import json
import cv2

# Load specific frame with complete metadata
frame_id = 42
with open(f'extracted_dataset/real_vito_dataset/metadata/frame_{frame_id:06d}.json') as f:
    frame_data = json.load(f)

# Load corresponding underwater image
image_path = f"extracted_dataset/real_vito_dataset/images/{frame_data['image']['filename']}"
image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

print(f"Image shape: {image.shape}")
print(f"IMU readings: {len(frame_data['imu_window']['readings'])}")
```

---

## 📈 Analysis Examples

### **Trajectory Analysis**

```python
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Load dataset
df = pd.read_csv('extracted_dataset/real_vito_dataset/dataset_metadata.csv')

# Plot 3D trajectory
fig = plt.figure(figsize=(15, 5))

# XY trajectory
plt.subplot(131)
plt.plot(df['gt_pos_x'], df['gt_pos_y'], 'b-', linewidth=2, alpha=0.8)
plt.scatter(df['gt_pos_x'].iloc[0], df['gt_pos_y'].iloc[0], c='green', s=100, label='Start')
plt.scatter(df['gt_pos_x'].iloc[-1], df['gt_pos_y'].iloc[-1], c='red', s=100, label='End')
plt.xlabel('X Position (m)')
plt.ylabel('Y Position (m)')
plt.title('XY Trajectory')
plt.legend()
plt.grid(True)
plt.axis('equal')

# Z over time
plt.subplot(132)
time_rel = df['timestamp'] - df['timestamp'].iloc[0]
plt.plot(time_rel, df['gt_pos_z'], 'r-', linewidth=2)
plt.xlabel('Time (s)')
plt.ylabel('Z Position (m)')
plt.title('Depth Profile')
plt.grid(True)

# 3D trajectory
ax = plt.subplot(133, projection='3d')
ax.plot(df['gt_pos_x'], df['gt_pos_y'], df['gt_pos_z'], 'b-', alpha=0.8)
ax.scatter(df['gt_pos_x'].iloc[0], df['gt_pos_y'].iloc[0], df['gt_pos_z'].iloc[0], 
           c='green', s=100, label='Start')
ax.set_xlabel('X (m)')
ax.set_ylabel('Y (m)')
ax.set_zlabel('Z (m)')
ax.set_title('3D Trajectory')

plt.tight_layout()
plt.show()
```

### **Sensor Data Analysis**

```python
# IMU and Thruster Analysis
fig, axes = plt.subplots(2, 3, figsize=(18, 10))

# IMU accelerations
axes[0,0].plot(time_rel, df['imu_acc_x'], label='X')
axes[0,0].plot(time_rel, df['imu_acc_y'], label='Y')
axes[0,0].plot(time_rel, df['imu_acc_z'], label='Z')
axes[0,0].set_title('IMU Linear Acceleration')
axes[0,0].set_ylabel('Acceleration (m/s²)')
axes[0,0].legend()
axes[0,0].grid(True)

# IMU angular velocities
axes[0,1].plot(time_rel, df['imu_gyro_x'], label='X')
axes[0,1].plot(time_rel, df['imu_gyro_y'], label='Y')
axes[0,1].plot(time_rel, df['imu_gyro_z'], label='Z')
axes[0,1].set_title('IMU Angular Velocity')
axes[0,1].set_ylabel('Angular Velocity (rad/s)')
axes[0,1].legend()
axes[0,1].grid(True)

# Thruster forces
axes[0,2].plot(time_rel, df['thrust_force_x'], label='X')
axes[0,2].plot(time_rel, df['thrust_force_y'], label='Y')
axes[0,2].plot(time_rel, df['thrust_force_z'], label='Z')
axes[0,2].set_title('Thruster Forces')
axes[0,2].set_ylabel('Force (N)')
axes[0,2].legend()
axes[0,2].grid(True)

# Thruster torques
axes[1,0].plot(time_rel, df['thrust_torque_x'], label='X')
axes[1,0].plot(time_rel, df['thrust_torque_y'], label='Y')
axes[1,0].plot(time_rel, df['thrust_torque_z'], label='Z')
axes[1,0].set_title('Thruster Torques')
axes[1,0].set_xlabel('Time (s)')
axes[1,0].set_ylabel('Torque (Nm)')
axes[1,0].legend()
axes[1,0].grid(True)

# Motion statistics
motion_magnitude = np.sqrt(df['gt_pos_x']**2 + df['gt_pos_y']**2 + df['gt_pos_z']**2)
axes[1,1].plot(time_rel, motion_magnitude, 'purple', linewidth=2)
axes[1,1].set_title('Distance from Origin')
axes[1,1].set_xlabel('Time (s)')
axes[1,1].set_ylabel('Distance (m)')
axes[1,1].grid(True)

# Correlation analysis
thrust_mag = np.sqrt(df['thrust_force_x']**2 + df['thrust_force_y']**2 + df['thrust_force_z']**2)
axes[1,2].scatter(thrust_mag, motion_magnitude, alpha=0.6)
axes[1,2].set_xlabel('Thrust Magnitude (N)')
axes[1,2].set_ylabel('Position Magnitude (m)')
axes[1,2].set_title('Thrust vs Position')
axes[1,2].grid(True)

plt.tight_layout()
plt.show()
```

---

## 🤖 Machine Learning Examples

### **Visual Odometry Dataset**

```python
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import cv2
from pathlib import Path

class VITODataset(Dataset):
    def __init__(self, dataset_path, csv_file='dataset_metadata.csv', split='train'):
        self.dataset_path = Path(dataset_path)
        
        # Load CSV metadata for fast access
        self.df = pd.read_csv(self.dataset_path / csv_file)
        
        # Load train/val split
        with open(self.dataset_path / 'train_val_split.json') as f:
            splits = json.load(f)
        
        # Filter to split
        frame_ids = splits[split]['frame_ids']
        self.df = self.df[self.df['frame_id'].isin(frame_ids)].reset_index(drop=True)
        
        print(f"Loaded {len(self.df)} {split} frames")
    
    def __len__(self):
        return len(self.df)
    
    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        
        # Load underwater image
        image_path = self.dataset_path / 'images' / row['image_file']
        image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        
        # Normalize to [0, 1]
        image = torch.from_numpy(image).float() / 255.0
        
        # IMU data (central reading from CSV)
        imu_data = torch.tensor([
            row['imu_acc_x'], row['imu_acc_y'], row['imu_acc_z'],
            row['imu_gyro_x'], row['imu_gyro_y'], row['imu_gyro_z']
        ])
        
        # Ground truth pose
        position = torch.tensor([row['gt_pos_x'], row['gt_pos_y'], row['gt_pos_z']])
        quaternion = torch.tensor([row['gt_quat_x'], row['gt_quat_y'], 
                                  row['gt_quat_z'], row['gt_quat_w']])
        
        return {
            'image': image.unsqueeze(0),  # Add channel dimension
            'imu': imu_data,
            'position': position,
            'quaternion': quaternion,
            'timestamp': row['timestamp']
        }

# Usage
dataset = VITODataset('extracted_dataset/real_vito_dataset', split='train')
dataloader = DataLoader(dataset, batch_size=8, shuffle=True, num_workers=2)

for batch in dataloader:
    images = batch['image']      # [B, 1, H, W] 
    imu = batch['imu']           # [B, 6]
    positions = batch['position'] # [B, 3]
    
    print(f"Batch: {images.shape} images, {imu.shape} IMU, {positions.shape} poses")
    break
```

### **Sequence-Based Learning**

```python
class VITOSequenceDataset(Dataset):
    """Dataset for sequence-based learning (multiple frames)"""
    
    def __init__(self, dataset_path, sequence_length=5, split='train'):
        self.dataset_path = Path(dataset_path)
        self.sequence_length = sequence_length
        
        # Load data
        self.df = pd.read_csv(self.dataset_path / 'dataset_metadata.csv')
        
        with open(self.dataset_path / 'train_val_split.json') as f:
            splits = json.load(f)
        
        frame_ids = splits[split]['frame_ids']
        self.df = self.df[self.df['frame_id'].isin(frame_ids)].reset_index(drop=True)
        
        # Create valid sequence indices
        self.valid_indices = list(range(len(self.df) - sequence_length + 1))
        
    def __len__(self):
        return len(self.valid_indices)
    
    def __getitem__(self, idx):
        start_idx = self.valid_indices[idx]
        
        # Get sequence of frames
        sequence_data = self.df.iloc[start_idx:start_idx + self.sequence_length]
        
        # Load sequence of images
        images = []
        for _, row in sequence_data.iterrows():
            image_path = self.dataset_path / 'images' / row['image_file']
            image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
            images.append(torch.from_numpy(image).float() / 255.0)
        
        images = torch.stack(images)  # [T, H, W]
        
        # IMU sequence
        imu_sequence = torch.tensor(sequence_data[['imu_acc_x', 'imu_acc_y', 'imu_acc_z',
                                                  'imu_gyro_x', 'imu_gyro_y', 'imu_gyro_z']].values)
        
        # Position trajectory
        positions = torch.tensor(sequence_data[['gt_pos_x', 'gt_pos_y', 'gt_pos_z']].values)
        
        # Thruster commands
        thrusters = torch.tensor(sequence_data[['thrust_force_x', 'thrust_force_y', 'thrust_force_z',
                                               'thrust_torque_x', 'thrust_torque_y', 'thrust_torque_z']].values)
        
        return {
            'images': images.unsqueeze(1),    # [T, 1, H, W]
            'imu': imu_sequence,             # [T, 6]
            'positions': positions,          # [T, 3] 
            'thrusters': thrusters,          # [T, 6]
            'timestamps': torch.tensor(sequence_data['timestamp'].values)
        }

# Usage for temporal models (RNNs, Transformers)
seq_dataset = VITOSequenceDataset('extracted_dataset/real_vito_dataset', sequence_length=10)
seq_dataloader = DataLoader(seq_dataset, batch_size=4, shuffle=True)

for batch in seq_dataloader:
    print(f"Sequence batch:")
    print(f"  Images: {batch['images'].shape}")      # [B, T, 1, H, W]
    print(f"  IMU: {batch['imu'].shape}")           # [B, T, 6] 
    print(f"  Positions: {batch['positions'].shape}") # [B, T, 3]
    print(f"  Thrusters: {batch['thrusters'].shape}") # [B, T, 6]
    break
```

---

## 🔍 Advanced Analysis Examples

### **Complete IMU Window Analysis**

```python
def analyze_complete_imu_window(dataset_path, frame_id):
    """Analyze complete IMU window using detailed JSON"""
    
    # Load detailed JSON metadata
    with open(f'{dataset_path}/metadata/frame_{frame_id:06d}.json') as f:
        frame_data = json.load(f)
    
    # Extract complete IMU window
    imu_window = frame_data['imu_window']['readings']
    
    # Convert to arrays
    timestamps = [r['timestamp'] for r in imu_window]
    accels = np.array([r['linear_acceleration'] for r in imu_window])
    gyros = np.array([r['angular_velocity'] for r in imu_window])
    
    # Plot complete IMU window
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    
    # Accelerations
    axes[0].plot(timestamps, accels[:, 0], 'r-', label='X')
    axes[0].plot(timestamps, accels[:, 1], 'g-', label='Y') 
    axes[0].plot(timestamps, accels[:, 2], 'b-', label='Z')
    axes[0].axvline(frame_data['timestamp'], color='black', linestyle='--', label='Camera Frame')
    axes[0].set_ylabel('Linear Acceleration (m/s²)')
    axes[0].set_title(f'IMU Window for Frame {frame_id}')
    axes[0].legend()
    axes[0].grid(True)
    
    # Angular velocities
    axes[1].plot(timestamps, gyros[:, 0], 'r-', label='X')
    axes[1].plot(timestamps, gyros[:, 1], 'g-', label='Y')
    axes[1].plot(timestamps, gyros[:, 2], 'b-', label='Z')
    axes[1].axvline(frame_data['timestamp'], color='black', linestyle='--', label='Camera Frame')
    axes[1].set_ylabel('Angular Velocity (rad/s)')
    axes[1].set_xlabel('Timestamp')
    axes[1].legend()
    axes[1].grid(True)
    
    plt.tight_layout()
    plt.show()
    
    return accels, gyros, timestamps

# Usage
accels, gyros, timestamps = analyze_complete_imu_window('extracted_dataset/real_vito_dataset', 50)
```

### **Multi-Modal Correlation Analysis**

```python
def multi_modal_analysis(dataset_path):
    """Analyze correlations between different sensor modalities"""
    
    df = pd.read_csv(f'{dataset_path}/dataset_metadata.csv')
    
    # Calculate derived features
    df['motion_speed'] = np.sqrt(
        np.diff(df['gt_pos_x'], prepend=df['gt_pos_x'].iloc[0])**2 +
        np.diff(df['gt_pos_y'], prepend=df['gt_pos_y'].iloc[0])**2 +
        np.diff(df['gt_pos_z'], prepend=df['gt_pos_z'].iloc[0])**2
    ) / np.diff(df['timestamp'], prepend=0.05)  # Assume 20Hz
    
    df['thrust_magnitude'] = np.sqrt(
        df['thrust_force_x']**2 + df['thrust_force_y']**2 + df['thrust_force_z']**2
    )
    
    df['imu_magnitude'] = np.sqrt(
        df['imu_acc_x']**2 + df['imu_acc_y']**2 + df['imu_acc_z']**2
    )
    
    # Correlation matrix
    features = ['motion_speed', 'thrust_magnitude', 'imu_magnitude',
                'thrust_force_x', 'thrust_force_y', 'thrust_force_z',
                'imu_acc_x', 'imu_acc_y', 'imu_acc_z']
    
    corr_matrix = df[features].corr()
    
    plt.figure(figsize=(10, 8))
    plt.imshow(corr_matrix, cmap='RdBu_r', vmin=-1, vmax=1)
    plt.colorbar(label='Correlation')
    plt.xticks(range(len(features)), features, rotation=45)
    plt.yticks(range(len(features)), features)
    plt.title('Multi-Modal Sensor Correlation Matrix')
    
    # Add correlation values
    for i in range(len(features)):
        for j in range(len(features)):
            plt.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}', 
                    ha='center', va='center', color='white' if abs(corr_matrix.iloc[i, j]) > 0.5 else 'black')
    
    plt.tight_layout()
    plt.show()
    
    return corr_matrix

# Usage
corr_matrix = multi_modal_analysis('extracted_dataset/real_vito_dataset')
```

---

## 🎯 **Performance Tips**

### **Fast Data Loading**
```python
# Use CSV for bulk operations
df = pd.read_csv('dataset_metadata.csv')

# Pre-filter interesting frames
high_activity = df[df['thrust_magnitude'] > df['thrust_magnitude'].quantile(0.8)]

# Then load detailed JSON only for interesting frames
for frame_id in high_activity['frame_id'].head(10):
    with open(f'metadata/frame_{frame_id:06d}.json') as f:
        detailed_data = json.load(f)
    # Process detailed data...
```

### **Memory Efficient Image Loading**
```python
def load_image_batch(dataset_path, frame_ids, target_size=(360, 270)):
    """Load and resize images efficiently"""
    images = []
    for frame_id in frame_ids:
        # Load from CSV metadata
        image_file = df.loc[df['frame_id'] == frame_id, 'image_file'].iloc[0]
        image_path = f"{dataset_path}/images/{image_file}"
        
        # Load and resize
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        image = cv2.resize(image, target_size)
        images.append(image)
    
    return np.array(images)
```

---

## 📚 **Summary: CSV vs JSON**

| Use Case | Format | Why |
|----------|---------|-----|
| **Bulk Analysis** | CSV | Fast pandas operations, filtering, statistics |
| **Plotting & Visualization** | CSV | Direct access to all numeric data |
| **ML Preprocessing** | CSV | Efficient batch loading, feature extraction |
| **Complete IMU Windows** | JSON | Full 10-reading sequences per frame |
| **Detailed Metadata** | JSON | Nested structures, complete information |
| **Custom Processing** | JSON | Flexible access to all available data |

**Best Practice**: Use CSV for exploration and filtering, then JSON for detailed processing of interesting frames.

---

This hybrid approach gives you the **speed of CSV** for analysis and the **completeness of JSON** for detailed work! 🚀