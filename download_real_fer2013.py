import kagglehub
import shutil
import os

# Download the original FER2013 CSV dataset
print("正在下载真实的 FER2013 数据集...")
print("数据集来源: deadskull7/fer2013")

try:
    path = kagglehub.dataset_download("deadskull7/fer2013")
    print(f"数据集下载路径: {path}")
    
    # Find fer2013.csv in downloaded path
    source_csv = None
    for root, dirs, files in os.walk(path):
        for file in files:
            if file.lower() == "fer2013.csv":
                source_csv = os.path.join(root, file)
                break
        if source_csv:
            break
    
    if source_csv:
        # Backup old demo file
        if os.path.exists("data/fer2013.csv"):
            print("备份旧的数据集为 fer2013_demo_backup.csv")
            shutil.copy2("data/fer2013.csv", "data/fer2013_demo_backup.csv")
        
        # Copy to data directory
        target_csv = "data/fer2013.csv"
        shutil.copy2(source_csv, target_csv)
        print(f"✓ 数据集已复制到: {target_csv}")
        
        # Check file size
        size_mb = os.path.getsize(target_csv) / (1024 * 1024)
        print(f"✓ 文件大小: {size_mb:.2f} MB")
        
        # Count rows
        with open(target_csv, 'r') as f:
            line_count = sum(1 for line in f) - 1  # Subtract header
        print(f"✓ 数据行数: {line_count:,}")
        
    else:
        print("✗ 未找到 fer2013.csv 文件")
        print(f"请检查下载目录: {path}")
        print("目录内容:")
        for root, dirs, files in os.walk(path):
            for file in files:
                print(f"  - {os.path.join(root, file)}")
        
except Exception as e:
    print(f"✗ 下载失败: {e}")
    print("\n备选方案:")
    print("1. 手动从 Kaggle 下载: https://www.kaggle.com/datasets/deadskull7/fer2013")
    print("2. 下载后将 fer2013.csv 放到 data/ 目录")
