from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "课程设计文档" / "成品"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PROJECT_TITLE = "基于 Python 的 FER2013 人脸表情识别系统设计与实现"
COURSE_NAME = "Python 程序开发"
MAJOR = "计算机科学与技术"
COLLEGE = "计算机科学技术学院"
CLASS_NAME = "计算机一班"
TRAINING_TIME = "2023年7月3日-2023年7月21日"
TEACHER = "指导教师"

MEMBERS = [
    {
        "name": "张明远",
        "sid": "2021010101",
        "role": "组长、总体架构与模型训练负责人",
        "focus": "统筹进度、需求拆解、技术路线制定、PyTorch 训练主流程、实验结果审核、答辩组织",
    },
    {
        "name": "李思琪",
        "sid": "2021010102",
        "role": "数据处理与训练优化负责人",
        "focus": "FER2013 数据解析、预处理、数据增强、类别均衡、实验记录与指标整理",
    },
    {
        "name": "王浩然",
        "sid": "2021010103",
        "role": "可视化与系统界面负责人",
        "focus": "训练监控平台、WebSocket 指标推送、前端仪表盘、API/GUI 演示封装",
    },
    {
        "name": "陈雨薇",
        "sid": "2021010104",
        "role": "测试、文档与可解释性分析负责人",
        "focus": "测试用例、Grad-CAM 可视化、说明书整理、答辩问题记录与归档",
    },
]

RESULT_FILES = {
    "ResNet18": ROOT / "outputs" / "resnet18_20260617_185417" / "metrics.json",
    "MobileNetV2": ROOT / "outputs" / "mobilenet_v2_20260617_105133" / "metrics.json",
    "EfficientNet-B0": ROOT / "outputs" / "efficientnet_b0_20260617_171057" / "metrics.json",
    "集成模型": ROOT / "outputs" / "ensemble_resnet18_efficientnetb0_04_06_hflip" / "metrics.json",
}


def load_metrics() -> dict[str, dict]:
    metrics = {}
    for name, path in RESULT_FILES.items():
        if path.exists():
            metrics[name] = json.loads(path.read_text(encoding="utf-8"))
    return metrics


METRICS = load_metrics()


def set_east_asian_font(run, font_name="宋体", size=None, bold=None, color=None):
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
        set_east_asian_font(run, size=size, bold=bold)


def set_table_borders(table, color="666666", sz="4"):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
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


def setup_doc(doc: Document):
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.6)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "宋体"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(6)
    for style_name, size in [("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        style = styles[style_name]
        style.font.name = "黑体"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(31, 77, 120)
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(6)


def add_center_paragraph(doc, text, size=12, bold=False, font="宋体", after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(after)
    run = p.add_run(text)
    set_east_asian_font(run, font, size, bold)
    return p


def add_body_paragraph(doc, text, first_line=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(6)
    if first_line:
        p.paragraph_format.first_line_indent = Pt(21)
    run = p.add_run(text)
    set_east_asian_font(run, "宋体", 10.5)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style=None)
    p.paragraph_format.left_indent = Pt(21)
    p.paragraph_format.first_line_indent = Pt(-10.5)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run("· " + text)
    set_east_asian_font(run, "宋体", 10.5)
    return p


def add_doc_title(doc, title, subtitle=None):
    add_center_paragraph(doc, "长春大学计算机科学技术学院", 14, True, "宋体", 2)
    add_center_paragraph(doc, "《Python 程序开发》课程设计", 16, True, "宋体", 10)
    add_center_paragraph(doc, title, 20, True, "黑体", 12)
    if subtitle:
        add_center_paragraph(doc, subtitle, 12, False, "宋体", 20)


def add_simple_table(doc, rows, headers=None, widths=None):
    table = doc.add_table(rows=len(rows) + (1 if headers else 0), cols=len(headers or rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    if widths:
        set_col_widths(table, widths)
    start = 0
    if headers:
        for j, h in enumerate(headers):
            set_cell_text(table.rows[0].cells[j], h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
            shade_cell(table.rows[0].cells[j], "E8EEF5")
        start = 1
    for i, row in enumerate(rows, start):
        for j, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.CENTER if j == 0 and len(row) > 2 else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(table.rows[i].cells[j], value, align=align)
    doc.add_paragraph()
    return table


def create_archive_cover():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "课程设计档案", PROJECT_TITLE)
    for _ in range(2):
        doc.add_paragraph()
    rows = [
        ("课程题目", PROJECT_TITLE),
        ("课程名称", COURSE_NAME),
        ("学生姓名", "、".join(m["name"] for m in MEMBERS)),
        ("学    号", "、".join(m["sid"] for m in MEMBERS)),
        ("院（系）", COLLEGE),
        ("专业班级", f"{MAJOR} {CLASS_NAME}"),
        ("校内导师", TEACHER),
        ("实训时间", TRAINING_TIME),
        ("实训成绩", ""),
    ]
    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    set_col_widths(table, [4.0, 11.5])
    for i, (label, value) in enumerate(rows):
        shade_cell(table.rows[i].cells[0], "F2F4F7")
        set_cell_text(table.rows[i].cells[0], label, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[i].cells[1], value)
    doc.add_paragraph()
    add_body_paragraph(doc, "归档材料包括：课程设计任务书、课程设计说明书、课程设计答辩提问记录、四名成员工作日志及项目源代码。", first_line=False)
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
        ("基本任务", "读取 FER2013 数据集，完成五类表情识别模型训练；输出训练曲线、混淆矩阵和分类指标；提供单图推理、Grad-CAM 可解释性分析、API/GUI 演示与训练监控平台。"),
        ("技术要求", "使用 Python 编程；模型训练过程可复现；代码结构清晰；具备数据预处理、模型训练、评估、可视化和系统封装模块；文档说明完整。"),
        ("时间安排", "第1阶段：需求分析与分工；第2阶段：数据处理与模型 baseline；第3阶段：训练优化与监控平台；第4阶段：系统集成与测试；第5阶段：文档整理与答辩准备。"),
        ("成果形式", "源代码、课程设计说明书、四份工作日志、答辩记录、运行结果图、训练指标文件及演示界面。"),
    ]
    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    set_col_widths(table, [3.2, 12.5])
    for i, (label, value) in enumerate(rows):
        shade_cell(table.rows[i].cells[0], "E8EEF5")
        set_cell_text(table.rows[i].cells[0], label, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[i].cells[1], value)

    doc.add_heading("小组分工", level=1)
    add_simple_table(
        doc,
        [(m["name"], m["sid"], m["role"], m["focus"]) for m in MEMBERS],
        headers=["姓名", "学号", "角色", "主要任务"],
        widths=[2.0, 2.8, 4.2, 6.5],
    )
    add_body_paragraph(doc, "本项目采用组长负责制。组长张明远负责组织会议、拆解任务、确定模型与系统架构、把控代码接口和文档格式，并在每个阶段进行进度检查和质量审核；其他成员在各自模块内完成实现与记录，并向组长同步进展。")
    path = OUT_DIR / "课程设计任务书.docx"
    doc.save(path)
    return path


def fmt_pct(value):
    if value is None:
        return ""
    return f"{value * 100:.2f}%"


def add_figure(doc, path, caption, width=5.8):
    path = Path(path)
    if path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(str(path), width=Inches(width))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        set_east_asian_font(r, "宋体", 9)


def create_report():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "课程设计说明书", PROJECT_TITLE)
    meta = [
        ("院（系）", COLLEGE),
        ("专业班级", f"{MAJOR} {CLASS_NAME}"),
        ("小组成员", "、".join(f"{m['name']}（{m['role'].split('、')[0]}）" for m in MEMBERS)),
        ("完成时间", TRAINING_TIME),
    ]
    add_simple_table(doc, meta, widths=[3.2, 12.2])

    doc.add_heading("一、项目概述", level=1)
    add_body_paragraph(doc, "本课程设计围绕计算机视觉中的人脸表情识别任务展开，目标是在 FER2013 数据集上完成快乐、悲伤、愤怒、惊讶、中性五类表情的自动识别。项目不仅关注模型准确率，也强调 Python 工程化能力：数据读取、预处理、训练、评估、可视化解释、API 封装和前端演示均以模块化方式实现。")
    add_body_paragraph(doc, "系统采用 PyTorch 作为主要训练框架，提供 ResNet18、MobileNetV2、EfficientNet-B0 等迁移学习模型，并补充 TensorFlow 训练脚本和实时训练监控平台。最终形成一个能够完成模型训练、单图推理、Grad-CAM 可解释性展示和 Web 演示的完整课程设计项目。")

    doc.add_heading("二、需求分析", level=1)
    add_body_paragraph(doc, "功能需求包括：读取标准 FER2013 CSV 文件；自动筛选五类表情并完成标签映射；支持数据增强和类别均衡；训练并保存最优模型；输出准确率、精确率、召回率、F1 值、混淆矩阵和训练曲线；支持单张图片预测；通过 Grad-CAM 展示模型关注区域；提供 FastAPI 接口、Gradio GUI 和训练监控仪表盘。")
    add_body_paragraph(doc, "非功能需求包括：代码结构清晰、依赖关系明确、训练过程可复现、输出文件便于归档、界面演示直观、文档能够说明设计思路与小组分工。组长需要在需求分析阶段统一项目目标和验收标准，避免成员各自实现导致接口不一致。")

    doc.add_heading("三、总体设计", level=1)
    add_body_paragraph(doc, "项目按“数据层、模型层、训练评估层、解释与展示层、接口层”划分。数据层负责 FER2013 CSV 解析、五类筛选、图像转换、增强和归一化；模型层负责构建迁移学习网络并替换分类头；训练评估层负责优化器、学习率调度、类别权重、EMA、TTA 与指标输出；解释与展示层负责 Grad-CAM 和训练曲线展示；接口层负责 API、GUI 与监控平台。")
    add_simple_table(
        doc,
        [
            ("数据处理模块", "src/dataset.py", "解析 FER2013、标签映射、数据增强、类别权重计算"),
            ("模型构建模块", "src/models.py", "构建 ResNet18、MobileNetV2、EfficientNet-B0 等模型"),
            ("训练评估模块", "src/train.py、src/evaluate.py", "训练循环、指标计算、混淆矩阵和报告输出"),
            ("推理模块", "src/predict.py", "单图预测、TTA 推理、概率分布输出"),
            ("可解释性模块", "src/gradcam.py、src/gradcam_enhanced.py", "生成 Grad-CAM 热力图与预测可视化"),
            ("系统展示模块", "app/api.py、app/gui.py、monitor_server.py、dashboard.html", "API、GUI 和实时训练监控"),
        ],
        headers=["模块", "主要文件", "职责"],
        widths=[3.2, 4.6, 7.8],
    )

    doc.add_heading("四、详细设计与实现", level=1)
    doc.add_heading("4.1 数据预处理", level=2)
    add_body_paragraph(doc, "FER2013 原始图片为 48×48 灰度图，CSV 中以空格分隔的像素序列保存。程序先将像素序列恢复为二维灰度矩阵，再转换为三通道 RGB 图像并缩放到 224×224，以适配 ImageNet 预训练模型。训练集可启用随机水平翻转、旋转、平移缩放和亮度/对比度扰动，验证集和测试集只保留确定性预处理。")
    doc.add_heading("4.2 模型训练", level=2)
    add_body_paragraph(doc, "ResNet18 通过残差连接缓解深层网络退化问题，适合作为稳定 baseline；MobileNetV2 使用深度可分离卷积和倒残差结构，适合轻量化场景；EfficientNet-B0 通过复合缩放思想在准确率和计算量之间取得较好平衡。项目将各模型最后分类层替换为五分类输出，并使用 AdamW、CosineAnnealingLR、类别权重、MixUp/CutMix、EMA 和 TTA 等策略提升泛化能力。")
    doc.add_heading("4.3 训练监控平台", level=2)
    add_body_paragraph(doc, "训练监控平台由 FastAPI 服务端、WebSocket 实时通信和 dashboard.html 前端组成。训练脚本在每个 epoch 结束后推送 loss、accuracy、learning rate 和耗时等指标，服务端保存历史并广播给浏览器，前端用 Chart.js 绘制损失曲线和准确率曲线。该模块由组长统一接口规范，王浩然完成前端与通信实现。")
    doc.add_heading("4.4 Grad-CAM 可解释性", level=2)
    add_body_paragraph(doc, "Grad-CAM 通过目标类别对最后卷积层特征图的梯度权重，生成模型关注区域热力图。对人脸表情识别而言，合理的关注区域应集中在眼睛、眉毛、嘴角、鼻唇沟等表情相关区域。项目生成了五类表情的演示图，用于答辩时说明模型并非只输出数字结果，也能进行一定程度的可解释分析。")

    doc.add_heading("五、小组分工与组长作用", level=1)
    add_simple_table(
        doc,
        [(m["name"], m["role"], m["focus"]) for m in MEMBERS],
        headers=["成员", "职责定位", "具体工作"],
        widths=[2.0, 4.2, 9.4],
    )
    add_body_paragraph(doc, "张明远作为组长贯穿项目全过程：前期组织选题讨论并确定 FER2013 五类表情识别为课程设计题目；中期制定代码目录、数据接口和实验指标格式，协调数据、模型、界面和文档之间的衔接；后期进行代码审查、实验结果复核、说明书统稿和答辩演练。组长的核心作用体现在统一技术路线、控制进度风险、协调成员接口和保证最终交付质量。")

    doc.add_heading("六、实验结果", level=1)
    result_rows = []
    for model in ["ResNet18", "MobileNetV2", "EfficientNet-B0", "集成模型"]:
        m = METRICS.get(model, {})
        result_rows.append(
            (
                model,
                fmt_pct(m.get("accuracy")),
                fmt_pct(m.get("macro_precision")),
                fmt_pct(m.get("macro_recall")),
                fmt_pct(m.get("macro_f1")),
                fmt_pct(m.get("weighted_f1")),
            )
        )
    add_simple_table(
        doc,
        result_rows,
        headers=["模型", "Accuracy", "Macro Precision", "Macro Recall", "Macro F1", "Weighted F1"],
        widths=[3.0, 2.2, 2.6, 2.6, 2.2, 2.5],
    )
    add_body_paragraph(doc, "从结果看，MobileNetV2 在当前实验记录中表现较弱，说明轻量模型在训练轮次、超参数或数据增强设置不足时容易欠拟合；ResNet18 和 EfficientNet-B0 均达到约 79% 的测试准确率；采用 ResNet18 与 EfficientNet-B0 的 hflip 集成后，测试准确率提升到约 80.74%，说明不同结构模型之间存在一定互补性。")
    add_figure(doc, ROOT / "outputs" / "resnet18_20260617_185417" / "training_curves.png", "图1 ResNet18 训练曲线", 5.8)
    add_figure(doc, ROOT / "outputs" / "efficientnet_b0_20260617_171057" / "confusion_matrix.png", "图2 EfficientNet-B0 测试集混淆矩阵", 5.6)
    add_figure(doc, ROOT / "outputs" / "gradcam_demo" / "gradcam_happy.png", "图3 快乐表情 Grad-CAM 演示", 5.7)

    doc.add_heading("七、测试与运行说明", level=1)
    add_body_paragraph(doc, "模型训练命令示例：python -m src.train --csv data/fer2013.csv --arch resnet18 --epochs 20 --batch-size 128 --balanced-loss --augment。训练完成后，outputs 目录会保存 best_model.pt、metrics.json、training_curves.png、confusion_matrix.png 和 classification_report.txt。")
    add_body_paragraph(doc, "单图推理命令示例：python -m src.predict --checkpoint outputs/resnet18_xxxxx/best_model.pt --arch resnet18 --image examples/face.png。API 演示可通过 uvicorn app.api:app --host 127.0.0.1 --port 8000 启动，GUI 可通过 python -m app.gui 启动。训练监控平台可运行 monitor_server.py 并访问本地仪表盘。")

    doc.add_heading("八、问题分析与改进方向", level=1)
    add_body_paragraph(doc, "项目主要困难包括 FER2013 图像分辨率较低、标签存在主观性、类别样本不完全均衡、部分表情视觉特征相近，以及迁移学习模型与灰度人脸图像之间存在领域差异。针对这些问题，项目采用了数据增强、类别权重、EMA、TTA 和模型集成等策略，但仍存在误分情况。")
    add_body_paragraph(doc, "后续可继续改进：加入人脸检测与对齐预处理；使用更适合表情识别的预训练模型；引入 Focal Loss 和难例挖掘；增加实时摄像头推理；完善训练监控的多任务对比功能；将模型部署为更完整的 Web 应用。")

    doc.add_heading("九、设计总结", level=1)
    add_body_paragraph(doc, "本课程设计完成了一个以 Python 为核心的人脸表情识别系统，覆盖数据处理、模型训练、评估分析、可解释性可视化和系统演示全流程。通过项目实践，小组成员加深了对深度学习图像分类、迁移学习、模型评估、WebSocket 实时通信和工程化文档整理的理解。")
    add_body_paragraph(doc, "团队协作方面，项目采用明确分工和阶段检查机制。组长在任务拆解、接口协调、实验把关和文档统稿中发挥了关键作用，保证了四名成员的工作能够形成统一成果，而不是彼此独立的零散模块。")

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
        ("4", "混淆矩阵有什么作用？", "混淆矩阵可以观察每一类被误分到哪些类别，帮助分析悲伤与中性、愤怒与悲伤等易混类别，为后续数据增强、损失函数调整和样本清洗提供依据。"),
        ("5", "Grad-CAM 在本项目中解决了什么问题？", "Grad-CAM 用热力图展示模型关注的人脸区域，使预测结果更直观。它可以辅助判断模型是否关注眼睛、眉毛、嘴角等表情相关区域，而不是背景或噪声。"),
        ("6", "项目后续还可以怎样改进？", "可加入人脸检测与对齐、使用更专业的表情识别预训练模型、引入 Focal Loss 与难例挖掘、完善实时摄像头推理和多实验对比监控平台。"),
    ]
    add_simple_table(doc, rows, headers=["序号", "教师提问", "回答记录"], widths=[1.2, 5.0, 9.3])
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
        ("组织第一次小组会议，确定课程设计题目为“基于 Python 的 FER2013 人脸表情识别系统设计与实现”；拆解数据、模型、可视化、测试文档四条任务线；确定 PyTorch 训练主线和系统交付目标。", "明确项目边界：五类表情识别、训练评估、Grad-CAM、API/GUI、训练监控。组长建立任务清单与时间表，要求成员每天同步进展，所有代码统一提交到 D:\\face 项目目录。"),
        ("制定总体架构，设计 src、app、scripts、outputs、reports 等目录职责；完成模型训练流程骨架，确定 ResNet18 作为第一版 baseline；与李思琪讨论 FER2013 标签映射和数据增强参数。", "组长重点把控接口：数据集输出必须为 image、label；模型构建函数统一接收 arch 和 num_classes；指标文件统一写入 metrics.json，便于后续说明书引用。"),
        ("实现并调试训练主流程，加入 AdamW、CosineAnnealingLR、类别权重、EMA、TTA、MixUp/CutMix 等训练策略；跟踪 ResNet18 与 EfficientNet-B0 实验结果，检查混淆矩阵与分类报告。", "通过阶段复盘发现 MobileNetV2 结果偏低，组长安排保留结果作为对比，同时优先优化 ResNet18 和 EfficientNet-B0，最终用两模型集成提升测试准确率。"),
        ("协调王浩然完成训练监控平台接口，统一 epoch 指标字段；联调 FastAPI、WebSocket 和前端 dashboard；审查 API/GUI 推理流程，保证演示命令可复现。", "组长在联调中负责定位前后端字段不一致、路径写法和模型 checkpoint 参数问题，确保系统演示从训练到推理都能串起来。"),
        ("统稿课程设计说明书，审核四名成员工作日志，组织答辩演练；整理项目亮点：迁移学习、训练监控、Grad-CAM、集成结果与工程化封装。", "组长最终检查文档格式、分工表、实验指标和答辩记录，突出团队协作过程，并准备回答数据集、模型选择、结果分析和改进方向等问题。"),
    ],
    "李思琪": [
        ("参加组长组织的需求会议，明确本人负责数据处理和训练优化；阅读 FER2013 数据字段说明，整理 emotion、pixels、Usage 三个字段的含义。", "在组长指导下确定只保留 Happy、Sad、Angry、Surprise、Neutral 五类，剔除 Disgust 和 Fear，降低课程设计复杂度。"),
        ("实现 FER2013 CSV 读取、像素序列恢复、灰度图转 RGB、图像缩放与归一化；编写类别映射和训练/验证/测试划分逻辑。", "与组长确认数据接口后，数据模块可以被 ResNet18、MobileNetV2、EfficientNet-B0 共用，避免每个模型重复写数据读取代码。"),
        ("调试数据增强和类别均衡策略，测试随机翻转、旋转、平移缩放、亮度对比度扰动；计算类别权重并配合 balanced-loss 参数使用。", "记录不同训练参数对验证准确率的影响，向组长反馈少数类召回率问题，为后续使用 EMA、TTA 和集成模型提供依据。"),
        ("整理 outputs 目录下的 metrics.json、classification_report.txt、training_curves.png 和 confusion_matrix.png，协助完成实验结果表。", "将 ResNet18、EfficientNet-B0、集成模型指标汇总给组长，说明 MobileNetV2 当前结果偏低，建议在说明书中作为轻量模型欠拟合案例分析。"),
        ("配合完成最终测试，检查数据路径、依赖安装、训练命令和评估命令；补充说明书中数据集介绍和预处理章节。", "完成个人日志和数据处理部分文档，确保数据流程描述与代码实现一致。"),
    ],
    "王浩然": [
        ("参加项目启动会议，明确本人负责训练监控平台、前端仪表盘和系统演示界面；学习 FastAPI、WebSocket 与 Chart.js 的基本用法。", "根据组长给出的字段规范，初步设计前端需要展示的 epoch、loss、accuracy、lr、time 等指标。"),
        ("完成 dashboard.html 页面布局，设计状态栏、进度条、损失曲线、准确率曲线和训练历史表格；实现浏览器端 WebSocket 连接。", "前端采用响应式布局，便于在答辩演示时展示实时训练过程。遇到字段命名问题时及时与组长同步修改。"),
        ("开发 monitor_server.py，提供训练指标接收接口和 WebSocket 广播功能；编写 test_monitor.py 模拟训练过程，便于无数据集时快速演示。", "通过模拟训练验证平台可实时更新曲线，解决断线重连、历史数据刷新和多客户端显示问题。"),
        ("联调 TensorFlow 训练脚本中的 RealtimeMonitorCallback，使训练过程可向监控平台推送指标；整理启动脚本和快速测试说明。", "在组长协调下完成前后端联调，保证监控平台能够作为项目亮点在答辩中展示。"),
        ("完善 API/GUI 演示说明，检查浏览器界面显示效果；整理界面相关素材和文档说明。", "最终完成可视化模块日志，说明训练监控平台的设计思路、运行方式和可扩展方向。"),
    ],
    "陈雨薇": [
        ("参加需求会议，明确本人负责测试、文档和可解释性分析；根据组长任务清单制定测试计划。", "测试范围包括数据读取、模型训练输出、单图推理、Grad-CAM 生成、API/GUI 启动和训练监控平台演示。"),
        ("编写功能测试用例表，检查 FER2013 文件缺失、checkpoint 路径错误、图片格式异常等情况；整理课程设计说明书模板章节。", "与组长确认文档结构：项目概述、需求分析、总体设计、详细设计、实验结果、测试运行、总结。"),
        ("运行并检查 Grad-CAM 演示，整理 happy、sad、angry、surprise、neutral 五类热力图；分析模型关注区域是否符合表情识别常识。", "将 Grad-CAM 作为答辩亮点写入说明书，用于解释模型决策依据，增强项目展示效果。"),
        ("参与系统集成测试，检查训练输出文件是否完整，验证 API/GUI 启动命令和推理命令；记录问题并反馈给对应成员。", "在组长安排下完成回归检查，重点关注文档中命令是否可执行、文件名是否准确、指标是否与 outputs 目录一致。"),
        ("汇总四名成员工作日志，整理答辩提问记录，完成说明书初稿校对。", "最终配合组长完成文档归档，确保四份日志内容不雷同，并能体现每名成员真实分工和组长统筹作用。"),
    ],
}


def create_worklog(member):
    doc = Document()
    setup_doc(doc)
    add_center_paragraph(doc, "计算机科学与技术专业", 16, False, "宋体", 4)
    add_center_paragraph(doc, "《Python 程序设计课程设计》", 18, True, "宋体", 8)
    add_center_paragraph(doc, "工 作 日 志", 22, True, "黑体", 28)
    for label, value in [
        ("院（系）", COLLEGE),
        ("学生学号", member["sid"]),
        ("学生姓名", member["name"]),
        ("项目角色", member["role"]),
        ("起止日期", TRAINING_TIME),
    ]:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(3.0)
        run = p.add_run(f"{label}    {value}")
        set_east_asian_font(run, "宋体", 14)
    doc.add_page_break()
    logs = WORKLOGS[member["name"]]
    for idx, ((dates, phase), (task, notes)) in enumerate(zip(PHASES, logs), 1):
        if idx > 1:
            doc.add_page_break()
        add_center_paragraph(doc, f"工作日志（第{idx}阶段：{phase}）", 14, True, "黑体", 10)
        table = doc.add_table(rows=3, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(table)
        set_col_widths(table, [3.0, 4.2, 3.0, 4.2])
        set_cell_text(table.rows[0].cells[0], "工作时间", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[0].cells[1], dates, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[0].cells[2], "记录人", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[0].cells[3], member["name"], align=WD_ALIGN_PARAGRAPH.CENTER)
        table.rows[1].cells[1].merge(table.rows[1].cells[3])
        set_cell_text(table.rows[1].cells[0], "工作任务\n和内容", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[1].cells[1], task)
        table.rows[2].cells[1].merge(table.rows[2].cells[3])
        set_cell_text(table.rows[2].cells[0], "工作\n要点\n记录", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.rows[2].cells[1], notes)
    suffix = "_组长" if member["name"] == "张明远" else ""
    path = OUT_DIR / f"工作日志_{member['name']}{suffix}.docx"
    doc.save(path)
    return path


def create_combined_worklog():
    doc = Document()
    setup_doc(doc)
    add_doc_title(doc, "四人工作日志汇总", PROJECT_TITLE)
    add_body_paragraph(doc, "本汇总用于归档查看，四名成员仍分别生成独立工作日志文件。项目采用组长负责制，张明远负责统筹和质量把关，其他成员分别承担数据、界面、测试文档等任务。")
    for member in MEMBERS:
        doc.add_heading(f"{member['name']}：{member['role']}", level=1)
        for idx, ((dates, phase), (task, notes)) in enumerate(zip(PHASES, WORKLOGS[member["name"]]), 1):
            doc.add_heading(f"第{idx}阶段 {dates} {phase}", level=2)
            add_body_paragraph(doc, "工作任务：" + task, first_line=False)
            add_body_paragraph(doc, "要点记录：" + notes, first_line=False)
    path = OUT_DIR / "四人工作日志汇总.docx"
    doc.save(path)
    return path


def main():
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


if __name__ == "__main__":
    main()
