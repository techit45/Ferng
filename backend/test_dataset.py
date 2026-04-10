#!/usr/bin/env python3
"""
Test script to download and inspect Kaggle oral cancer dataset
"""

import kagglehub
import os
import pandas as pd

print("=" * 60)
print("Downloading Oral Cancer Prediction Dataset from Kaggle")
print("=" * 60)

try:
    # Download latest version
    path = kagglehub.dataset_download("ankushpanday2/oral-cancer-prediction-dataset")
    
    print(f"\n✅ Dataset downloaded successfully!")
    print(f"📁 Path to dataset files: {path}\n")
    
    # List all files in the dataset
    print("=" * 60)
    print("Files in dataset:")
    print("=" * 60)
    
    for root, dirs, files in os.walk(path):
        for file in files:
            file_path = os.path.join(root, file)
            file_size = os.path.getsize(file_path) / 1024  # Size in KB
            print(f"📄 {file} ({file_size:.2f} KB)")
            
            # If it's a CSV file, inspect its structure
            if file.endswith('.csv'):
                print(f"\n   Inspecting {file}:")
                try:
                    df = pd.read_csv(file_path)
                    print(f"   Rows: {len(df)}, Columns: {len(df.columns)}")
                    print(f"   Column names: {list(df.columns)}")
                    print(f"\n   First 5 rows:")
                    print(df.head())
                    print(f"\n   Data types:")
                    print(df.dtypes)
                    print(f"\n   Missing values:")
                    print(df.isnull().sum())
                except Exception as e:
                    print(f"   ❌ Error reading CSV: {e}")
    
    print("\n" + "=" * 60)
    print("Dataset inspection complete!")
    print("=" * 60)
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\nNote: You may need to configure Kaggle API credentials.")
    print("See: https://github.com/Kaggle/kaggle-api#api-credentials")
