# SolidWorks Agentic Automation

简体中文 | [English](README.md)

这是一套让 LLM/Agent 通过 Python COM 驱动 SolidWorks 的可迁移范式。它不只是“让
大模型写一段宏”，而是把环境预检、单实例资源控制、零件/装配建模、真实配合、导出、
多视角自审查、错误恢复和证据记录串成闭环。

仓库核心不包含鼠笼结构、实验台尺寸、论文、ANSYS 数据或用户私有路径，因此可以迁移
到安装板、轴承座、夹具、壳体、传动组件等其他机械建模任务。

## 核心能力

- 草图、拉伸、旋转、阵列、圆角等零件特征封装
- 组件插入与带错误码校验的 `AddMate5` 真实配合
- 工程图与 STEP/STL/IGES/PDF/DXF 等导出
- 等轴测/正交预览和机器可读审查报告
- SolidWorks/ANSYS 单一重型实例守卫
- 原子写入的事件与证据 JSON
- 明确的 Agent 状态机，防止把“文件保存了”误判为“任务完成了”
- COM 报错、中文路径、选择失败、历史特征树和长时间重建的恢复方法

## 技术路线

```mermaid
flowchart LR
  A["自然语言需求"] --> B["输入、约束、验收条件"]
  B --> C["环境预检与资源守卫"]
  C --> D["确定性 Python COM 建模"]
  D --> E["重建、保存、导出"]
  E --> F["预览与证据审查"]
  F -->|通过| G["交付原生 CAD 和证据"]
  F -->|失败| H["错误分类、单变量修复"]
  H --> D
```

## 环境

- Windows 10/11
- 已安装并至少启动过一次 SolidWorks
- Python 3.9+
- `pywin32`、`comtypes`

```powershell
python -m pip install -r requirements.txt
python scripts/sw_preflight.py --no-install
python scripts/validate_skill.py
```

## 作为 Skill 安装

把仓库克隆到 Agent 能发现的 Skill 目录，例如：

```powershell
git clone https://github.com/WilliamDee-Huang/solidworks-agentic-automation.git
cd solidworks-agentic-automation
```

```text
%USERPROFILE%\.codex\skills\solidworks-agentic-automation\
%USERPROFILE%\.agents\skills\solidworks-agentic-automation\
%USERPROFILE%\.openclaw\skills\solidworks-agentic-automation\
```

根目录的 `SKILL.md` 是 Agent 入口。脚本也可直接导入：

```python
import sys
sys.path.insert(0, r"C:\path\to\solidworks-agentic-automation\scripts")

from sw_connect import mm
from sw_session import SolidWorksSession
```

### 必须在本机执行

本仓库是一套指令与自动化脚本，不是远程控制服务。Agent 必须运行在安装 SolidWorks 的
同一台 Windows 电脑、同一个可交互桌面会话中，并真实具备 Shell、Python、本机文件系统
和 COM 访问能力。仅把仓库上传到网页聊天、知识库或自定义 GPT，不会让模型获得用户磁盘
或 SolidWorks 的控制权。

如果 Agent 无法真实执行 `python scripts/sw_preflight.py --no-install`，必须停止并明确说明
当前环境只能提供操作说明或源代码。禁止声称已经生成或附加 ZIP、CAD、预览图和导出文件；
禁止把普通文本伪装成下载链接，也不能让用户去聊天文件库寻找从未附加的文件。完成交付时，
必须报告每个产物经过核验的绝对路径、文件大小和修改时间。

零件闭环见 [`build_mounting_plate.py`](examples/agent_loop/build_mounting_plate.py)，真实配合装配闭环见
[`build_mated_assembly.py`](examples/agent_loop/build_mated_assembly.py)，
迁移步骤见 [`docs/migration-guide.md`](docs/migration-guide.md)。

## 可迁移的范式

真正可复用的单元不是某一个鼠笼或某一棵特征树，而是“需求契约 + 确定性建模 + 证据审查”的闭环：

1. 明确需求、已知输入、未知量、不变量和验收条件。
2. 由 Agent 负责规划，由确定性的领域适配器执行 COM 建模操作。
3. 在每个重要阶段重建、保存、导出、生成预览并记录证据。
4. 对失败进行分类，只改变一个变量并限制重试次数。
5. 只有文件检查和人工/视觉审查都通过，才能接受结果。

因此，同一套 Skill 可以迁移到安装板、轴承座、夹具、机器人连杆、齿轮、壳体和其他机械零件。
迁移时主要替换领域适配器；资源守卫、会话生命周期、COM 返回值检查、证据模型和审查门仍然通用。

## 完成标准

一次运行至少应留下：原始需求与约束、原生 CAD、所需中间格式、重建/特征检查、
装配配合检查、多视角预览、结构化证据 JSON，以及人工目视确认结果。规则评分只能发现
明显失败，不能替代对几何意图的检查。

## 边界

仓库不把 SolidWorks Simulation 或 ANSYS 包装成一个“永远可靠”的黑箱接口。外部仿真
应使用独立适配器，并对材料、接触、网格、载荷、许可证和求解器结果分别验证。本仓库
负责可靠生成 CAD、完成装配、导出并留下可复现证据。

## 公开与私有边界

本仓库公开的是通用 Skill、匿名示例、测试和工作流规则。以下内容应放在单独的私有领域适配器或本地目录中：

- `.SLDPRT`、`.SLDASM`、`.SLDDRW` 原生 CAD 文件；
- ANSYS/SolidWorks Simulation 工程和结果文件；
- 实验数据、载荷、材料许用值和未发表尺寸；
- 个人路径、凭据、许可证配置和截图。

换句话说，别人可以迁移这套方法，但不需要也不应该获得你的实验台源文件。

## 来源与许可

初始 COM 工具模块基于 MIT 许可的
[`wzyn20051216/solidworks-automation-skill`](https://github.com/wzyn20051216/solidworks-automation-skill)
二次开发。本仓库新增并重组了 Agent 闭环、资源守卫、证据模型、装配验收、恢复规则、
测试与通用示例，详见 `NOTICE`。

项目采用 MIT License。SolidWorks 是 Dassault Systemes SolidWorks Corporation 的商标；
本项目与 Dassault Systemes 无隶属或官方背书关系。
