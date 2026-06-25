$ErrorActionPreference = "Stop"
.\.venv\Scripts\python.exe -m src.train `
  --csv data/fer2013.csv `
  --arch resnet18 `
  --resume-checkpoint outputs/resnet18_20260617_133257/best_model.pt `
  --epochs 12 `
  --batch-size 96 `
  --lr 0.00003 `
  --weight-decay 0.0003 `
  --balanced-loss `
  --augment `
  --label-smoothing 0.03 `
  --ema-decay 0.995 `
  --warmup-epochs 1 `
  --test-tta hflip `
  --patience 5
