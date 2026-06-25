$ErrorActionPreference = "Stop"
.\.venv\Scripts\python.exe -m src.evaluate `
  --csv data/fer2013.csv `
  --checkpoint outputs/resnet18_20260617_133257/best_model.pt `
  --arch resnet18 `
  --batch-size 128 `
  --num-workers 0 `
  --tta hflip
