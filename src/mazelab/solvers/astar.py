"""A* 求解器：使用曼哈顿距离启发式，逐步产出 StepSnapshot。

算法：优先队列按 f = g + h 取最小；g 是起点到该格的实际步数，h 是曼哈顿
距离下界。曼哈顿距离在四方向移动、每步代价 1 的无权网格上可采纳且一致，
因此 A* 找到的路径与 BFS 一样短，但扩展的格子通常更少。

平局策略：f 相同的格子很多（开阔区域里整片格子的 f 都可能相等），
此时优先弹出 g 更大的那个，也就是离终点更近的格子。这不会影响正确性
（f 值相同说明都在同一条最优代价线上），但能让搜索直接往终点推进，
而不是按入堆顺序把整片等高区扫完。实测开阔 10×10 的扩展格数由 100 降到 19。

若把堆里的格子记成 (f, -g, 坐标)，同一格可能被 push 多次；
弹出时用 ``closed`` 集合跳过过期条目，保证每格只扩展一次。

课堂对应：优先队列、启发式搜索、可采纳性、平局打破。
"""

from __future__ import annotations

import heapq
from collections.abc import Iterator

from mazelab.core.maze import Maze
from mazelab.core.path import reconstruct_path
from mazelab.core.snapshot import Point, StepSnapshot

from ._common import check_endpoints, collect_path, retire_dead


def manhattan(a: Point, b: Point) -> int:
    """两格之间的曼哈顿距离，作为 A* 的启发函数 h。"""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def solve_steps(
    maze: Maze, start: Point, goal: Point, *, capture: bool = True
) -> Iterator[StepSnapshot]:
    """逐步求解：每次从优先队列取 f 值最小的格子并扩展。

    ``capture=False`` 时只产出最后一帧（``done=True``），不构造中间快照。
    """
    check_endpoints(maze, start, goal)

    if start == goal:
        yield StepSnapshot(
            action="起点即终点",
            current=start,
            visited={start},
            path=[start],
            done=True,
            extra={"expanded": 0},
        )
        return

    g_score: dict[Point, int] = {start: 0}
    parent: dict[Point, Point | None] = {start: None}
    closed: set[Point] = set()
    children: dict[Point, int] = {}     # 每个格子还有几个"没被判定为死路"的子节点
    dead: set[Point] = set()            # 确定走不通的格子（只增不减）
    # 堆元素 (f, -g, 坐标)：f 相同时 -g 更小（即 g 更大）的先出，优先走更深的节点
    heap: list[tuple[int, int, Point]] = [(manhattan(start, goal), 0, start)]

    if capture:
        yield StepSnapshot(
            action=f"起点 {start} 入堆，h={manhattan(start, goal)}",
            current=start,
            structure=[(manhattan(start, goal), start)],
            visited=set(),
            frontier={start},
            extra={"expanded": 0, "route": [start], "dead": set(dead)},
        )

    expanded = 0
    while heap:
        f, _, cur = heapq.heappop(heap)
        if cur in closed:  # 过期条目：该格已用更优的 g 扩展过
            continue
        closed.add(cur)
        expanded += 1

        if cur == goal:
            path = reconstruct_path(parent, goal)
            yield StepSnapshot(
                action=f"扩展到终点 {goal}，路径长度 {len(path)}",
                current=goal,
                structure=[],
                visited=closed,
                path=path,
                done=True,
                extra={
                    "expanded": expanded,
                    "distance": len(path) - 1,
                    "f": f,
                    "route": path,
                    "dead": set(dead),
                },
            )
            return

        for nb in maze.neighbors(cur):
            if nb in closed:
                continue
            tentative = g_score[cur] + 1
            if tentative < g_score.get(nb, 1 << 30):
                old = parent.get(nb)
                if old is not None and old != cur:
                    children[old] = children.get(old, 1) - 1
                g_score[nb] = tentative
                parent[nb] = cur
                children[cur] = children.get(cur, 0) + 1
                heapq.heappush(heap, (tentative + manhattan(nb, goal), -tentative, nb))

        if not capture:
            continue

        # 扩展完再判断死路：没有存活子节点就确定走不通，并沿父链向上传递
        retire_dead(cur, parent=parent, children=children, closed=closed, dead=dead)
        yield StepSnapshot(
            action=f"扩展 {cur}（g={g_score[cur]}, f={f}）",
            current=cur,
            structure=sorted((item[0], item[2]) for item in heap),
            visited=set(closed),
            frontier={item[2] for item in heap},
            extra={
                "expanded": expanded,
                "g": g_score[cur],
                "f": f,
                # 从起点到当前格的父指针链，供可视化区分当前分支与走过的岔路
                "route": reconstruct_path(parent, cur),
                "dead": set(dead),
            },
        )

    yield StepSnapshot(
        action="优先队列为空，终点不可达",
        structure=[],
        visited=set(closed),
        done=True,
        path=[],
        extra={"expanded": expanded},
    )


def solve(maze: Maze, start: Point, goal: Point) -> list[Point] | None:
    """返回最短路径（起点在前），不可达时返回 ``None``。"""
    return collect_path(solve_steps, maze, start, goal)
