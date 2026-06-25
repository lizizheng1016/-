# 数据集目录

请把 Kaggle 下载的 FER2013 标准 CSV 文件放到本目录：

```text
data/fer2013.csv
```

CSV 应包含以下列：

- `emotion`
- `pixels`
- `Usage`

如果暂时没有真实数据集，可以先运行下面命令生成一个很小的演示数据集，用来测试项目代码是否能跑通：

```powershell
python scripts\make_demo_fer2013.py --out data\demo_fer2013.csv
```

然后用演示数据快速跑一轮：

```powershell
python -m src.train --csv data\demo_fer2013.csv --arch mobilenet_v2 --epochs 1 --batch-size 16 --no-pretrained --num-workers 0
```

注意：`demo_fer2013.csv` 是合成数据，只能用于测试流程，不能写入正式实验报告作为真实准确率。

