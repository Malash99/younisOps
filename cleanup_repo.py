#!/usr/bin/env python3
"""
Repository Cleanup Script
Remove unnecessary files and organize the repository
"""

import shutil
from pathlib import Path
import os

def cleanup_repository():
    """Clean up repository by removing temporary and duplicate files"""
    print("Starting repository cleanup...")
    
    # Files to remove (temporary/test files)
    files_to_remove = [
        "bagpy_image_extractor.py",
        "complete_trajectory_verification.py", 
        "debug_trajectory.py",
        "extract_real_images.py",
        "extract_real_pixels.py",
        "fast_definitive_analysis.json",
        "practical_vito_extractor.py",
        "real_image_extractor.py", 
        "simple_bag_test.py",
        "simple_trajectory_test.py",
        "test_plot.png",
        "test_trajectory.py",
        "trajectory_analyzer.py",
        "vito_dataset_extractor.py",
        "working_trajectory_test.py",
        "DEFINITIVE_DATASET_README.md"
    ]
    
    # Directories to remove (temporary/duplicate extractions)
    dirs_to_remove = [
        "extracted_dataset/real_images",
        "extracted_dataset/real_sensor_data", 
        "extracted_dataset/test_real_images",
        "extracted_dataset/vito_dataset"  # Keep only real_vito_dataset
    ]
    
    # Remove temporary files
    print("\nRemoving temporary files...")
    removed_files = 0
    for file_name in files_to_remove:
        file_path = Path(file_name)
        if file_path.exists():
            try:
                file_path.unlink()
                print(f"  Removed: {file_name}")
                removed_files += 1
            except Exception as e:
                print(f"  Error removing {file_name}: {e}")
        else:
            print(f"  Not found: {file_name}")
    
    # Remove temporary directories
    print("\nRemoving temporary directories...")
    removed_dirs = 0
    for dir_name in dirs_to_remove:
        dir_path = Path(dir_name)
        if dir_path.exists():
            try:
                shutil.rmtree(dir_path)
                print(f"  Removed directory: {dir_name}")
                removed_dirs += 1
            except Exception as e:
                print(f"  Error removing {dir_name}: {e}")
        else:
            print(f"  Not found: {dir_name}")
    
    # Organize remaining files
    print("\nOrganizing remaining files...")
    
    # Move final extractor to tools/
    final_extractor = Path("updated_vito_extractor.py")
    tools_dir = Path("tools")
    
    if final_extractor.exists():
        try:
            shutil.move(str(final_extractor), str(tools_dir / "final_vito_extractor.py"))
            print("  Moved updated_vito_extractor.py -> tools/final_vito_extractor.py")
        except Exception as e:
            print(f"  Error moving extractor: {e}")
    
    # Summary
    print(f"\n" + "="*50)
    print("REPOSITORY CLEANUP COMPLETE")
    print("="*50)
    print(f"Files removed: {removed_files}")
    print(f"Directories removed: {removed_dirs}")
    print(f"Repository is now organized and clean")
    
    return True

if __name__ == "__main__":
    success = cleanup_repository()
    if success:
        print("\nSUCCESS: Repository cleaned and organized!")
    else:
        print("\nFAILED: Check errors above")