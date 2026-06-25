from __future__ import annotations

import torch.nn as nn
from torchvision import models

from .config import NUM_CLASSES


SUPPORTED_ARCHES = ("resnet18", "resnet50", "mobilenet_v2", "efficientnet_b0")


def build_model(arch: str, num_classes: int = NUM_CLASSES, pretrained: bool = True) -> nn.Module:
    arch = arch.lower()
    if arch == "resnet18":
        weights = models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.resnet18(weights=weights)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return model
    if arch == "resnet50":
        weights = models.ResNet50_Weights.IMAGENET1K_V2 if pretrained else None
        model = models.resnet50(weights=weights)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return model
    if arch in {"mobilenet_v2", "mobilenetv2"}:
        weights = models.MobileNet_V2_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.mobilenet_v2(weights=weights)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
        return model
    if arch == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.efficientnet_b0(weights=weights)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
        return model
    raise ValueError(f"arch must be one of: {', '.join(SUPPORTED_ARCHES)}")


def get_gradcam_target_layer(model: nn.Module, arch: str) -> nn.Module:
    arch = arch.lower()
    if arch == "resnet18":
        return model.layer4[-1]
    if arch == "resnet50":
        return model.layer4[-1]
    if arch in {"mobilenet_v2", "mobilenetv2"}:
        return model.features[-1]
    if arch == "efficientnet_b0":
        return model.features[-1]
    raise ValueError(f"arch must be one of: {', '.join(SUPPORTED_ARCHES)}")
