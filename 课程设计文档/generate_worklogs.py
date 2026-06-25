#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Generate 4 work log documents for the Python course design project.
"""
import os
import docx
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def set_run_font(run, font_name='宋体', font_size=12, bold=False):
    run.font.name = font_name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), font_name)
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)
    run.font.size = Pt(font_size)
    run.font.bold = bold


PHASES = [
    ('2023.7.3-2023.7.5', '7月3日-7月5日'),
    ('2023.7.6-2023.7.9', '7月6日-7月9日'),
    ('2023.7.10-2023.7.14', '7月10日-7月14日'),
    ('2023.7.15-2023.7.18', '7月15日-7月18日'),
    ('2023.7.19-2023.7.21', '7月19日-7月21日'),
]

ZMY_NAME = '张明远'
ZMY_TASKS = [
    ('1. 召集小组会议，确定项目选题为"基于Python的学生信息管理系统"；\n2. 进行项目需求分析，明确系统功能需求和非功能需求；\n3. 制定项目开发计划和分工方案，作为组长统筹安排各成员任务；\n4. 搭建Python开发环境，安装PyCharm、MySQL等必要工具。',
     '1. 组长主持会议讨论，确定选题方向；\n2. 系统需支持学生信息的增删改查、成绩管理、用户权限控制等功能；\n3. 根据各成员特长分配任务：李思琪负责数据库设计，王浩然负责界面开发，陈雨薇负责测试与文档；\n4. 开发环境统一使用Python 3.10 + MySQL 8.0。'),
    ('1. 设计系统总体架构，采用MVC三层架构模式；\n2. 编写系统概要设计文档，定义各模块接口和数据流；\n3. 设计数据库E-R图，与李思琪讨论数据库表结构；\n4. 完成系统核心类图和时序图的设计。',
     '1. MVC架构：Model层负责数据处理，View层负责界面展示，Controller层负责请求分发；\n2. 系统分为用户管理、学生信息管理、成绩管理、数据统计四大模块；\n3. 数据库设计了user、student、course、score四张核心表；\n4. 通过UML图明确了模块间调用关系和数据流向。'),
    ('1. 作为组长开发系统核心业务逻辑模块（Controller层）；\n2. 实现用户登录验证和权限控制功能；\n3. 开发学生信息管理核心API接口（增删改查）；\n4. 协调解决团队技术问题，进行代码审查。',
     '1. 用户认证采用MD5加密存储密码，支持管理员和普通用户两种角色；\n2. 权限控制通过装饰器实现，不同角色访问不同功能模块；\n3. 学生信息CRUD接口使用参数化查询防止SQL注入；\n4. 组长定期检查代码质量，确保接口定义一致。'),
    ('1. 开发成绩管理模块后端逻辑，支持批量导入和统计分析；\n2. 实现数据导出功能，支持导出为Excel文件；\n3. 整合王浩然完成的前端界面与后端接口；\n4. 优化系统性能，添加分页查询功能。',
     '1. 成绩导入使用openpyxl库解析Excel文件，支持模板化批量导入；\n2. 统计分析包括按班级计算平均分、最高分、及格率等指标；\n3. 前后端通过JSON格式通信，组长负责接口联调和问题排查；\n4. 分页查询使用LIMIT和OFFSET实现，每页20条记录。'),
    ('1. 参与系统整体测试，验证各模块功能正确性；\n2. 修复测试中发现的Bug，完善异常处理机制；\n3. 作为组长统稿课程设计说明书，审核各成员文档内容；\n4. 准备答辩材料，组织小组答辩演练。',
     '1. 测试覆盖了用户登录、学生信息管理、成绩管理等主要模块；\n2. 修复了日期格式校验、空数据处理、权限越权访问等问题；\n3. 组长负责确保文档格式统一、内容完整，关注分工描述的准确性；\n4. 答辩材料包括系统演示、设计思路讲解和问题回答准备。'),
]

LSQ_NAME = '李思琪'
LSQ_TASKS = [
    ('1. 参加小组会议，了解项目需求和选题方向；\n2. 学习Python数据库编程技术（pymysql）；\n3. 熟悉MySQL数据库的安装、配置和基本操作；\n4. 分析系统数据需求，准备数据库设计方案。',
     '1. 组长明确数据库设计由我负责，需设计合理的表结构；\n2. 掌握了Python与MySQL的连接、游标操作和事务处理；\n3. 搭建了MySQL测试环境，熟悉SQL语句基本语法；\n4. 梳理了系统数据实体及其关系。'),
    ('1. 设计系统数据库E-R图，明确实体间关系；\n2. 创建user、student、course、score四张数据表；\n3. 编写数据库初始化脚本，包含表结构和测试数据；\n4. 与组长讨论数据库方案，根据反馈优化表结构。',
     '1. E-R图中user与student是一对一关系，student与score是一对多关系；\n2. user表存储用户名、密码（MD5加密）、角色类型等字段；\n3. student表包含学号、姓名、性别、班级、联系方式等信息；\n4. 根据组长建议在score表添加学期字段，便于按学期查询。'),
    ('1. 开发数据库访问层（DAO模块），封装通用数据库操作；\n2. 实现数据表CRUD操作封装，提供统一数据访问接口；\n3. 编写数据验证工具类，对输入数据进行格式校验；\n4. 配合组长调试数据库连接和数据操作功能。',
     '1. DAO模块采用单例模式管理数据库连接，避免频繁创建连接；\n2. 封装了insert、update、delete、select等通用方法，支持参数化查询；\n3. 数据验证包含学号格式、手机号格式、邮箱格式等校验规则；\n4. 调试中发现连接池配置不当导致的超时问题，及时修复。'),
    ('1. 开发成绩管理模块的数据处理逻辑；\n2. 实现批量数据导入功能，支持从Excel读取数据写入数据库；\n3. 编写数据统计查询SQL（按班级、按课程统计成绩）；\n4. 优化数据库查询性能，添加必要索引。',
     '1. 成绩管理实现了按课程、按学生两个维度的成绩录入和查询；\n2. Excel导入使用openpyxl读取数据，逐行校验后批量插入；\n3. 统计查询包括班级平均分、最高分、最低分、及格率等指标；\n4. 在student_id和course_id字段创建索引，提升查询效率约40%。'),
    ('1. 配合测试工作，修复数据库相关Bug；\n2. 编写数据库设计部分的文档内容；\n3. 整理数据库操作源代码，添加注释说明；\n4. 参与系统整体测试，验证数据操作正确性。',
     '1. 修复了外键约束导致的删除失败问题和日期字段空值处理；\n2. 数据库设计文档包含E-R图、表结构说明和索引设计；\n3. 源代码添加了详细函数注释和参数说明；\n4. 测试验证了各数据操作的原子性和数据一致性。'),
]

WRH_NAME = '王浩然'
WRH_TASKS = [
    ('1. 参加小组会议，了解项目整体方案和分工安排；\n2. 学习Python Tkinter界面开发技术；\n3. 学习HTML/CSS基础知识；\n4. 设计系统界面原型，绘制页面布局草图。',
     '1. 组长安排我负责系统前端界面设计与开发；\n2. 掌握了Tkinter窗口、按钮、列表框等基本组件用法；\n3. 了解了HTML/CSS基本语法和页面布局方法；\n4. 绘制了登录页面、主界面、学生信息列表等页面草图。'),
    ('1. 开发系统登录界面，包含用户名密码输入框和登录按钮；\n2. 设计系统主界面框架，实现侧边栏导航菜单；\n3. 使用Frame组件实现页面切换效果；\n4. 与组长讨论界面设计规范，统一样式和配色方案。',
     '1. 登录界面使用Entry和Button组件，支持回车键触发登录；\n2. 主界面采用左侧导航+右侧内容区的经典布局；\n3. 页面切换通过隐藏/显示不同Frame实现，避免重复创建窗口；\n4. 统一使用浅蓝色主题配色，保持一致的间距和大小。'),
    ('1. 开发学生信息管理界面，包括信息列表和编辑表单；\n2. 使用Treeview组件实现数据表格展示；\n3. 开发信息编辑弹窗，支持新增和修改学生信息；\n4. 调试界面显示问题，优化用户交互体验。',
     '1. 学生信息列表使用Treeview组件，支持按列排序和滚动浏览；\n2. 表格列包括学号、姓名、性别、班级、联系方式等字段；\n3. 编辑弹窗使用Toplevel窗口，包含表单输入和保存/取消按钮；\n4. 添加了输入框焦点高亮提示和空值校验反馈。'),
    ('1. 开发成绩管理界面，实现成绩录入和查询功能页面；\n2. 开发数据统计界面，使用图表展示成绩分布；\n3. 实现界面与后端接口的数据通信（JSON格式）；\n4. 优化界面响应速度，添加加载提示效果。',
     '1. 成绩录入界面支持单条录入和批量导入两种方式；\n2. 统计界面使用matplotlib绘制柱状图展示各班级成绩分布；\n3. 前后端通信使用requests库发送HTTP请求，接收JSON响应；\n4. 数据加载时显示"正在加载..."提示，避免界面卡顿。'),
    ('1. 修复界面显示Bug，优化各页面布局细节；\n2. 完成界面交互的异常提示功能；\n3. 整理前端界面相关文档和设计说明；\n4. 配合进行系统整体测试和界面功能验证。',
     '1. 修复了窗口缩放后表格列宽不自适应的问题；\n2. 添加了操作成功/失败的消息提示框和确认对话框；\n3. 界面文档包含各页面截图和交互流程说明；\n4. 测试验证了各界面功能的完整性和操作流畅性。'),
]

CYW_NAME = '陈雨薇'
CYW_TASKS = [
    ('1. 参加小组会议，了解项目整体方案和分工安排；\n2. 学习Python软件测试方法和测试工具使用；\n3. 学习unittest测试框架的使用方法；\n4. 制定系统测试计划，设计测试用例。',
     '1. 组长安排我负责系统测试和文档撰写工作；\n2. 学习了黑盒测试、白盒测试的基本方法和测试流程；\n3. 掌握了unittest框架的TestCase、TestSuite等组件；\n4. 测试计划覆盖功能测试、性能测试、安全性测试三个方面。'),
    ('1. 编写单元测试用例，覆盖用户管理模块核心功能；\n2. 设计功能测试用例表，列出测试场景和预期结果；\n3. 搭建测试环境，准备测试数据；\n4. 学习课程设计说明书撰写规范和格式要求。',
     '1. 用户管理模块测试用例包括登录验证、注册、密码修改等；\n2. 功能测试用例表包含50余个测试场景，覆盖正常和异常流程；\n3. 测试环境使用独立测试数据库，准备了各类边界值测试数据；\n4. 研读了课程设计说明书模板，了解各章节格式和内容要求。'),
    ('1. 编写学生信息管理模块测试用例并执行测试；\n2. 对发现的Bug进行记录和分类，提交给开发人员；\n3. 撰写课程设计说明书"项目名称"和"项目基本要求"部分；\n4. 收集整理项目开发过程中的截图和素材。',
     '1. 学生信息管理测试包括增删改查各功能的正向和反向测试；\n2. Bug记录使用Excel表格，包含编号、描述、严重等级、状态等字段；\n3. 项目名称确定为"基于Python的学生信息管理系统的设计与实现"；\n4. 截图素材包括登录界面、主界面、数据列表、统计图表等关键页面。'),
    ('1. 执行系统集成测试，验证各模块间协作正确性；\n2. 撰写课程设计说明书"详细设计"部分；\n3. 整理源代码文档，规范代码注释和格式；\n4. 跟踪Bug修复进度，验证修复后的功能正确性。',
     '1. 集成测试验证了登录→主界面→数据操作→结果展示的完整流程；\n2. 详细设计章节包含系统架构图、模块说明、数据库设计、核心算法说明；\n3. 源代码按模块整理，添加了函数级注释和参数说明；\n4. 已修复的Bug包括输入校验、空值处理、权限控制等问题。'),
    ('1. 撰写课程设计说明书"运行效果"和"设计结论"部分；\n2. 整理工作日志文档，汇总4人的工作记录；\n3. 进行最后一轮回归测试，确保系统整体功能正常；\n4. 参与答辩准备，整理答辩演示材料。',
     '1. 运行效果章节包含各功能模块的运行截图和效果说明；\n2. 设计结论分析了系统优点（界面友好、功能完整）和不足（并发处理能力有限）；\n3. 工作日志按时间顺序整理，确保4人记录不雷同且内容详实；\n4. 答辩材料包括系统演示视频、PPT和常见问题回答准备。'),
]


def create_worklog_document(name, student_id, tasks, filename):
    doc = docx.Document()
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style.font.size = Pt(12)

    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.17)
        section.right_margin = Cm(3.17)

    for _ in range(3):
        doc.add_paragraph('')

    p = doc.add_paragraph()
    run = p.add_run('计算机科学与技术专业')
    set_run_font(run, '宋体', 16, False)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph()
    run = p.add_run('《Python程序设计课程设计》')
    set_run_font(run, '宋体', 18, True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph()
    run = p.add_run('工 作 日 志')
    set_run_font(run, '宋体', 22, True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for _ in range(4):
        doc.add_paragraph('')

    for label, value in [('院（系）', '计算机科学技术学院'), ('学生学号', student_id), ('学生姓名', name), ('起止日期', '2023.7.3-2023.7.21')]:
        p = doc.add_paragraph()
        run = p.add_run(f'{label}    {value}')
        set_run_font(run, '宋体', 14, False)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    doc.add_page_break()

    for idx in range(5):
        if idx > 0:
            doc.add_page_break()

        p = doc.add_paragraph()
        run = p.add_run(f'工作日志（第{idx+1}阶段）')
        set_run_font(run, '宋体', 14, True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(12)

        table = doc.add_table(rows=3, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        tbl = table._tbl
        tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
        borders = OxmlElement('w:tblBorders')
        for bn in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            border = OxmlElement(f'w:{bn}')
            border.set(qn('w:val'), 'single')
            border.set(qn('w:sz'), '4')
            border.set(qn('w:space'), '0')
            border.set(qn('w:color'), '000000')
            borders.append(border)
        tblPr.append(borders)

        phase_date = PHASES[idx][0]
        task_content, task_notes = tasks[idx]

        for ci, text in enumerate([phase_date, '工作时间', name, '记录人']):
            cell = table.rows[0].cells[ci]
            cell.text = ''
            pp = cell.paragraphs[0]
            r = pp.add_run(text)
            set_run_font(r, '宋体', 11, ci % 2 == 1)
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER

        table.rows[1].cells[1].merge(table.rows[1].cells[3])
        c = table.rows[1].cells[0]
        c.text = ''
        pp = c.paragraphs[0]
        r = pp.add_run('工作任务\n和内容')
        set_run_font(r, '宋体', 11, True)
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c = table.rows[1].cells[1]
        c.text = ''
        pp = c.paragraphs[0]
        r = pp.add_run(task_content)
        set_run_font(r, '宋体', 10.5, False)

        table.rows[2].cells[1].merge(table.rows[2].cells[3])
        c = table.rows[2].cells[0]
        c.text = ''
        pp = c.paragraphs[0]
        r = pp.add_run('工作\n要点\n记录')
        set_run_font(r, '宋体', 11, True)
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c = table.rows[2].cells[1]
        c.text = ''
        pp = c.paragraphs[0]
        r = pp.add_run(task_notes)
        set_run_font(r, '宋体', 10.5, False)

    filepath = os.path.join(OUTPUT_DIR, filename)
    doc.save(filepath)
    print(f'[OK] {filename}')
    return filepath


if __name__ == '__main__':
    members = [
        (ZMY_NAME, '2021010101', ZMY_TASKS, f'工作日志_{ZMY_NAME}.docx'),
        (LSQ_NAME, '2021010102', LSQ_TASKS, f'工作日志_{LSQ_NAME}.docx'),
        (WRH_NAME, '2021010103', WRH_TASKS, f'工作日志_{WRH_NAME}.docx'),
        (CYW_NAME, '2021010104', CYW_TASKS, f'工作日志_{CYW_NAME}.docx'),
    ]
    for name, sid, tasks, fname in members:
        create_worklog_document(name, sid, tasks, fname)
    print('All work logs generated.')
