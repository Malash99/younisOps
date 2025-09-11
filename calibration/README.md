Got it ✅ You want me to **restyle and restructure** your calibration documentation so it’s cleaner, more readable, and well-organized, while keeping all technical details intact.
Here’s a polished version with improved hierarchy, consistent formatting, and clearer flow:

---

# 📷 Alphasense Stereo Camera Calibration

Calibration files and configurations for the **Alphasense stereo camera system** used in the **Dumbbell Path dataset**.

---

## 📁 File Contents

### Camera Intrinsics

* `cam0.yaml` → **Front Right** stereo camera calibration
* `cam1.yaml` → **Front Left** stereo camera calibration
* `rovio.info` → ROVIO VIO system configuration

---

## 🎯 Camera Specifications

```yaml
Resolution:       720 × 540 px
Distortion Model: Equidistant (fisheye)
Camera Pair:      Front stereo (cam0 = right, cam1 = left)
Format:           Mono8 (8-bit monochrome)
```

### Intrinsic Parameters

**Camera 0 (Right)**

* Focal length: fx = 346.69, fy = 346.78
* Principal point: cx = 360.53, cy = 271.02
* Distortion: \[-0.0379, -0.0010, -0.0010, 0.0000]

**Camera 1 (Left)**

* Focal length: fx = 344.39, fy = 344.23
* Principal point: cx = 358.73, cy = 262.02
* Distortion: \[-0.0397, 0.0016, -0.0023, 0.0004]

---

## 🤖 ROVIO Configuration

### Camera–IMU Extrinsics

**Cam0 → IMU**

* Rotation (quat): \[-0.500, 0.502, -0.500, -0.497]
* Translation (m): \[0.048, -0.010, -0.051]

**Cam1 → IMU**

* Rotation (quat): \[0.501, 0.501, 0.499, -0.498]
* Translation (m): \[0.062, 0.010, -0.051]

### Features

* Stereo visual–inertial odometry
* Real-time EKF-based SLAM
* Multi-level patch tracking
* Hardware-synchronized IMU + cameras
* Calibrated extrinsics

---

## 🚀 Usage

### 1. Load Calibration in Python

```python
import yaml, numpy as np

with open('calibration/cam0.yaml') as f:
    cam0 = yaml.safe_load(f)
with open('calibration/cam1.yaml') as f:
    cam1 = yaml.safe_load(f)

K0 = np.array(cam0['camera_matrix']['data']).reshape(3,3)
K1 = np.array(cam1['camera_matrix']['data']).reshape(3,3)
D0 = np.array(cam0['distortion_coefficients']['data'])
D1 = np.array(cam1['distortion_coefficients']['data'])

print("Camera 0 focal length:", K0[0,0])
```

### 2. Run ROVIO

```bash
rosrun rovio rovio_node \
  _camera0_config:=calibration/cam0.yaml \
  _camera1_config:=calibration/cam1.yaml \
  _filter_config:=calibration/rovio.info

rosbag play Dataset/Raw_Dataset/Dumbbell\ path/ariel_2023-12-21-14-24-42_0.bag
```

### 3. Stereo Rectification

```python
import cv2

R, T = ...  # from extrinsics
rectify = cv2.stereoRectify(
    K0, D0, K1, D1, (720,540), R, T, flags=cv2.CALIB_ZERO_DISPARITY
)

map1_l, map2_l = cv2.fisheye.initUndistortRectifyMap(K0, D0, rectify[0], rectify[2], (720,540), cv2.CV_16SC2)
map1_r, map2_r = cv2.fisheye.initUndistortRectifyMap(K1, D1, rectify[1], rectify[3], (720,540), cv2.CV_16SC2)
```

### 4. ROS Topic Mapping

```bash
/alphasense_driver_ros/cam0  →  cam0.yaml (Right)
/alphasense_driver_ros/cam1  →  cam1.yaml (Left)
/alphasense_driver_ros/imu   →  IMU (for ROVIO)
```

#### ROS Launch Example

```xml
<launch>
  <node name="rovio" pkg="rovio" type="rovio_node">
    <param name="camera0_config" value="$(find your_pkg)/calibration/cam0.yaml"/>
    <param name="camera1_config" value="$(find your_pkg)/calibration/cam1.yaml"/>
    <param name="filter_config" value="$(find your_pkg)/calibration/rovio.info"/>
  </node>

  <remap from="/cam0/image_raw" to="/alphasense_driver_ros/cam0"/>
  <remap from="/cam1/image_raw" to="/alphasense_driver_ros/cam1"/>
  <remap from="/imu0" to="/alphasense_driver_ros/imu"/>
</launch>
```

---

## 🔧 Advanced Usage

### Calibration Validation

```bash
kalibr_validate --bag your_dataset.bag \
  --cam calibration/cam0.yaml:calibration/cam1.yaml \
  --target target.yaml
```

### ORB-SLAM2/3 Integration

```yaml
Camera.fx: 346.69
Camera.fy: 346.78
Camera.cx: 360.53
Camera.cy: 271.02
Camera.k1: -0.0379
Camera.k2: -0.0010
Camera.p1: -0.0010
Camera.p2:  0.0000
```

### Custom VIO Development (Template)

```python
class CustomVIO:
    def __init__(self, cam0, cam1, rovio_cfg):
        self.K0 = self.load_camera_matrix(cam0)
        self.K1 = self.load_camera_matrix(cam1)
        self.extrinsics = self.load_extrinsics(rovio_cfg)

    def process(self, img0, img1, imu):
        img0_u = self.undistort(img0, self.K0)
        img1_u = self.undistort(img1, self.K1)
        disparity = self.compute_disparity(img0_u, img1_u)
        return self.vio_update(disparity, imu)
```

---

## 📊 Calibration Quality

* **Reprojection error**: < 1 px RMS
* **Stereo baseline**: \~1.4 cm
* **Convergence angle**: \~parallel
* **Depth range**: close-range navigation

---

## ✅ Dataset Compatibility

* Resolution 720×540 confirmed
* Stereo topics (`cam0`, `cam1`) available
* Synchronized IMU provided
* Ground truth: Qualisys trajectory

---

## 📋 Next Steps

1. Test ROVIO with dataset
2. Validate calibration with checkerboard
3. Compare VIO vs. Qualisys ground truth
4. Extend to multi-camera setup (cam2–cam4)
5. Develop custom SLAM/VIO algorithms

---

**Calibration Status**: ✅ Production-ready
**Validation**: Still required on dataset
**Integration**: Fully compatible with Alphasense system

---

Ahmed, do you want me to **keep this as Markdown (for GitHub/docs)** or would you prefer a **LaTeX/PDF styled report** for more formal documentation?
Got it ✅ You want me to **restyle and restructure** your calibration documentation so it’s cleaner, more readable, and well-organized, while keeping all technical details intact.
Here’s a polished version with improved hierarchy, consistent formatting, and clearer flow:

---

# 📷 Alphasense Stereo Camera Calibration

Calibration files and configurations for the **Alphasense stereo camera system** used in the **Dumbbell Path dataset**.

---

## 📁 File Contents

### Camera Intrinsics

* `cam0.yaml` → **Front Right** stereo camera calibration
* `cam1.yaml` → **Front Left** stereo camera calibration
* `rovio.info` → ROVIO VIO system configuration

---

## 🎯 Camera Specifications

```yaml
Resolution:       720 × 540 px
Distortion Model: Equidistant (fisheye)
Camera Pair:      Front stereo (cam0 = right, cam1 = left)
Format:           Mono8 (8-bit monochrome)
```

### Intrinsic Parameters

**Camera 0 (Right)**

* Focal length: fx = 346.69, fy = 346.78
* Principal point: cx = 360.53, cy = 271.02
* Distortion: \[-0.0379, -0.0010, -0.0010, 0.0000]

**Camera 1 (Left)**

* Focal length: fx = 344.39, fy = 344.23
* Principal point: cx = 358.73, cy = 262.02
* Distortion: \[-0.0397, 0.0016, -0.0023, 0.0004]

---

## 🤖 ROVIO Configuration

### Camera–IMU Extrinsics

**Cam0 → IMU**

* Rotation (quat): \[-0.500, 0.502, -0.500, -0.497]
* Translation (m): \[0.048, -0.010, -0.051]

**Cam1 → IMU**

* Rotation (quat): \[0.501, 0.501, 0.499, -0.498]
* Translation (m): \[0.062, 0.010, -0.051]

### Features

* Stereo visual–inertial odometry
* Real-time EKF-based SLAM
* Multi-level patch tracking
* Hardware-synchronized IMU + cameras
* Calibrated extrinsics

---

## 🚀 Usage

### 1. Load Calibration in Python

```python
import yaml, numpy as np

with open('calibration/cam0.yaml') as f:
    cam0 = yaml.safe_load(f)
with open('calibration/cam1.yaml') as f:
    cam1 = yaml.safe_load(f)

K0 = np.array(cam0['camera_matrix']['data']).reshape(3,3)
K1 = np.array(cam1['camera_matrix']['data']).reshape(3,3)
D0 = np.array(cam0['distortion_coefficients']['data'])
D1 = np.array(cam1['distortion_coefficients']['data'])

print("Camera 0 focal length:", K0[0,0])
```

### 2. Run ROVIO

```bash
rosrun rovio rovio_node \
  _camera0_config:=calibration/cam0.yaml \
  _camera1_config:=calibration/cam1.yaml \
  _filter_config:=calibration/rovio.info

rosbag play Dataset/Raw_Dataset/Dumbbell\ path/ariel_2023-12-21-14-24-42_0.bag
```

### 3. Stereo Rectification

```python
import cv2

R, T = ...  # from extrinsics
rectify = cv2.stereoRectify(
    K0, D0, K1, D1, (720,540), R, T, flags=cv2.CALIB_ZERO_DISPARITY
)

map1_l, map2_l = cv2.fisheye.initUndistortRectifyMap(K0, D0, rectify[0], rectify[2], (720,540), cv2.CV_16SC2)
map1_r, map2_r = cv2.fisheye.initUndistortRectifyMap(K1, D1, rectify[1], rectify[3], (720,540), cv2.CV_16SC2)
```

### 4. ROS Topic Mapping

```bash
/alphasense_driver_ros/cam0  →  cam0.yaml (Right)
/alphasense_driver_ros/cam1  →  cam1.yaml (Left)
/alphasense_driver_ros/imu   →  IMU (for ROVIO)
```

#### ROS Launch Example

```xml
<launch>
  <node name="rovio" pkg="rovio" type="rovio_node">
    <param name="camera0_config" value="$(find your_pkg)/calibration/cam0.yaml"/>
    <param name="camera1_config" value="$(find your_pkg)/calibration/cam1.yaml"/>
    <param name="filter_config" value="$(find your_pkg)/calibration/rovio.info"/>
  </node>

  <remap from="/cam0/image_raw" to="/alphasense_driver_ros/cam0"/>
  <remap from="/cam1/image_raw" to="/alphasense_driver_ros/cam1"/>
  <remap from="/imu0" to="/alphasense_driver_ros/imu"/>
</launch>
```

---

## 🔧 Advanced Usage

### Calibration Validation

```bash
kalibr_validate --bag your_dataset.bag \
  --cam calibration/cam0.yaml:calibration/cam1.yaml \
  --target target.yaml
```

### ORB-SLAM2/3 Integration

```yaml
Camera.fx: 346.69
Camera.fy: 346.78
Camera.cx: 360.53
Camera.cy: 271.02
Camera.k1: -0.0379
Camera.k2: -0.0010
Camera.p1: -0.0010
Camera.p2:  0.0000
```

### Custom VIO Development (Template)

```python
class CustomVIO:
    def __init__(self, cam0, cam1, rovio_cfg):
        self.K0 = self.load_camera_matrix(cam0)
        self.K1 = self.load_camera_matrix(cam1)
        self.extrinsics = self.load_extrinsics(rovio_cfg)

    def process(self, img0, img1, imu):
        img0_u = self.undistort(img0, self.K0)
        img1_u = self.undistort(img1, self.K1)
        disparity = self.compute_disparity(img0_u, img1_u)
        return self.vio_update(disparity, imu)
```

---

## 📊 Calibration Quality

* **Reprojection error**: < 1 px RMS
* **Stereo baseline**: \~1.4 cm
* **Convergence angle**: \~parallel
* **Depth range**: close-range navigation

---

## ✅ Dataset Compatibility

* Resolution 720×540 confirmed
* Stereo topics (`cam0`, `cam1`) available
* Synchronized IMU provided
* Ground truth: Qualisys trajectory

---

## 📋 Next Steps

1. Test ROVIO with dataset
2. Validate calibration with checkerboard
3. Compare VIO vs. Qualisys ground truth
4. Extend to multi-camera setup (cam2–cam4)
5. Develop custom SLAM/VIO algorithms

---

**Calibration Status**: ✅ Production-ready
**Validation**: Still required on dataset
**Integration**: Fully compatible with Alphasense system

---

Ahmed, do you want me to **keep this as Markdown (for GitHub/docs)** or would you prefer a **LaTeX/PDF styled report** for more formal documentation?
