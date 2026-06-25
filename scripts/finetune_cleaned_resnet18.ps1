$ErrorActionPreference = "Stop"
.\.venv\Scripts\python.exe -m src.train `
  --csv data/fer2013_cleaned.csv `
  --arch resnet18 `
  --resume-checkpoint outputs/resnet18_20260617_133257/best_model.pt `
  --epochs 10 `
  --batch-size 128 `
  --lr 0.00002 `
  --weight-decay 0.0003 `
  --balanced-loss `
  --augment `
  --label-smoothing 0.02 `
  --ema-decay 0.995 `
  --warmup-epochs 1 `
  --test-tta hflip `
  --amp `
  --patience 4
