$ErrorActionPreference = "Stop"
.\.venv\Scripts\python.exe -m src.train `
  --csv data/fer2013.csv `
  --arch efficientnet_b0 `
  --epochs 40 `
  --batch-size 128 `
  --lr 0.0002 `
  --weight-decay 0.0002 `
  --balanced-loss `
  --strong-augment `
  --label-smoothing 0.05 `
  --mixup-alpha 0.15 `
  --cutmix-alpha 0.5 `
  --ema-decay 0.999 `
  --warmup-epochs 3 `
  --test-tta hflip `
  --amp `
  --patience 8
