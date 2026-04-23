# AIGC Metadata Checker 架构文档

## 1. 项目概述

AIGC Metadata Checker 是一个基于 Streamlit 的 Web 应用，用于检测图片/视频文件中是否包含符合规范的 AIGC（人工智能生成内容）元数据标签。用户上传文件后，系统自动提取并校验 AIGC 元数据，输出检测报告。

## 2. 技术栈

| 组件 | 技术 |
|------|------|
| Web 框架 | Streamlit |
| 元数据提取 | ExifTool（系统命令行工具） |
| 语言 | Python 3.12 |
| 数据格式 | JSON |
| 环境管理 | venv |

## 3. 项目结构

```
AIGC metadata Checker/
├── app.py              # 主应用（核心逻辑 + UI）
├── requirements.txt    # Python 依赖（streamlit）
├── start.command       # macOS 一键启动脚本
└── venv/               # Python 虚拟环境
```

## 4. 核心架构

应用采用单文件架构，所有逻辑集中在 `app.py` 中，分为三层：

```
┌─────────────────────────────────┐
│         UI 层 (Streamlit)       │
│  文件上传 → 结果卡片 → 汇总报告  │
├─────────────────────────────────┤
│         校验层 (Validation)      │
│  必填字段检查 → Label值校验      │
│  → ID一致性校验                  │
├─────────────────────────────────┤
│         数据提取层 (ExifTool)    │
│  subprocess 调用 exiftool       │
│  解析 AIGC JSON 元数据           │
└─────────────────────────────────┘
```

## 5. 模块详解

### 5.1 数据提取 — `get_aigc_json(file_path)`

- 通过 `subprocess.run` 调用系统 `exiftool` 命令
- 命令：`exiftool -j -Aigc <file_path>`
- 从 ExifTool 的 JSON 输出中提取 `Aigc` 字段
- 将嵌套的 JSON 字符串二次解析为 Python 字典
- 失败时返回 `None`

### 5.2 校验逻辑 — `validate_aigc(aigc_json)`

校验规则：

| 规则 | 说明 |
|------|------|
| 必填字段存在性 | `Label`, `ContentProducer`, `ProduceID`, `ContentPropagator`, `PropagateID` 必须存在 |
| 字段非空 | 上述字段值不能为空字符串 |
| Label 值校验 | `Label` 必须为 `"1"` |
| ID 一致性 | `ProduceID` 与 `PropagateID` 必须相等 |

返回结构：

```python
{
    "valid": bool,       # 是否通过全部校验
    "missing": [],       # 缺失的字段列表
    "empty": [],         # 值为空的字段列表
    "invalid": [],       # 不合规的描述信息
    "mismatch": bool     # ProduceID 与 PropagateID 是否不一致
}
```

### 5.3 UI 展示 — `render_result_card(status, filename, reason)`

- 根据 PASS/FAIL 状态渲染绿色/红色结果卡片（HTML 内嵌样式）
- 每个文件展示：
  - 状态卡片（通过/失败 + 失败原因）
  - 双栏详情（左栏：缺失/空/无效字段；右栏：ID 不匹配信息）
  - 可展开的原始 AIGC JSON 查看区
- 页面底部显示汇总统计（PASS/FAIL 数量）
- 支持下载完整 JSON 检测报告

## 6. 数据流

```
用户上传文件
    │
    ▼
写入临时文件 (tempfile)
    │
    ▼
调用 exiftool 提取 AIGC 元数据
    │
    ▼
解析 JSON → 校验规则检查
    │
    ▼
生成结果 → 渲染 UI 卡片
    │
    ▼
清理临时文件 (os.unlink)
    │
    ▼
汇总统计 + 提供 JSON 报告下载
```

## 7. 外部依赖

| 依赖 | 类型 | 用途 |
|------|------|------|
| streamlit | Python 包 | Web UI 框架 |
| exiftool | 系统工具 | 元数据提取（需预装在系统 PATH 中） |

## 8. 启动方式

通过 `start.command` 脚本一键启动：

1. 自动创建 venv 虚拟环境（首次运行）
2. 激活虚拟环境
3. 安装 pip 依赖
4. 执行 `streamlit run app.py` 启动服务
5. 默认监听 `http://localhost:8501`
