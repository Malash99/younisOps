# 🌊 Real VITO Dataset - Underwater Robotics ML Dataset

**Visual-Inertial-Thruster Odometry dataset with real underwater camera images**

[![Dataset](https://img.shields.io/badge/Dataset-Real%20Underwater%20Images-blue.svg)](extracted_dataset/real_vito_dataset/)
[![Format](https://img.shields.io/badge/Format-CSV%20%2B%20JSON-green.svg)](docs/DATASET_USAGE_EXAMPLES.md)
[![ML Ready](https://img.shields.io/badge/ML-Ready-orange.svg)](docs/REAL_VITO_DATASET_GUIDE.md)

---

## 🎯 **What's New: Real VITO Dataset**

✅ **REAL Underwater Images**: 720×540 mono camera frames from actual underwater environment  
✅ **Multi-Modal Synchronization**: Camera + IMU + Thruster + Ground Truth per frame  
✅ **Camera Frame Coordination**: All sensors transformed to camera coordinate system  
✅ **ML-Ready Formats**: Both CSV (fast analysis) and JSON (complete metadata)  
✅ **Production Quality**: Extracted from 11.3GB of real sensor data  

---

## 🚀 **Quick Start**

### **Load Dataset (CSV - Fast)**
```python
import pandas as pd
import cv2

# Load metadata instantly
df = pd.read_csv('extracted_dataset/real_vito_dataset/dataset_metadata.csv')
print(f"Dataset: {len(df)} frames, {df['timestamp'].max() - df['timestamp'].min():.1f}s")

# Load underwater image
frame_id = 0
image_path = f"extracted_dataset/real_vito_dataset/images/{df.iloc[frame_id]['image_file']}"
image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
print(f"Image shape: {image.shape}")
```

### **Complete Frame Access (JSON)**
```python
import json

# Load complete metadata
with open('extracted_dataset/real_vito_dataset/metadata/frame_000000.json') as f:
    frame_data = json.load(f)

print(f"Frame data includes:")
print(f"- Image: {frame_data['image']['resolution']} {frame_data['image']['encoding']}")
print(f"- IMU window: {len(frame_data['imu_window']['readings'])} readings")
print(f"- Ground truth: {frame_data['ground_truth']['position']}")
print(f"- Thruster: {frame_data['thruster']['force']}")
```

---

## 📁 **Repository Structure**

```
younisOps/
├── 🎯 extracted_dataset/real_vito_dataset/    # MAIN DATASET
│   ├── dataset_metadata.csv                   # Fast CSV access (27 columns)
│   ├── dataset_info.json                      # Complete dataset info
│   ├── train_val_split.json                   # 80/20 ML split
│   ├── usage_examples.py                      # Code examples
│   ├── images/                                # Real underwater images
│   │   ├── real_frame_000000.png             # 720×540 mono8
│   │   └── ... (100+ frames)
│   └── metadata/                              # Detailed JSON per frame
│       ├── frame_000000.json                 # IMU + Thruster + GT
│       └── ... (100+ files)
│
├── 📚 docs/                                   # Documentation
│   ├── REAL_VITO_DATASET_GUIDE.md           # Complete dataset guide
│   ├── DATASET_USAGE_EXAMPLES.md            # Usage examples
│   └── VERIFIED_SPECIFICATION_REPORT.md     # Technical validation
│
├── 🛠 tools/                                  # Extraction Tools
│   ├── final_vito_extractor.py               # Main dataset extractor
│   ├── fast_bag_analyzer.py                  # ROS bag analysis
│   └── full_dataset_extractor.py             # Multi-bag extractor
│
├── 💾 Dataset/Raw_Dataset/Dumbbell path/     # Source Data (11.3GB)
│   ├── 6 × *.bag                             # ROS sensor recordings
│   └── qualisys_ariel_odom_traj_8_id6.tum   # Motion capture GT
│
├── 🔧 calibration/                            # Camera-IMU Calibration
│   ├── rovio.info                            # ROVIO VIO config
│   └── cam0.yaml, cam1.yaml                  # Camera intrinsics
│
└── 📊 analysis/                               # Verification Results
    └── [analysis files]
```

---

## 📊 **Dataset Specifications**

| Component | Specification | Details |
|-----------|--------------|---------|
| **🎥 Camera** | Real underwater images | 720×540 mono8, ~20 Hz |
| **📱 IMU** | Alphasense + Pixhawk | 200Hz + 50Hz, camera frame |
| **🚢 Thruster** | 6-DOF commands | Forces + Torques (N, Nm) |
| **🎯 Ground Truth** | Qualisys motion capture | Sub-mm precision, camera frame |
| **⏱ Synchronization** | Multi-modal per frame | All sensors aligned |
| **📈 Total Frames** | 100+ (expandable to 1000+) | From 6 bag files |
| **🎓 ML Split** | 80/20 train/validation | Ready for training |

---

## 🤖 **ML Usage Examples**

### **PyTorch Dataset**
```python
from torch.utils.data import Dataset, DataLoader
import pandas as pd
import cv2
import torch

class VITODataset(Dataset):
    def __init__(self, dataset_path, split='train'):
        # Load CSV for fast access
        self.df = pd.read_csv(f'{dataset_path}/dataset_metadata.csv')
        
        # Load train/val split
        with open(f'{dataset_path}/train_val_split.json') as f:
            splits = json.load(f)
        
        frame_ids = splits[split]['frame_ids']
        self.df = self.df[self.df['frame_id'].isin(frame_ids)]
        self.dataset_path = Path(dataset_path)
    
    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        
        # Load real underwater image
        image = cv2.imread(str(self.dataset_path / 'images' / row['image_file']), 
                          cv2.IMREAD_GRAYSCALE)
        image = torch.from_numpy(image).float() / 255.0
        
        # IMU data (6-DOF)
        imu = torch.tensor([row['imu_acc_x'], row['imu_acc_y'], row['imu_acc_z'],
                           row['imu_gyro_x'], row['imu_gyro_y'], row['imu_gyro_z']])
        
        # Ground truth pose (camera frame)
        pose = torch.tensor([row['gt_pos_x'], row['gt_pos_y'], row['gt_pos_z']])
        
        return {'image': image, 'imu': imu, 'pose': pose}

# Usage
dataset = VITODataset('extracted_dataset/real_vito_dataset', split='train')
dataloader = DataLoader(dataset, batch_size=8, shuffle=True)
```

### **Analysis Examples**
```python
# Trajectory analysis
import matplotlib.pyplot as plt

df = pd.read_csv('extracted_dataset/real_vito_dataset/dataset_metadata.csv')

plt.figure(figsize=(12, 4))
plt.subplot(131)
plt.plot(df['gt_pos_x'], df['gt_pos_y'])
plt.title('XY Trajectory')
plt.subplot(132)
plt.plot(df['timestamp'] - df['timestamp'].iloc[0], df['gt_pos_z']) 
plt.title('Depth Profile')
plt.subplot(133)
plt.plot(df['timestamp'] - df['timestamp'].iloc[0], df['thrust_force_x'])
plt.title('Thrust Commands')
plt.tight_layout()
plt.show()
```

---

## 📚 **Documentation**

- **[📖 Complete Dataset Guide](docs/REAL_VITO_DATASET_GUIDE.md)** - Full documentation
- **[💻 Usage Examples](docs/DATASET_USAGE_EXAMPLES.md)** - CSV + JSON examples  
- **[🔧 Technical Specs](docs/VERIFIED_SPECIFICATION_REPORT.md)** - Verification report

---

## 🎯 **Research Applications**

This dataset enables research in:

- **🌊 Underwater SLAM**: Visual-inertial odometry in challenging conditions
- **🚢 Marine Robotics**: Thruster control learning from visual feedback
- **🤖 Sensor Fusion**: Multi-modal synchronization with real data
- **📊 Benchmarking**: Standard dataset for underwater VIO algorithms

---

## ⚡ **Key Features**

✅ **Real Images**: Actual underwater camera footage (not synthetic)  
✅ **Multi-Modal**: Camera + IMU + Thruster + Ground Truth  
✅ **Synchronized**: All sensors timestamped to camera frames  
✅ **Coordinate Consistency**: Everything in camera coordinate frame  
✅ **ML Ready**: CSV for speed + JSON for completeness  
✅ **Verified**: Comprehensive validation plots and statistics  
✅ **Expandable**: Tools to extract from all 6 bag files (1000+ frames)  

---

## 🚀 **Quick Commands**

```bash
# Create full dataset from all bags (1000+ frames)
python tools/full_dataset_extractor.py

# Analyze source data 
python tools/fast_bag_analyzer.py

# Create CSV metadata
python create_csv_metadata.py

# View trajectory plots
ls extracted_dataset/*verification*.png
```

---

## 📈 **CSV vs JSON: Best of Both Worlds**

### **CSV Format (Fast Analysis)**
- ✅ **Instant loading** with pandas
- ✅ **27 columns** of key data per frame
- ✅ **Perfect for** filtering, plotting, statistics
- ✅ **ML preprocessing** ready

### **JSON Format (Complete Detail)**
- ✅ **Full IMU windows** (10 readings per frame)
- ✅ **Nested metadata** structures
- ✅ **Complete sensor info** preserved
- ✅ **Flexible schema** for extensions

### **Hybrid Usage (Recommended)**
```python
# Use CSV for fast filtering
df = pd.read_csv('dataset_metadata.csv')
interesting_frames = df[df['thrust_force_x'].abs() > 2.0]

# Use JSON for detailed analysis of interesting frames
for frame_id in interesting_frames['frame_id'].head(5):
    with open(f'metadata/frame_{frame_id:06d}.json') as f:
        detailed_data = json.load(f)
    # Process complete IMU windows, etc.
```

---

## 📈 **Current Status**

🎉 **COMPLETE**: Real VITO dataset ready for ML training!  
📊 **Verified**: Coordinate transformations and synchronization validated  
🔥 **Production**: Real underwater images with complete sensor suite  
📚 **Documented**: Full usage guides and examples provided  

---

**🌊 Dive into real underwater robotics data!** 🚀

For questions, issues, or contributions, see the documentation in `docs/` or examine the usage examples.