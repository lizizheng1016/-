$ErrorActionPreference = "Stop"
.\.venv\Scripts\python.exe -m src.ensemble `
  --csv data/fer2013.csv `
  --split test `
  --batch-size 256 `
  --num-workers 0 `
  --tta hflip `
  --checkpoint outputs/resnet18_20260617_133257/best_model.pt::0.24 `
  --checkpoint outputs/efficientnet_b0_20260617_171057/best_model.pt::0.76 `
  --out-dir outputs/ensemble_resnet18_efficientnetb0_024_076_hflip
