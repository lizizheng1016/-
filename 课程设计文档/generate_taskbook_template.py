from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

import generate_revised_docs as base


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "课程设计文档" / "成品_修订版"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def add_multiline_cell(table, row_idx, title, body):
    left = table.rows[row_idx].cells[0]
    right = table.rows[row_idx].cells[1]
    base.set_cell_text(left, title, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    base.shade_cell(left, "E8EEF5")
    right.text = ""
    p = right.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    for idx, line in enumerate(body.split("\n")):
        if idx:
            p = right.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
        run = p.add_run(line)
        base.set_font(run, "宋体", 10.5)


def create_taskbook():
    doc = Document()
    base.setup_doc(doc)
    base.add_doc_title(doc, "课程设计任务书", base.PROJECT_TITLE)

    rows = 4
    table = doc.add_table(rows=rows, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    base.set_table_borders(table)
    base.set_col_widths(table, [4.1, 12.0])

    topic_body = (
        "一、题目名称：\n"
        "基于 Python 的 FER2013 人脸表情识别系统设计与实现。\n"
        "本题目围绕计算机视觉中的人脸表情识别任务展开，要求基于公开 FER2013 数据集完成快乐、悲伤、愤怒、惊讶、中性五类表情的识别。系统应覆盖数据读取、图像预处理、迁移学习模型训练、模型评估、单图推理、训练过程可视化、可解释性分析和 API/GUI 演示等内容。\n"
        "\n"
        "二、采用技术：\n"
        "1. 编程语言：Python 3.x。\n"
        "2. 深度学习框架：PyTorch 为主，TensorFlow/Keras 作为训练监控扩展实现。\n"
        "3. 模型结构：ResNet18、MobileNetV2、EfficientNet-B0 等迁移学习模型，采用 ImageNet 预训练权重并替换五分类输出层。\n"
        "4. 数据处理：Pandas/NumPy 读取 FER2013 CSV，Pillow/OpenCV 思路完成灰度图恢复、RGB 转换、224×224 缩放、归一化、数据增强和类别均衡。\n"
        "5. 训练优化：AdamW 优化器、CosineAnnealingLR 学习率调度、类别权重、EMA、TTA、MixUp/CutMix 等策略。\n"
        "6. 结果可视化：Matplotlib、Seaborn/Chart.js 绘制训练曲线、模型对比图和实时监控曲线。\n"
        "7. 系统封装：FastAPI 提供推理接口，Gradio 提供简易 GUI，WebSocket + HTML/JavaScript 实现训练监控仪表盘。\n"
        "\n"
        "三、设计要求：\n"
        "1. 能够正确读取 FER2013 标准 CSV 文件，并完成五类表情筛选和标签映射。\n"
        "2. 能够实现图像预处理流程，保证输入格式与预训练模型要求一致。\n"
        "3. 至少完成一种 baseline 模型训练，并输出准确率、精确率、召回率、F1 值等评价指标。\n"
        "4. 能够保存最优模型、训练历史、训练曲线、模型指标和分类报告，保证实验结果可追溯。\n"
        "5. 能够提供单张图片推理功能，输出预测类别和各类别概率。\n"
        "6. 能够完成训练过程可视化或演示界面，体现系统工程化实现能力。\n"
        "7. 课程设计说明书、任务书、工作日志和答辩记录格式规范，分工清晰，内容完整，并突出组长在统筹、接口协调和质量审核中的作用。"
    )

    design_body = (
        "设计内容：\n"
        "1. 需求分析：明确系统功能需求和非功能需求，确定五类表情识别任务范围、数据来源、成果形式和验收标准。\n"
        "2. 数据处理模块：实现 FER2013 CSV 读取、像素序列恢复、五类表情筛选、标签重映射、图像尺寸转换、数据增强和类别权重计算。\n"
        "3. 模型训练模块：构建 ResNet18、MobileNetV2、EfficientNet-B0 等模型，完成训练、验证、测试、最优权重保存和训练历史记录。\n"
        "4. 模型评估模块：生成 accuracy、precision、recall、F1、weighted F1 等指标，整理训练曲线和模型性能对比图，分析不同模型表现差异。\n"
        "5. 推理与可解释性模块：实现单图推理，整理 Grad-CAM 可解释性分析思路，说明模型关注区域与表情识别特征之间的关系。\n"
        "6. 系统展示模块：实现 FastAPI 推理接口、Gradio 简易交互界面、训练监控服务端和前端仪表盘，支持答辩演示。\n"
        "7. 测试与文档：完成运行命令验证、输出文件检查、异常情况记录、说明书撰写、四人工作日志和答辩提问记录整理。\n"
        "\n"
        "工作量：\n"
        "1. 源代码应包含数据处理、模型构建、训练、评估、预测、可视化、API/GUI 和训练监控相关模块。\n"
        "2. 训练结果应至少包含一组可复现实验，并保存指标文件、训练曲线和模型文件。\n"
        "3. 文档应包含课程设计说明书、课程设计任务书、设计答辩提问记录和四名成员工作日志，其中工作日志按阶段记录任务、过程、问题和产出。\n"
        "4. 小组共四人完成，组长负责总体计划、技术路线、接口规范、进度检查、结果复核和最终统稿；其他成员分别负责数据处理、可视化界面、测试文档等模块。"
    )

    refs_body = (
        "参考文献：\n"
        "《Python 编程：从入门到实践》 Eric Matthes 著，人民邮电出版社。\n"
        "《深度学习入门：基于 Python 的理论与实现》 斋藤康毅 著，人民邮电出版社。\n"
        "《深度学习》 Ian Goodfellow、Yoshua Bengio、Aaron Courville 著，人民邮电出版社。\n"
        "《PyTorch 深度学习实践》 相关 PyTorch 官方文档与教程。\n"
        "He K., Zhang X., Ren S., Sun J. Deep Residual Learning for Image Recognition. CVPR, 2016.\n"
        "Sandler M., Howard A., Zhu M., Zhmoginov A., Chen L. MobileNetV2: Inverted Residuals and Linear Bottlenecks. CVPR, 2018.\n"
        "Tan M., Le Q. EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks. ICML, 2019.\n"
        "Selvaraju R. R., Cogswell M., Das A., et al. Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization. ICCV, 2017.\n"
        "FER2013 Facial Expression Recognition Dataset, Kaggle 数据集说明文档。"
    )

    add_multiline_cell(table, 0, "题目名称（包括主要技术参数）及要求", topic_body)
    add_multiline_cell(table, 1, "设计内容及工作量", design_body)
    add_multiline_cell(table, 2, "主要参考资料", refs_body)
    add_multiline_cell(table, 3, "进度安排与成果提交", (
        "进度安排：\n"
        "第1阶段：完成选题、需求分析、小组分工和开发计划。\n"
        "第2阶段：完成数据读取、预处理、标签映射和 baseline 设计。\n"
        "第3阶段：完成模型训练、调参、评估指标输出和实验结果整理。\n"
        "第4阶段：完成 API/GUI、训练监控平台、可视化图表和系统联调。\n"
        "第5阶段：完成测试、文档撰写、工作日志整理和答辩准备。\n"
        "\n"
        "成果提交：源代码、训练结果文件、课程设计说明书、课程设计任务书、四人工作日志、答辩提问记录和归档封皮。"
    ))

    path = OUT_DIR / "课程设计任务书_按模板完善版.docx"
    doc.save(path)
    return path


if __name__ == "__main__":
    print(create_taskbook())
