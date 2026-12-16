# CS2 Demo Facts

[English](README.md) · [字段和规则](docs/format.md) · [兼容性与复核](docs/validation.md) · [参与维护](CONTRIBUTING.md)

用它检查 CS2 Demo 中的事件、玩家状态和回合边界。每条事件都保留类型、Tick 和来源表的行号，便于复查。工具只展示可观察的记录，不生成官方比分、玩家评价或教练建议。

## 不安装软件，先看示例

解压整个项目，用浏览器打开 `viewer.html`。示例完全由虚构数据组成，页面支持中英文切换。

1. 勾选“仅生命值差异”，可见 3 条记录。Tick 228 同一行的 `health` 为 72，`user_health` 为 100。工具保留两列，无法仅据此断定哪一列代表受伤前或受伤后。
2. 清除筛选，选择“边界同刻”。3 条事件与开始或结束标记处于同一 Tick，工具暂不归属窗口。
3. 清除筛选，选择 P001 和 W2。出现 3 条记录，玩家会以不同角色出现。代号只在本份报告内有效。

## Windows 本地使用

在解压后的项目根目录打开 PowerShell。标准库部分使用 Python 3.10 或更新版本。下面以已安装 Python 3.12 为例。只看示例无需安装 Python。

```powershell
py -3.12 -m unittest discover -s tests
py -3.12 -m cs2facts examples/synthetic.json --summary
py -3.12 -m cs2facts examples/synthetic.json -o sample-report.json
```

示例应有 18 条事件、10 条标记。窗口内 12 条，边界同刻 3 条，窗口外 2 条，归属未定 1 条。在查看器点击“打开本地报告”，选择 `sample-report.json`。原始输入和仅带摘要的报告无法在查看器中打开。

## 读取自己的 .dem

只处理你有权使用且可信的本地文件。以下步骤创建独立环境。首次安装需要联网，解析过程在本地进行。将路径改为实际文件所在位置，报告路径请用新文件名。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[demo]"
.\.venv\Scripts\python.exe -m cs2facts "D:\Demos\match.dem" --compare-markers -o match-report.json
```

- `.[demo]` 安装 demoparser2 0.42.2。如需核对 0.41.3，请另建环境安装 `.[legacy]`。两者不要装在同一个环境里。
- `--compare-markers` 会额外查询四种标记，比较批量与逐类查询在每个 Tick 的出现次数。两种查询使用同一解析器。
- 默认不换算秒数。只有在独立确认时基后，才传入例如 `--tick-rate 64`。秒数相对冻结结束标记，可能为负。
- 出现 `IllegalPathOp` 或 `EntityNotFound` 表示此次解析失败。不要将它记录为比赛没有事件。可用兼容的其他解析器按[输入约定](docs/format.md)提供 JSON。
- 查看器单份完整报告上限为 40 MiB、15 万条事件、5,000 个窗口。更大的报告可以用 Python 读取。

## 数据边界

一次只传入一场比赛。输出不含原始昵称、账户号、路径、聊天或代号映射，但精确时间和行为组合仍有识别风险。真实报告请保存在本地。提交问题时请手写最小合成示例。

窗口按开始标记排列，可能包含热身或重开。场上阵营与固定队伍是两个概念，不能仅凭 W13 推断换边。官方结算、真实回合编号、回放权限及队伍身份都不由本工具判定。

本项目使用 [MIT](LICENSE) 许可。可选解析器单独安装。压缩包不含真实 Demo、游戏贴图或第三方二进制文件。
