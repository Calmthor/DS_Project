# MazeLab

面向数据结构与算法学习者的迷宫生成、求解与逐步可视化工具。

## 1. 项目背景与目标

**面向谁：** 正在学习栈、队列、优先队列、并查集和图遍历的学生/自学者；需要准备演示和练习题的教师/助教。

**解决什么问题：** 常见迷宫示例只给最终图案，不展示算法过程；随机结果难以复现；缺少自动验证，难以确认迷宫连通性、无环性、路径合法性、BFS 最短路性质。

**已完成功能：**

- [x] 迷宫核心数据结构（单元格、墙位掩码、JSON 导入导出、字符画渲染）
- [x] DFS 回溯生成（一键 + 逐步）
- [x] 随机 Prim 生成（一键 + 逐步）
- [x] Kruskal + 并查集生成（一键 + 逐步）
- [x] BFS 求解（一键 + 逐步）
- [x] A* 求解（一键 + 逐步）
- [x] 命令行工具 generate / solve / validate
- [x] 自动测试：连通性、无环性、路径合法性、seed 复现
- [ ] Web 可视化

## 2. 课程知识与核心设计

| 算法           | 数据结构              | 用途               |
| -------------- | --------------------- | ------------------ |
| DFS 回溯生成   | 栈                    | 生成路径较长的迷宫 |
| 随机 Prim 生成 | 优先队列 / frontier   | 分支更均匀         |
| Kruskal 生成   | 并查集                | 随机边合并         |
| BFS 求解       | 队列                  | 最短路             |
| A* 求解        | 优先队列 + 曼哈顿距离 | 启发式搜索         |

**核心表示：** 每个单元格用四面墙位掩码（N=1, E=2, S=4, W=8），打通相邻两格时同时清除双方对应墙。这条"墙必须成对出现"的不变式由 `Maze.carve()` 唯一维护，`core/validate.py` 会独立复查；一旦有人手工改墙改错，`validate` 立刻报"墙位对称"失败。

**逐步可视化：** 生成器和求解器都以 Python 生成器 yield `StepSnapshot`，每个快照包含当前动作、当前格、栈/队列内容、已访问集合、候选集合、路径与 `extra` 补充信息（Prim 的堆只在 `extra` 里给出规模和候选，不逐帧复制堆内容）。因为生成器是惰性的，取第一帧不需要先算完整个迷宫；调用方边取帧边渲染，`extra["carve"]` 记录本帧新打通的边，重放这些边就能复原任意时刻的迷宫，不必每帧存一份完整网格。

**复杂度：** 设格数 n = R×C、通道边数 m = n−1。

- 三种生成算法都是 O(n) 时间（每格入栈/入堆一次、每条边被考察常数次），O(n) 空间；
- BFS 为 O(n + m) = O(n)，每个格子至多入队一次；
- A* 最坏 O(n log n)（每条边一次堆操作），堆大小为 frontier 规模；
- 并查集带路径压缩与按大小合并，单次操作均摊接近 O(1)。

**为什么选这些方案：**

- 生成用三种算法而不是一种，是因为它们产出的迷宫**形态差别明显**：DFS 倾向长走廊、死路少；Prim 分支短而均匀；Kruskal 是全局随机选边。三者都基于"生成树"这一共同数学结构（n 格、n−1 条通道、连通且无环），所以能用同一套 `validate` 判据统一验证，对比起来才有意义。
- BFS 与 A* 都实现，是为了让"最短路"这个结论可以被交叉验证：两个算法独立跑，路径长度必须一致（见第 5 节测试），这比单测一个算法更难出错。
- 墙位掩码 + 整数而非邻接表，是因为网格迷宫每条边的两端天然相邻，用 4 个比特就能完整表示一格的连通关系，序列化成 JSON 也只需一个整数矩阵。

## 3. 安装与运行

环境：Python 3.11+（开发与测试使用 3.11.9），Windows / macOS / Linux 均可。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e ".[dev]"
```

macOS / Linux 下激活命令不同，把第二行换成：

```bash
source .venv/bin/activate
```

若网络访问官方源较慢，可临时换镜像：

```powershell
pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

运行测试：

```powershell
pytest
```

命令行（安装后即可用 `mazelab` 或 `python -m mazelab`）：

```powershell
mazelab generate --rows 8 --cols 12 --seed 7              # 字符画
mazelab generate --rows 8 --cols 12 --seed 7 --format json --output examples/maze_8x12.json
mazelab solve   --input examples/maze_8x12.json --algorithm bfs
mazelab solve   --input examples/maze_8x12.json --algorithm astar --format json
mazelab validate --input examples/maze_8x12.json
```

**交互式演示**（适合课堂讲解，能一步步看算法怎么走）：

```powershell
mazelab play                                        # 依次询问尺寸、生成算法、求解算法
mazelab play --rows 10 --cols 10 --solver astar --delay 0.2
mazelab play --rows 8 --cols 12 --algorithm prim --solver bfs --seed 7
```

直接敲 `mazelab`（不带子命令）也会进入该模式。启动后会依次询问行数、列数、
生成算法、求解算法（直接回车用默认值），然后逐帧播放求解过程，默认每步停留 1 秒，
用 `--delay` 调整。播放时按 **空格** 可以暂停/继续，适合边讲边停。画面标记的含义：

```text
S 起点   G 终点   →↑↓← 当前格   √ 最终路径   - 当前分支   · 候选   o 走过的   x 确定的死路
```

当前格用方向箭头表示（由父节点指向当前格），比静止标记更容易看出搜索往哪走。
画面按状态着色：当前探索分支是一条白色连线，确定走不通的格子是暗红色 `x`，
走过但还没定论的是灰点 `o`，最终路径是亮绿色 `√`，候选是白色圆点。

"确定死路"的判定不是"不在当前分支上"，而是**整棵子树都探完、且没有任何待探索的子孙**——
满足后标记不再撤销，所以不会出现刚标红又变回白线的情况。

`--no-color` 关闭颜色；`--ascii` 把所有特殊符号换成纯 ASCII（`*` `.` `+` `|` `-`
和 `^ v < >` 箭头），兼容不支持 Unicode/ANSI 的终端。

Ctrl+C 可随时中断；尺寸限制 1–40；终端放不下整帧时会自动改为逐帧追加输出。

**最小使用示例**（同一 seed 必然生成同一迷宫）：

```console
$ mazelab solve --input examples/maze_8x12.json
+---+---+---+---+---+---+---+---+---+---+---+---+
| S   *   *   *   *   *   * |     *   *   *   * |
+   +---+---+---+---+   +   +---+   +---+---+   +
|                   |   | *   * | * | *   *   * |
+---+---+   +---+---+   +---+   +   +   +---+---+
|       |   |           |   | *   * | *   * |   |
+   +   +---+   +---+---+   +---+---+---+   +   +
|   |       |   |               |   | *   * |   |
+   +---+   +   +   +---+   +   +   +   +---+   +
|   |           |   |       |   |   | *   *   * |
+   +---+---+---+---+   +---+   +   +---+---+   +
|           |       |       |               | * |
+---+---+---+   +   +---+   +---+---+---+---+   +
|               |           |               | * |
+   +---+   +---+---+---+---+   +---+---+   +   +
|       |                               |     G |
+---+---+---+---+---+---+---+---+---+---+---+---+
bfs: 最短路径 28 步
```

## 4. 功能展示

**生成：** `examples/maze_8x12.json`（DFS，seed=7）与 `examples/solution_8x12.json`（A* 求解结果）可直接打开查看。

**三种生成算法的形态差异**（12×12，5 个种子取平均，脚本实跑）：

| 算法    | 平均死路数 | 平均最短路径长度 | 观感                    |
| ------- | ---------- | ---------------- | ----------------------- |
| DFS     | 16.2       | 49.6             | 长走廊、绕远，死路很少  |
| Prim    | 43.8       | 28.8             | 短分支多、分布均匀      |
| Kruskal | 42.8       | 28.4             | 全局随机，整体接近 Prim |

（死路 = 只有一条通道的格子；最短路径由 BFS 从左上角到右下角求得。这组数据解释了为什么"要长路径的迷宫"选 DFS、"要均匀分支"选 Prim。）

这一对比中 DFS 死路更少的部分由 `tests/test_generators.py::test_dfs_has_fewer_dead_ends_than_prim` 断言（5 个种子取总数，避免单次偶然）。

**逐步快照：** 每个算法都可取到逐帧状态，例如：

```python
import random
from mazelab.generators import GENERATORS

for step in GENERATORS["kruskal"].generate_steps(4, 4, random.Random(1)):
    print(step.action, "分量数 =", step.extra.get("components"))
```

**截图：** （待补充：CLI 运行截图或后续 Web 界面截图）

## 5. 测试与结果

`pytest` 全部用例通过（0.5 秒内），覆盖：

| 测试文件                 | 覆盖内容                                                       |
| ------------------------ | -------------------------------------------------------------- |
| `test_maze.py`           | 墙位对称、两侧一致才可通行、打通幂等、越界与不相邻、序列化异常 |
| `test_generators.py`     | 三种算法 × 6 种尺寸均为完美迷宫、seed 复现、快照重放一致       |
| `test_solvers.py`        | 路径合法、BFS 与 A* 路径等长、无解、起终点重合、越界、死路判定 |
| `test_validate.py`       | 四类缺陷（漏边、缺口、断连、成环）都能被检出                   |
| `test_cli.py`            | generate→solve→validate 全链路、坏数据拒绝、错误输入退出码     |
| `test_tui.py`            | 帧排版、箭头方向、分支连线、空格暂停、输入重输                 |
| `test_disjoint_set.py`   | 并查集合并、路径压缩、分量计数                                 |

**关键结论（均为实跑结果，不是估计）：**

1. 三种生成算法在 1×1、1×6、6×1、2×2、3×7、8×8 六种尺寸下生成的迷宫全部通过四项自检，`passages == n - 1`。
2. 相同 seed 完全复现，不同 seed 结果不同（8×8 下 5 个种子产生了 5 种不同迷宫）。
3. BFS 与 A* 在 3 种生成算法 × 10×10 迷宫上路径长度完全一致。
4. **A\* 的平局策略是被实测数据推动改出来的。** 最初在开阔 10×10 上 A\* 要扩展 100 格（等于全部格子），因为各格的 f = g + h 完全相等，只能按入堆顺序推进，而 BFS 只要 98 格。把平局规则改成"f 相同优先弹出 g 更大（即更深）的节点"后，开阔 10×10 降到 19 格、3×3 降到 5 格（BFS 分别为 98、7）。在完美迷宫上（8×8 / 10×10 / 14×14 各 5 个种子），合计扩展比从 0.923 降到 0.899，但仍有 2 个种子略多于 BFS（最多 1.02）——所以准确说法是"A\* 通常更省"，而不是"A\* 一定更快"。

**性能（70×70 单次生成，`generate()`）：**

| 算法    | 优化前    | 优化后 | 说明                                       |
| ------- | --------- | ------ | ------------------------------------------ |
| DFS     | 590 ms    | 122 ms | 每帧复制 visited 的开销被移除              |
| Prim    | 30,870 ms | 120 ms | 原先每帧复制整个堆与 frontier，退化成 O(n²) |
| Kruskal | 83 ms     | 111 ms | 本来就不复制 visited，差异在误差范围内      |

原因：`generate()` 原先要消费逐帧快照，而每帧复制 `visited`/`frontier` 是 O(n)，全部走完就是 O(n²)；
现在 `generate()` 以 `capture=False` 调用，不再构造快照，回到 O(n)/O(n log n)。

**边界与异常：** 1×1（无通道）、单行/单列、起终点重合、目标不可达、越界坐标、损坏 JSON、非整数墙值均有对应用例；`mazelab solve` 对无解迷宫返回退出码 2，对结构不自洽的输入（如墙位不对称）返回 1 并列出失败项，而不是解出一条穿墙的路径；`validate` 失败返回 1。

**自己复现这些结论**（不需要读测试代码，三条命令即可）：

```powershell
python -m pytest                                    # 期望全部 passed

# 同 seed 必须完全一致：Compare-Object 无输出即为一致
$a = python -m mazelab generate --rows 6 --cols 6 --seed 42
$b = python -m mazelab generate --rows 6 --cols 6 --seed 42
Compare-Object $a $b

# BFS 与 A* 的步数应一致，四项自检应全 PASS
python -m mazelab generate --rows 8 --cols 12 --seed 7 --format json --output tmp.json
python -m mazelab solve --input tmp.json --algorithm bfs
python -m mazelab solve --input tmp.json --algorithm astar
python -m mazelab validate --input tmp.json
```

关于测试阶段修正过的两处问题（A\* 扩展数断言、边界检查用例），见 `docs/DEVLOG.md` 的 M8 节——
两处的错误都在用例里，实现代码未改动。

## 6. 局限与改进

- 当前仅支持完美迷宫生成，尚未支持带环路或障碍的非完美迷宫；
- `generate_steps()` 每帧仍要复制 `visited`/`frontier`，开销随尺寸线性增长；`generate()` 已避开这条路径，但逐步演示在大尺寸（>50×50）下会明显变慢，建议直接调 `generate()`；
- Web 可视化尚未实现，目前只有字符画与 JSON 输出；
- 尚无算法性能对比实验的自动化脚本（第 5 节的耗时与扩展格数都是手工脚本跑的，未纳入 CI）；
- A* 已加平局策略，但启发式仍只有曼哈顿距离，在走廊型迷宫上可用信息有限，可尝试"死路剪除"预处理或更紧的启发式。

## 7. 来源与 AI 使用声明

```text
使用工具：DeepSeek Harness 中的编码智能体（deepseek-flash 模型）
参与环节：方案对比与可行性分析、部分代码编写（core/generators/solvers/cli）、
        测试用例编写、文档中的实测数据采集
本人完成的设计、修改与判断：方案设计，算法思路设计，部分代码编写与修改，项目整体设计与分析，文档编写
验证方法及结果：pytest 全部用例通过；三种生成算法在 6 种尺寸下均通过
          连通性/无环性/墙位对称/边界封闭四项自检；BFS 与 A* 路径长度交叉验证一致
代表性协作案例或记录位置：见 docs/DEVLOG.md（记录了按里程碑的改动与验证过程）
引用与复用的外部资源：除 Python 标准库外未引入运行时依赖；测试依赖 pytest；
          开发中参考了课程讲义中关于栈、队列、优先队列与并查集的常规实现思路
```

## 8. 提交版本与评阅说明

| 项 | 内容 |
| --- | --- |
| 最终提交版本 | `v1.0.0`（Git tag，打在本提交上） |
| 获取对应 commit | `git describe --tags` 或 `git rev-parse "v1.0.0^{commit}"` |
| 仓库地址 | https://github.com/Calmthor/DS_Project （公开仓库，未登录也可浏览与克隆） |
| 版本冻结日期 | 2026-11-22 |
| 本版本验证结果 | `pytest` 全部用例通过；三种生成算法在 6 种尺寸下均通过四项自检；BFS 与 A\* 在 3 种生成算法 × 10×10 的迷宫上路径长度一致 |

评阅者按第 3 节即可复现：`git clone` → 建虚拟环境 → `pip install -e ".[dev]"` → `pytest`。
项目不依赖任何外部服务，除安装依赖外可离线运行；想看算法过程可执行 `mazelab play`。

## 目录结构

```text
DS_Project/
├── src/mazelab/
│   ├── core/
│   │   ├── maze.py            # Maze、Cell、墙位掩码、JSON 与字符画
│   │   ├── snapshot.py        # StepSnapshot 单步快照
│   │   ├── disjoint_set.py    # 并查集
│   │   ├── validate.py        # 四项自检
│   │   └── path.py            # 路径回溯与合法性检查
│   ├── generators/            # dfs.py / prim.py / kruskal.py + 注册表 + _common.py
│   ├── solvers/               # bfs.py / astar.py + 注册表 + _common.py
│   ├── tui.py                 # 交互式演示（配色、逐帧、空格暂停）
│   ├── cli.py                 # 命令行入口
│   └── __main__.py            # python -m mazelab
├── tests/                     # 7 个测试文件
├── examples/                  # 示例迷宫与求解结果
├── docs/                      # DEVLOG 等说明文档
├── README.md
├── LICENSE                    # MIT
├── pyproject.toml
└── .gitignore
```
