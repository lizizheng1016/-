import kagglehub
import shutil
import os

# Download latest version
print("正在下载 FER2013 数据集...")
path = kagglehub.dataset_download("msambare/fer2013")
print("数据集下载路径:", path)

# Find fer2013.csv in downloaded path
source_csv = None
for root, dirs, files in os.walk(path):
    for file in files:
        if file == "fer2013.csv":
            source_csv = os.path.join(root, file)
            break
    if source_csv:
        break

if source_csv:
    # Copy to data directory
    target_csv = "data/fer2013.csv"
    shutil.copy2(source_csv, target_csv)
    print(f"✓ 数据集已复制到: {target_csv}")
    
    # Check file size
    size_mb = os.path.getsize(target_csv) / (1024 * 1024)
    print(f"✓ 文件大小: {size_mb:.2f} MB")
else:
    print("✗ 未找到 fer2013.csv 文件")
    print(f"请检查下载目录: {path}")
