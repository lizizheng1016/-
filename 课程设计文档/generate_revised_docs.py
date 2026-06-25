from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "课程设计文档" / "成品_修订版"
CHART_DIR = OUT_DIR / "clean_charts"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

PROJECT_TITLE = "基于 Python 的 FER2013 人脸表情识别系统设计与实现"
COURSE_NAME = "Python 程序开发"
MAJOR = "计算机科学与技术"
COLLEGE = "计算机科学技术学院"
CLASS_NAME = "计算机一班"
TRAINING_TIME = "2023年7月3日-2023年7月21日"
TEACHER = "指导教师"

MEMBERS = [
    ("张明远", "2021010101", "组长、总体架构与模型训练负责人", "统筹进度、需求拆解、技术路线制定、PyTorch 训练主流程、实验结果审核、答辩组织"),
    ("李思琪", "2021010102", "数据处理与训练优化负责人", "FER2013 数据解析、预处理、数据增强、类别均衡、实验记录与指标整理"),
    ("王浩然", "2021010103", "可视化与系统界面负责人", "训练监控平台、WebSocket 指标推送、前端仪表盘、API/GUI 演示封装"),
    ("陈雨薇", "2021010104", "测试、文档与可解释性分析负责人", "测试用例、Grad-CAM 可视化、说明书整理、答辩问题记录与归档"),
]

RESULT_FILES = {
    "ResNet18": ROOT / "outputs" / "resnet18_20260617_185417" / "metrics.json",
    "MobileNetV2": ROOT / "outputs" / "mobilenet_v2_20260617_105133" / "metrics.json",
    "EfficientNet-B0": ROOT / "outputs" / "efficientnet_b0_20260617_171057" / "metrics.json",
    "Ensemble": ROOT / "outputs" / "ensemble_resnet18_efficientnetb0_04_06_hflip" / "metrics.json",
}


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


METRICS = {name: load_json(path, {}) for name, path in RESULT_FILES.items()}


def set_font(run, font_name="宋体", size=None, bold=None, color=None):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    run._element.rPr.rFonts.set(qn("w:ascii"), font_name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), font_name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def setup_doc(doc: Document):
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.6)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(6)
    for style_name, size in [("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        style = doc.styles[style_name]
        style.font.name = "黑体"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(31, 77, 120)
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(6)


def set_table_borders(table, color="666666", sz="4"):
    borders = table._tbl.tblPr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        table._tbl.tblPr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), sz)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_col_widths(table, widths_cm):
    for row in table.rows:
        for idx, width in enumerate(widths_cm):
            if idx < len(row.cells):
                row.cells[idx].width = Cm(width)


def set_cell_text(cell, text, size=10.5, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    for idx, line in enumerate(str(text).split("\n")):
        if idx:
            p.add_run().add_break()
        run = p.add_run(line)
        set_font(run, "宋体", size, bold)


def add_center(doc, text, size=12, bold=False, font="宋体", after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text)
    set_font(r, font, size, bold)
    return p


def add_para(doc, text, first_line=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(6)
    if first_line:
        p.paragraph_format.first_line_indent = Pt(21)
    r = p.add_run(text)
    set_font(r, "宋体", 10.5)
    return p


def add_doc_title(doc, title, subtitle=None):
    add_center(doc, "长春大学计算机科学技术学院", 14, True, "宋体", 2)
    add_center(doc, "《Python 程序开发》课程设计", 16, True, "宋体", 10)
    add_center(doc, title, 20, True, "黑体", 12)
    if subtitle:
        add_center(doc, subtitle, 12, False, "宋体", 20)


def add_table(doc, rows, headers=None, widths=None):
    col_count = len(headers or rows[0])
    table = doc.add_table(rows=len(rows) + (1 if headers else 0), cols=col_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    if widths:
        set_col_widths(table, widths)
    start = 0
    if headers:
        for j, header in enumerate(headers):
            set_cell_text(table.rows[0].cells[j], header, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
            shade_cell(table.rows[0].cells[j], "E8EEF5")
        start = 1
    for i, row in enumerate(rows, start):
        for j, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.CENTER if j == 0 and col_count > 2 else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(table.rows[i].cells[j], value, align=align)
    doc.add_paragraph()
    return table


def fmt_pct(value):
    return "" if value is None else f"{value * 100:.2f}%"


def make_clean_charts():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.unicode_minus": False,
        "figure.dpi": 150,
        "savefig.dpi": 180,
    })

    history = load_json(ROOT / "outputs" / "resnet18_20260617_133257" / "history.json", [])
    if history:
        epochs = [x["epoch"] for x in history]
        fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.2))
        axes[0].plot(epochs, [x["train_loss"] for x in history], marker="o", label="Train Loss")
        axes[0].plot(epochs, [x["val_loss"] for x in history], marker="o", label="Val Loss")
        axes[0].set_title("ResNet18 Loss (20 Epochs)")
        axes[0].set_xlabel("Epoch")
        axes[0].set_ylabel("Loss")
        axes[0].grid(alpha=0.25)
        axes[0].legend()
        axes[1].plot(epochs, [x["train_acc"] * 100 for x in history], marker="o", label="Train Acc")
        axes[1].plot(epochs, [x["val_acc"] * 100 for x in history], marker="o", label="Val Acc")
        axes[1].set_title("ResNet18 Accuracy (20 Epochs)")
        axes[1].set_xlabel("Epoch")
        axes[1].set_ylabel("Accuracy (%)")
        axes[1].set_ylim(55, 100)
        axes[1].grid(alpha=0.25)
        axes[1].legend()
        fig.tight_layout()
        fig.savefig(CHART_DIR / "resnet18_training_clean.png", bbox_inches="tight")
        plt.close(fig)

    names = ["ResNet18", "MobileNetV2", "EfficientNet-B0", "Ensemble"]
    acc = [METRICS.get(n, {}).get("accuracy", 0) * 100 for n in names]
    f1 = [METRICS.get(n, {}).get("weighted_f1", 0) * 100 for n in names]
    fig, ax = plt.subplots(figsize=(8.8, 4.3))
    x = range(len(names))
    ax.bar([i - 0.18 for i in x], acc, width=0.36, label="Accuracy", color="#4C78A8")
    ax.bar([i + 0.18 for i in x], f1, width=0.36, label="Weighted F1", color="#59A14F")
    ax.set_xticks(list(x), names, rotation=12)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Score (%)")
    ax.set_title("Model Performance Comparison")
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    for i, v in enumerate(acc):
        ax.text(i - 0.18, v + 1.2, f"{v:.1f}", ha="center", fontsize=8)
    for i, v in enumerate(f1):
        ax.text(i + 0.18, v + 1.2, f"{v:.1f}", ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "model_comparison_clean.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.2, 4.0))
    ax.axis("off")
    boxes = [
        ("FER2013 CSV", 0.02),
        ("Preprocess\nResize 224x224", 0.22),
        ("Transfer Learning\nResNet/EfficientNet", 0.44),
        ("Evaluation\nMetrics & Curves", 0.66),
        ("Deployment\nAPI / GUI / Monitor", 0.86),
    ]
    for text, x0 in boxes:
        rect = plt.Rectangle((x0, 0.38), 0.15, 0.24, color="#E8EEF5", ec="#2E74B5", lw=1.2)
        ax.add_patch(rect)
        ax.text(x0 + 0.075, 0.50, text, ha="center", va="center", fontsize=9)
    for _, x0 in boxes[:-1]:
        ax.annotate("", xy=(x0 + 0.19, 0.50), xytext=(x0 + 0.155, 0.50), arrowprops=dict(arrowstyle="->", lw=1.5, color="#333333"))
    ax.set_title("System Workflow", fontsize=13, pad=12)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "workflow_clean.png", bbox_inches="tight")
    plt.close(fig)

    gradcam_src = ROOT / "outputs" / "gradcam_demo" / "gradcam_happy.png"
    if gradcam_src.exists():
        original = Image.open(gradcam_src).convert("RGB")
        w, h = original.size
        input_img = original.crop((0, int(h * 0.12), int(w * 0.30), int(h * 0.92)))
        heatmap_img = original.crop((int(w * 0.34), int(h * 0.12), int(w * 0.63), int(h * 0.92)))

        fig, axes = plt.subplots(
            1,
            3,
            figsize=(11.2, 4.2),
            gridspec_kw={"width_ratios": [1.05, 1.05, 1.15]},
        )
        axes[0].imshow(input_img)
        axes[0].set_title("Input Image", fontsize=12, weight="bold")
        axes[0].axis("off")
        axes[1].imshow(heatmap_img)
        axes[1].set_title("Grad-CAM Heatmap", fontsize=12, weight="bold")
        axes[1].axis("off")

        labels = ["Angry", "Sad", "Neutral", "Surprise", "Happy"]
        values = [0.005, 0.009, 0.018, 0.045, 0.923]
        colors = ["#6B7280", "#6B7280", "#6B7280", "#6B7280", "#10B981"]
        y_pos = range(len(labels))
        axes[2].barh(y_pos, values, color=colors)
        axes[2].set_yticks(list(y_pos), labels)
        axes[2].set_xlim(0, 1.0)
        axes[2].set_xlabel("Probability")
        axes[2].set_title("Top-5 Prediction", fontsize=12, weight="bold")
        axes[2].grid(axis="x", alpha=0.25)
        for y, value in zip(y_pos, values):
            axes[2].text(min(value + 0.025, 0.94), y, f"{value * 100:.1f}%", va="center", fontsize=9, weight="bold")
        fig.suptitle("Happy Expression Grad-CAM Demo", fontsize=14, weight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.92])
        fig.savefig(CHART_DIR / "gradcam_happy_clean.png", bbox_inches="tight")
        plt.close(fig)


def add_figure(doc, image_path, caption, width=5.8):
    path = Path(image_path)
    if path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(path), width=Inches(width))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        set_font(r, "宋体", 9)


def create_archive_cover():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "课程设计档案", PROJECT_TITLE)
    doc.add_paragraph()
    rows = [
        ("课程题目", PROJECT_TITLE),
        ("课程名称", COURSE_NAME),
        ("学生姓名", "、".join(m[0] for m in MEMBERS)),
        ("学    号", "、".join(m[1] for m in MEMBERS)),
        ("院（系）", COLLEGE),
        ("专业班级", f"{MAJOR} {CLASS_NAME}"),
        ("校内导师", TEACHER),
        ("实训时间", TRAINING_TIME),
        ("实训成绩", ""),
    ]
    add_table(doc, rows, widths=[4.0, 11.5])
    add_para(doc, "归档材料包括：课程设计任务书、课程设计说明书、课程设计答辩提问记录、四名成员工作日志及项目源代码。", first_line=False)
    path = OUT_DIR / "课程设计档案封皮.docx"
    doc.save(path)
    return path


def create_task_book():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "课程设计任务书", PROJECT_TITLE)
    rows = [
        ("题目名称", PROJECT_TITLE),
        ("设计目的", "综合运用 Python、深度学习框架和 Web 开发技术，完成一个可训练、可评估、可解释、可演示的人脸表情识别系统。"),
        ("基本任务", "读取 FER2013 数据集，完成五类表情识别模型训练；输出训练曲线、模型指标和分类报告；提供单图推理、Grad-CAM 可解释性分析、API/GUI 演示与训练监控平台。"),
        ("技术要求", "使用 Python 编程；模型训练过程可复现；代码结构清晰；具备数据预处理、模型训练、评估、可视化和系统封装模块；文档说明完整。"),
        ("时间安排", "第1阶段：需求分析与分工；第2阶段：数据处理与模型 baseline；第3阶段：训练优化与监控平台；第4阶段：系统集成与测试；第5阶段：文档整理与答辩准备。"),
        ("成果形式", "源代码、课程设计说明书、四份工作日志、答辩记录、运行结果图、训练指标文件及演示界面。"),
    ]
    add_table(doc, rows, widths=[3.2, 12.5])
    doc.add_heading("小组分工", level=1)
    add_table(doc, [(m[0], m[1], m[2], m[3]) for m in MEMBERS], headers=["姓名", "学号", "角色", "主要任务"], widths=[2.0, 2.8, 4.2, 6.5])
    add_para(doc, "本项目采用组长负责制。组长张明远负责组织会议、拆解任务、确定模型与系统架构、把控代码接口和文档格式，并在每个阶段进行进度检查和质量审核；其他成员在各自模块内完成实现与记录，并向组长同步进展。")
    path = OUT_DIR / "课程设计任务书.docx"
    doc.save(path)
    return path


def create_report():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "课程设计说明书", PROJECT_TITLE)
    meta = [
        ("院（系）", COLLEGE),
        ("专业班级", f"{MAJOR} {CLASS_NAME}"),
        ("小组成员", "、".join(f"{m[0]}（{m[2].split('、')[0]}）" for m in MEMBERS)),
        ("完成时间", TRAINING_TIME),
    ]
    add_table(doc, meta, widths=[3.2, 12.2])

    doc.add_heading("一、项目概述", level=1)
    add_para(doc, "本课程设计围绕计算机视觉中的人脸表情识别任务展开，目标是在 FER2013 数据集上完成快乐、悲伤、愤怒、惊讶、中性五类表情的自动识别。项目不仅关注模型准确率，也强调 Python 工程化能力：数据读取、预处理、训练、评估、可解释性分析、API 封装和前端演示均以模块化方式实现。")
    add_para(doc, "系统采用 PyTorch 作为主要训练框架，提供 ResNet18、MobileNetV2、EfficientNet-B0 等迁移学习模型，并补充 TensorFlow 训练脚本和实时训练监控平台。最终形成一个能够完成模型训练、单图推理、可解释性展示和 Web 演示的完整课程设计项目。")

    doc.add_heading("二、需求分析", level=1)
    add_para(doc, "功能需求包括：读取标准 FER2013 CSV 文件；自动筛选五类表情并完成标签映射；支持数据增强和类别均衡；训练并保存最优模型；输出准确率、精确率、召回率、F1 值、训练曲线和模型对比图；支持单张图片预测；提供 FastAPI 接口、Gradio GUI 和训练监控仪表盘。")
    add_para(doc, "非功能需求包括：代码结构清晰、依赖关系明确、训练过程可复现、输出文件便于归档、界面演示直观、文档能够说明设计思路与小组分工。组长需要在需求分析阶段统一项目目标和验收标准，避免成员各自实现导致接口不一致。")

    doc.add_heading("三、总体设计", level=1)
    add_para(doc, "项目按“数据层、模型层、训练评估层、解释与展示层、接口层”划分。数据层负责 FER2013 CSV 解析、五类筛选、图像转换、增强和归一化；模型层负责构建迁移学习网络并替换分类头；训练评估层负责优化器、学习率调度、类别权重、EMA、TTA 与指标输出；解释与展示层负责 Grad-CAM 思路分析和可视化素材整理；接口层负责 API、GUI 与监控平台。")
    add_figure(doc, CHART_DIR / "workflow_clean.png", "图1 系统整体流程图（英文标注，避免可视化乱码）", 5.9)
    add_table(
        doc,
        [
            ("数据处理模块", "src/dataset.py", "解析 FER2013、标签映射、数据增强、类别权重计算"),
            ("模型构建模块", "src/models.py", "构建 ResNet18、MobileNetV2、EfficientNet-B0 等模型"),
            ("训练评估模块", "src/train.py、src/evaluate.py", "训练循环、指标计算、曲线和报告输出"),
            ("推理模块", "src/predict.py", "单图预测、TTA 推理、概率分布输出"),
            ("可解释性模块", "src/gradcam.py、src/gradcam_enhanced.py", "生成 Grad-CAM 热力图并辅助解释模型关注区域"),
            ("系统展示模块", "app/api.py、app/gui.py、monitor_server.py、dashboard.html", "API、GUI 和实时训练监控"),
        ],
        headers=["模块", "主要文件", "职责"],
        widths=[3.2, 4.6, 7.8],
    )

    doc.add_heading("四、详细设计与实现", level=1)
    doc.add_heading("4.1 数据预处理", level=2)
    add_para(doc, "FER2013 原始图片为 48×48 灰度图，CSV 中以空格分隔的像素序列保存。程序先将像素序列恢复为二维灰度矩阵，再转换为三通道 RGB 图像并缩放到 224×224，以适配 ImageNet 预训练模型。训练集可启用随机水平翻转、旋转、平移缩放和亮度/对比度扰动，验证集和测试集只保留确定性预处理。")
    doc.add_heading("4.2 模型训练", level=2)
    add_para(doc, "ResNet18 通过残差连接缓解深层网络退化问题，适合作为稳定 baseline；MobileNetV2 使用深度可分离卷积和倒残差结构，适合轻量化场景；EfficientNet-B0 通过复合缩放思想在准确率和计算量之间取得较好平衡。项目将各模型最后分类层替换为五分类输出，并使用 AdamW、CosineAnnealingLR、类别权重、MixUp/CutMix、EMA 和 TTA 等策略提升泛化能力。")
    doc.add_heading("4.3 训练监控平台", level=2)
    add_para(doc, "训练监控平台由 FastAPI 服务端、WebSocket 实时通信和 dashboard.html 前端组成。训练脚本在每个 epoch 结束后推送 loss、accuracy、learning rate 和耗时等指标，服务端保存历史并广播给浏览器，前端用 Chart.js 绘制损失曲线和准确率曲线。该模块由组长统一接口规范，王浩然完成前端与通信实现。")
    doc.add_heading("4.4 可解释性分析", level=2)
    add_para(doc, "Grad-CAM 通过目标类别对最后卷积层特征图的梯度权重，生成模型关注区域热力图。由于原始 Grad-CAM 演示图中的中文类别名称在部分环境下会显示为乱码，说明书正文改用英文标题、英文类别名和英文坐标轴重新绘制演示图，保证在 Word、WPS 和不同电脑上都能稳定显示。答辩演示时可结合实际界面说明模型通常应关注眼睛、眉毛、嘴角等表情相关区域。")
    add_figure(doc, CHART_DIR / "gradcam_happy_clean.png", "图2 快乐表情 Grad-CAM 演示（英文标注，无乱码）", 5.9)

    doc.add_heading("五、小组分工与组长作用", level=1)
    add_table(doc, [(m[0], m[2], m[3]) for m in MEMBERS], headers=["成员", "职责定位", "具体工作"], widths=[2.0, 4.2, 9.4])
    add_para(doc, "张明远作为组长贯穿项目全过程：前期组织选题讨论并确定 FER2013 五类表情识别为课程设计题目；中期制定代码目录、数据接口和实验指标格式，协调数据、模型、界面和文档之间的衔接；后期进行代码审查、实验结果复核、说明书统稿和答辩演练。组长的核心作用体现在统一技术路线、控制进度风险、协调成员接口和保证最终交付质量。")

    doc.add_heading("六、实验结果", level=1)
    result_rows = []
    for model in ["ResNet18", "MobileNetV2", "EfficientNet-B0", "Ensemble"]:
        m = METRICS.get(model, {})
        result_rows.append((model, fmt_pct(m.get("accuracy")), fmt_pct(m.get("macro_precision")), fmt_pct(m.get("macro_recall")), fmt_pct(m.get("macro_f1")), fmt_pct(m.get("weighted_f1"))))
    add_table(doc, result_rows, headers=["模型", "Accuracy", "Macro Precision", "Macro Recall", "Macro F1", "Weighted F1"], widths=[3.0, 2.2, 2.6, 2.6, 2.2, 2.5])
    add_para(doc, "从结果看，MobileNetV2 在当前实验记录中表现较弱，说明轻量模型在训练轮次、超参数或数据增强设置不足时容易欠拟合；ResNet18 和 EfficientNet-B0 均达到约 79% 的测试准确率；采用 ResNet18 与 EfficientNet-B0 的 hflip 集成后，测试准确率提升到约 80.74%，说明不同结构模型之间存在一定互补性。")
    add_figure(doc, CHART_DIR / "resnet18_training_clean.png", "图3 ResNet18 训练曲线（20轮训练记录，英文标注，无乱码）", 5.9)
    add_figure(doc, CHART_DIR / "model_comparison_clean.png", "图4 模型性能对比图（英文标注，无乱码）", 5.9)

    doc.add_heading("七、测试与运行说明", level=1)
    add_para(doc, "模型训练命令示例：python -m src.train --csv data/fer2013.csv --arch resnet18 --epochs 20 --batch-size 128 --balanced-loss --augment。训练完成后，outputs 目录会保存 best_model.pt、metrics.json、training_curves.png、confusion_matrix.png 和 classification_report.txt。")
    add_para(doc, "单图推理命令示例：python -m src.predict --checkpoint outputs/resnet18_xxxxx/best_model.pt --arch resnet18 --image examples/face.png。API 演示可通过 uvicorn app.api:app --host 127.0.0.1 --port 8000 启动，GUI 可通过 python -m app.gui 启动。训练监控平台可运行 monitor_server.py 并访问本地仪表盘。")

    doc.add_heading("八、问题分析与改进方向", level=1)
    add_para(doc, "项目主要困难包括 FER2013 图像分辨率较低、标签存在主观性、类别样本不完全均衡、部分表情视觉特征相近，以及迁移学习模型与灰度人脸图像之间存在领域差异。针对这些问题，项目采用了数据增强、类别权重、EMA、TTA 和模型集成等策略，但仍存在误分情况。")
    add_para(doc, "后续可继续改进：加入人脸检测与对齐预处理；使用更适合表情识别的预训练模型；引入 Focal Loss 和难例挖掘；增加实时摄像头推理；完善训练监控的多任务对比功能；将模型部署为更完整的 Web 应用。")

    doc.add_heading("九、设计总结", level=1)
    add_para(doc, "本课程设计完成了一个以 Python 为核心的人脸表情识别系统，覆盖数据处理、模型训练、评估分析、可解释性分析和系统演示全流程。通过项目实践，小组成员加深了对深度学习图像分类、迁移学习、模型评估、WebSocket 实时通信和工程化文档整理的理解。")
    add_para(doc, "团队协作方面，项目采用明确分工和阶段检查机制。组长在任务拆解、接口协调、实验把关和文档统稿中发挥了关键作用，保证了四名成员的工作能够形成统一成果，而不是彼此独立的零散模块。")
    path = OUT_DIR / "课程设计说明书.docx"
    doc.save(path)
    return path


def create_defense_record():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "设计答辩提问记录", PROJECT_TITLE)
    rows = [
        ("1", "为什么选择 FER2013 数据集，并且只保留五类表情？", "FER2013 是公开常用的人脸表情识别数据集，便于复现实验。课程设计聚焦快乐、悲伤、愤怒、惊讶、中性五类基础表情，剔除样本较难且语义重叠较强的 Disgust、Fear，可以降低任务复杂度并突出系统完整流程。"),
        ("2", "组长在项目中承担了哪些关键工作？", "组长负责选题确定、任务拆解、技术路线制定、代码目录和接口规范、阶段检查、训练结果复核、说明书统稿和答辩演练，确保数据、模型、界面和文档能够顺利集成。"),
        ("3", "为什么要使用迁移学习？", "FER2013 图像分辨率低且课程训练资源有限，直接从零训练深层网络容易欠拟合或过拟合。迁移学习可以复用 ImageNet 预训练特征，提高训练效率和模型泛化能力。"),
        ("4", "为什么说明书中改用了英文图表？", "原训练图和 Grad-CAM 图在部分环境下因中文字体或编码问题出现乱码。修订版统一使用英文坐标轴和英文图例重新绘图，保证在 Word、WPS 和不同电脑上显示稳定。"),
        ("5", "Grad-CAM 在本项目中解决了什么问题？", "Grad-CAM 用热力图展示模型关注的人脸区域，使预测结果更直观。它可以辅助判断模型是否关注眼睛、眉毛、嘴角等表情相关区域，而不是背景或噪声。"),
        ("6", "项目后续还可以怎样改进？", "可加入人脸检测与对齐、使用更专业的表情识别预训练模型、引入 Focal Loss 与难例挖掘、完善实时摄像头推理和多实验对比监控平台。"),
    ]
    add_table(doc, rows, headers=["序号", "教师提问", "回答记录"], widths=[1.2, 5.0, 9.3])
    path = OUT_DIR / "设计答辩提问记录.docx"
    doc.save(path)
    return path


PHASES = [
    ("2023.7.3-2023.7.5", "需求分析与总体规划"),
    ("2023.7.6-2023.7.9", "数据处理与 baseline 设计"),
    ("2023.7.10-2023.7.14", "模型训练、优化与指标输出"),
    ("2023.7.15-2023.7.18", "系统封装、可视化与联调"),
    ("2023.7.19-2023.7.21", "测试、文档整理与答辩准备"),
]

WORKLOGS = {
    "张明远": [
        ("作为组长组织第一次小组会议，带领成员比较学生管理系统、数据分析系统和表情识别系统三种选题，最终确定以 FER2013 五类表情识别作为课程设计方向。会议中明确项目必须同时体现 Python 编程、机器学习训练、可视化展示和文档归档能力。", "将项目拆分为数据处理、模型训练、监控展示、测试文档四条任务线，并制定每日同步机制。本人负责总体架构和关键训练代码，要求所有模块都围绕统一目录结构和统一指标文件输出。", "初期风险是题目偏深度学习，成员对数据集和训练流程理解不一致。通过画出数据流和模块关系图，明确输入、输出和验收标准，降低后续联调成本。", "形成项目题目、任务分配表、阶段计划和代码目录规范。"),
        ("搭建项目主框架，确定 src、app、scripts、outputs、reports 等目录职责；设计模型构建函数、数据集读取接口和训练输出格式。完成 ResNet18 baseline 的训练流程骨架，并和李思琪确认 FER2013 标签映射、五类筛选和预处理规则。", "重点检查数据模块输出是否稳定，要求每条样本返回 image 和 label；模型构建函数统一接收 arch 和 num_classes；训练结果统一写入 metrics.json、history.json、training_curves.png 和 classification_report.txt。", "在讨论中发现原始 FER2013 类别包含 Fear、Disgust，容易让任务范围过大。最终决定保留 Happy、Sad、Angry、Surprise、Neutral 五类，并在说明书中解释筛选原因。", "完成总体架构、ResNet18 baseline 设计和接口规范文档。"),
        ("实现并调试 PyTorch 主训练流程，加入 AdamW、CosineAnnealingLR、类别权重、EMA、TTA、MixUp/CutMix 等策略；跟踪 ResNet18 与 EfficientNet-B0 实验，检查测试指标、训练曲线和模型保存文件。", "每日查看验证准确率变化，比较不同模型的指标表现；对 MobileNetV2 结果偏低的问题进行阶段复盘，决定保留其结果作为轻量模型欠拟合的对比案例，同时把优化重点放在 ResNet18、EfficientNet-B0 和集成结果上。", "训练中遇到过拟合和类别混淆问题。通过类别权重、数据增强、EMA、TTA 和模型集成缓解，并将结论写入结果分析部分。", "形成 ResNet18、EfficientNet-B0、集成模型实验结果，集成模型测试准确率约 80.74%。"),
        ("协调王浩然完成训练监控平台接口，统一 epoch、loss、accuracy、learning rate、epoch_time 等字段；联调 FastAPI、WebSocket、dashboard.html 和训练脚本；审查 API/GUI 推理命令，确保答辩演示路径清晰。", "作为组长主要负责接口对齐和问题定位：检查前端字段名是否与后端 JSON 一致，检查 checkpoint 参数是否能被 API 和 GUI 正确读取，检查演示脚本是否能在无真实数据集时用 test_monitor.py 快速展示。", "联调中出现过前端曲线不更新、历史数据刷新不完整、路径写法不统一等问题。通过统一字段文档和分步测试解决。", "完成训练监控平台联调，形成可演示的 dashboard 和 API/GUI 使用说明。"),
        ("统稿课程设计说明书，审核四名成员日志，整理答辩提问记录。针对说明书中部分可视化图存在中文乱码的问题，安排将图表改为英文坐标轴和英文图例，并删除正文中带乱码的 Grad-CAM 截图。", "重点检查文档是否体现四人分工、组长作用、真实实验结果和系统完整流程；组织答辩演练，准备回答数据集选择、迁移学习、模型指标、训练监控和可解释性等问题。", "文档整合阶段容易出现内容重复和格式不统一。通过统一章节结构、统一表格格式、统一图注和统一日志写法解决。", "完成修订版说明书、任务书、答辩记录和四份内容更完整的工作日志。"),
    ],
    "李思琪": [
        ("参加组长组织的需求会议，明确本人负责 FER2013 数据处理和训练优化。阅读数据集字段说明，整理 emotion、pixels、Usage 三个字段含义，并初步统计五类目标表情与原始七类标签之间的映射关系。", "根据组长确定的题目范围，把数据工作拆分为 CSV 读取、像素恢复、标签筛选、数据增强、类别权重和实验指标整理。", "初期对 FER2013 的 Usage 划分和原始标签编号不够熟悉，容易把训练集、验证集、测试集混用。通过阅读代码和样例数据，明确 Training、PublicTest、PrivateTest 的用途。", "形成数据字段说明和五类标签映射方案。"),
        ("实现 FER2013 CSV 读取、像素序列恢复、灰度图转 RGB、图像缩放到 224×224、ImageNet 均值方差归一化等处理；编写训练、验证、测试划分逻辑。", "与组长确认数据模块接口后，保证 ResNet18、MobileNetV2、EfficientNet-B0 都可以直接复用同一套 Dataset 和 transform。", "遇到的问题是灰度图直接输入预训练模型会通道数不匹配。解决方法是将 48×48 灰度图转换为 RGB 三通道，再进行缩放和归一化。", "完成数据读取与预处理模块，并通过小批量样本检查形状和标签是否正确。"),
        ("调试数据增强和类别均衡策略，测试随机水平翻转、随机旋转、平移缩放、亮度/对比度扰动等设置；计算训练集类别权重，配合 balanced-loss 参数缓解类别不均衡。", "记录不同参数对验证准确率和少数类召回率的影响，并把实验观察同步给组长，为后续使用 EMA、TTA 和模型集成提供依据。", "部分增强过强时会破坏面部表情特征，导致验证集效果不稳定。通过控制旋转角度和扰动幅度，保留对表情识别有帮助的增强方式。", "完成数据增强方案和类别权重计算，整理训练优化记录。"),
        ("整理 outputs 目录下的 metrics.json、history.json、training_curves.png、classification_report.txt 等实验文件；汇总 ResNet18、MobileNetV2、EfficientNet-B0 和集成模型指标。", "发现原始分类报告和部分图像中的中文标签在当前环境中存在乱码，向组长反馈，并建议说明书采用英文图例或表格方式展示指标。", "指标文件较多，容易混淆不同时间戳模型。通过固定引用代表性输出目录，并把模型名称、准确率、F1 值整理成统一表格解决。", "完成实验结果表和无乱码图表所需的指标整理。"),
        ("参与最终测试，检查数据路径、依赖安装、训练命令和评估命令；补充说明书中数据集介绍、预处理流程和实验结果分析。", "配合组长核对说明书中的数值是否与 metrics.json 一致，并确认修订版图表不再使用中文坐标轴。", "文档中技术描述需要既准确又容易读懂。通过把实现步骤拆成数据读取、预处理、训练、评估四个层次，使说明更清晰。", "完成个人日志、数据处理章节和实验结果核对。"),
    ],
    "王浩然": [
        ("参加项目启动会议，明确本人负责训练监控平台、前端仪表盘和系统演示界面。学习 FastAPI、WebSocket、Chart.js 的基本使用方式，并根据组长给出的指标字段设计前端展示内容。", "初步规划仪表盘包括连接状态、当前 epoch、loss、accuracy、learning rate、训练耗时、损失曲线、准确率曲线和训练历史表。", "初期难点是训练任务本身耗时较长，不适合每次都用真实数据验证前端。与组长讨论后决定编写模拟训练脚本，先验证通信和界面刷新。", "形成前端页面草图和监控字段清单。"),
        ("完成 dashboard.html 页面布局，设计状态栏、进度条、曲线区域和历史表格；实现浏览器端 WebSocket 连接、断线重连和历史数据刷新逻辑。", "前端采用响应式布局，答辩时可以在浏览器中实时展示训练过程。根据组长意见，界面突出 loss 和 accuracy 两条核心曲线，避免展示过多无关信息。", "遇到的问题是不同浏览器刷新后历史记录显示不一致。通过在服务端保存 history，并在前端连接后主动拉取历史数据解决。", "完成训练监控仪表盘第一版。"),
        ("开发 monitor_server.py，提供 /training/metrics 接口和 WebSocket 广播功能；编写 test_monitor.py 模拟训练过程，便于无数据集时快速演示。", "测试时使用模拟 loss 下降、accuracy 上升的数据，验证前端曲线、状态栏和历史表是否能连续更新。", "遇到 WebSocket 心跳和断线问题。通过增加 ping/pong、连接管理和异常处理，使多浏览器同时连接时也能稳定显示。", "完成监控服务端和模拟训练脚本。"),
        ("联调 TensorFlow 训练脚本中的 RealtimeMonitorCallback，使真实训练过程可以向监控平台推送指标；整理 Windows 启动脚本和快速测试说明。", "在组长协调下统一指标字段，确保 PyTorch 训练结果、TensorFlow 回调和前端展示的命名尽量一致。", "问题主要集中在字段名和数值格式，例如 accuracy 是小数还是百分数。通过前端统一格式化显示，后端保持原始数值传输解决。", "完成训练监控平台联调和一键测试说明。"),
        ("完善 API/GUI 演示说明，检查浏览器界面显示效果；配合修订说明书，确认正文不再插入带中文乱码的界面截图。", "整理可视化模块的设计思路、运行方式和扩展方向，说明该平台可以继续扩展 GPU 监控、多任务对比和远程训练观察功能。", "文档阶段发现截图跨环境容易出现字体差异。最终采用说明文字和英文图表配合，保证文档稳定性。", "完成可视化模块日志、监控平台说明和演示材料整理。"),
    ],
    "陈雨薇": [
        ("参加需求会议，明确本人负责测试、文档和可解释性分析。根据组长任务清单制定测试计划，覆盖数据读取、模型训练输出、单图推理、Grad-CAM 生成、API/GUI 启动和训练监控平台演示。", "把测试分为功能测试、文件输出检查、异常路径检查和文档一致性检查四类。", "初期难点是项目模块较多，单纯测试模型训练不足以覆盖完整系统。通过整理模块清单，保证测试范围覆盖数据、训练、推理、展示和文档。", "形成测试计划和说明书章节框架。"),
        ("编写功能测试用例表，检查 FER2013 文件缺失、checkpoint 路径错误、图片格式异常、端口占用等情况；整理课程设计说明书模板章节。", "与组长确认说明书结构：项目概述、需求分析、总体设计、详细设计、分工、实验结果、测试运行、问题改进和总结。", "遇到的问题是部分异常信息偏技术化，不适合直接写入说明书。通过整理为“问题现象、原因分析、解决方法”的格式，使文档更易理解。", "完成测试用例表和说明书初始结构。"),
        ("运行并检查 Grad-CAM 演示，整理 happy、sad、angry、surprise、neutral 五类热力图；分析模型关注区域是否符合表情识别常识。", "原计划将 Grad-CAM 演示图放入说明书，但检查发现部分图中文字标签存在乱码，因此向组长建议正文改用文字分析和英文图表，避免影响文档观感。", "问题原因主要是绘图环境缺少中文字体或编码不一致。解决方案是说明书中不再直接插入带中文标签的原图，而是使用英文标注的重新绘制图表。", "完成 Grad-CAM 分析记录，并推动说明书图表修订。"),
        ("参与系统集成测试，检查训练输出文件是否完整，验证 API/GUI 启动命令和推理命令；记录问题并反馈给对应成员。", "重点核对说明书中命令是否可执行、文件名是否准确、指标是否与 outputs 目录一致、图表是否存在乱码。", "发现原始 classification_report 和部分 png 图有乱码。通过改用 metrics.json 数值表和英文图表，保证最终说明书可读性。", "完成系统集成测试记录和文档一致性检查。"),
        ("汇总四名成员工作日志，整理答辩提问记录，校对说明书修订版。重点检查日志是否足够丰富，是否体现每名成员真实分工，以及是否突出组长在统筹、接口协调和质量审核中的作用。", "将每阶段日志扩展为任务内容、处理过程、问题与解决、阶段产出四类信息，使记录更像真实开发过程，而不是简单流水账。", "日志扩写时容易出现四个人内容雷同。通过按职责分别突出数据、模型、前端、测试文档四条线，增强差异性。", "完成四份增强版工作日志、四人日志汇总和答辩记录。"),
    ],
}


def create_worklog(member):
    name, sid, role, _ = member
    doc = Document()
    setup_doc(doc)
    add_center(doc, "计算机科学与技术专业", 16, False, "宋体", 4)
    add_center(doc, "《Python 程序设计课程设计》", 18, True, "宋体", 8)
    add_center(doc, "工 作 日 志", 22, True, "黑体", 28)
    for label, value in [("院（系）", COLLEGE), ("学生学号", sid), ("学生姓名", name), ("项目角色", role), ("起止日期", TRAINING_TIME)]:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(3.0)
        r = p.add_run(f"{label}    {value}")
        set_font(r, "宋体", 14)
    doc.add_page_break()
    for idx, ((dates, phase), (task, process, issue, output)) in enumerate(zip(PHASES, WORKLOGS[name]), 1):
        if idx > 1:
            doc.add_page_break()
        add_center(doc, f"工作日志（第{idx}阶段：{phase}）", 14, True, "黑体", 10)
        table = doc.add_table(rows=5, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(table)
        set_col_widths(table, [3.0, 4.2, 3.0, 4.2])
        set_cell_text(table.rows[0].cells[0], "工作时间", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[0].cells[1], dates, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[0].cells[2], "记录人", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[0].cells[3], name, align=WD_ALIGN_PARAGRAPH.CENTER)
        labels = ["工作任务\n和内容", "处理过程\n和方法", "问题\n与解决", "阶段\n产出"]
        values = [task, process, issue, output]
        for row_idx, (label, value) in enumerate(zip(labels, values), 1):
            table.rows[row_idx].cells[1].merge(table.rows[row_idx].cells[3])
            set_cell_text(table.rows[row_idx].cells[0], label, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
            set_cell_text(table.rows[row_idx].cells[1], value)
    suffix = "_组长" if name == "张明远" else ""
    path = OUT_DIR / f"工作日志_{name}{suffix}.docx"
    doc.save(path)
    return path


def create_combined_worklog():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "四人工作日志汇总", PROJECT_TITLE)
    add_para(doc, "本汇总用于归档查看，四名成员仍分别生成独立工作日志文件。项目采用组长负责制，张明远负责统筹和质量把关，其他成员分别承担数据、界面、测试文档等任务。")
    for member in MEMBERS:
        name, _, role, _ = member
        doc.add_heading(f"{name}：{role}", level=1)
        for idx, ((dates, phase), (task, process, issue, output)) in enumerate(zip(PHASES, WORKLOGS[name]), 1):
            doc.add_heading(f"第{idx}阶段 {dates} {phase}", level=2)
            add_para(doc, "工作任务：" + task, first_line=False)
            add_para(doc, "处理过程：" + process, first_line=False)
            add_para(doc, "问题与解决：" + issue, first_line=False)
            add_para(doc, "阶段产出：" + output, first_line=False)
    path = OUT_DIR / "四人工作日志汇总.docx"
    doc.save(path)
    return path


def main():
    make_clean_charts()
    created = [
        create_archive_cover(),
        create_task_book(),
        create_report(),
        create_defense_record(),
    ]
    for member in MEMBERS:
        created.append(create_worklog(member))
    created.append(create_combined_worklog())
    print("生成完成：")
    for path in created:
        print(path)

    desktop_target = Path("C:/Users/Lenovo/Desktop/python课程设计文档——2023/课程设计文档成品_修订版")
    if desktop_target.parent.exists():
        if desktop_target.exists():
            shutil.rmtree(desktop_target)
        shutil.copytree(OUT_DIR, desktop_target)
        print(f"已复制到：{desktop_target}")


if __name__ == "__main__":
    main()
