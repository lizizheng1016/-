$ErrorActionPreference = "Stop"
python -m src.train `
  --csv data/fer2013.csv `
  --arch mobilenet_v2 `
  --epochs 20 `
  --batch-size 128 `
  --lr 0.0003 `
  --balanced-loss `
  --augment

