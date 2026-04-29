# HRP-BWOA：巨型星座态势感知多约束任务规划

## 一、项目简介

本项目复现论文中的 **HRP-BWOA**（Hybrid Rolling Planning - Binary Whale Optimization Algorithm）算法，用于解决巨型星座态势感知中的多约束任务规划问题。

**核心场景**：用一组**感知卫星**（侦察星）去观测一组**目标卫星**（被侦察的星座），在可见时间窗口、电量、姿态机动、数据处理时间等多种约束下，尽可能多地完成观测任务。

**主要流程**：
1. 生成感知卫星星座和目标卫星星座的轨道参数
2. 采用**滚动时间窗**将长周期仿真切分为多个短窗口
3. 每个窗口内：计算可见窗口 → 三种机制并行任务分配 → BWOA 单星调度 → 重规划
4. 最后用传统方法做对比，生成交互式 HTML 报告

---

## 二、文件说明

### `main.py` — 程序入口
- 创建感知星座和目标星座（Walker-delta 构型）
- 调用 `RollingFramework` 执行 HRP-BWOA 主流程
- 运行传统方法（一次性可见窗口计算 + 时间分配 + BWOA）作为对比
- 调用 `visualization.py` 生成 `report.html`

### `config.py` — 全部可调参数（详见第四节）
所有星座参数、任务约束、BWOA 超参、仿真时长等都在这个文件中集中定义，其他模块通过 `from config import *` 引用。

### `constellation.py` — 星座生成
- 实现 Walker-delta 星座构型生成算法
- 输入：卫星总数、轨道面数、相位因子、轨道高度、倾角、偏心率
- 输出：每颗卫星的轨道六根数（半长轴、偏心率、倾角、RAAN、近地点幅角、平近点角）

### `orbit.py` — 可见窗口计算
- 计算感知卫星与目标卫星之间的可见时间窗口
- 采用暴力搜索：在每个时间步长上计算所有卫星对的 ECI 位置，判断是否在感知距离内
- 同时提供太阳光照窗口计算（`compute_sunlight_windows`）

### `task_model.py` — 任务模型与约束评估
- `MetaTask`：一个可见窗口机会（感知卫星 j 可观测目标 i 的时间段）
- `SatelliteState`：感知卫星的状态（轨道、电量、当前时间）
- `evaluate_sequence`：对任务序列做五大约束检查（时长、电量、姿态机动等）
- `evaluate_binary_solution`：对 BWOA 输出的 0/1 向量做适应度评估

### `task_assignment.py` — 多机制任务分配
- `assign_by_time`（时间分配）：每个目标分配给可见窗口开始最早的卫星
- `assign_by_conflict`（冲突度分配）：每个目标分配给可见窗口冲突最小的卫星
- `assign_by_opportunity`（机会度分配）：每个目标分配给总可见时间最长的卫星
- `run_parallel`：三种机制并行执行，自动选择任务数最多的结果

### `bwoa.py` — 二进制鲸鱼优化算法（BWOA）
- `BWOA_Scheduler`：对单颗卫星的任务序列做 0/1 选择（1=执行，0=跳过）
- 使用 S 形传递函数将连续鲸鱼位置转为二进制向量
- 约束检查：任务时长 ≥ D_MIN、电量 ≥ E_MIN、时间间隔 ≥ T_DATA_PROCESS
- `bwoa_single_satellite_scheduling`：便捷封装函数

### `rolling_framework.py` — 滚动规划框架
- 将总仿真时间切分为多个滚动窗口
- 每窗口内：计算可见窗口 → 任务分配 → BWOA 调度 → 重规划
- 维护已完成目标集合和卫星状态（含电量），窗口间电量重置为满电
- 仅窗口 1 调用插入重调度（`insertion_rescheduling`），所有窗口均调用全量重调度（`full_rescheduling`）

### `replanning.py` — 重规划策略
- `insertion_rescheduling`（插入重调度）：将未分配任务插入到已有调度中（不重新运行 BWOA，只检查时间缝隙和电量）
- `full_rescheduling`（全量重调度）：将未分配任务加入卫星任务池，重新运行 BWOA 整体优化。通过贪心策略，只有提升总完成数时才接受新方案

### `utils.py` — 轨道力学与坐标变换
- `eci_from_oe`：轨道六根数 → ECI 地心惯性坐标系位置/速度（牛顿法解开普勒方程）
- `j2_rates`：J2 摄动的长期漂移率（RAAN、近地点、平近点角）
- `eci_at_time`：任意时刻的 ECI 位置/速度（含 J2 摄动）
- `earth_shadow`：圆柱阴影模型判断卫星是否处于阳光照射下
- `sun_position_eci`：太阳在 ECI 中的近似位置
- `attitude_maneuver_angle`：卫星指向两个目标的姿态机动角度（论文 Eq.9）
- `attitude_maneuver_time`：姿态机动所需时间（论文 Eq.10）

### `visualization.py` — HTML 报告生成
- 使用 Plotly 生成交互式图表
- 图表 1：每窗口任务完成数、累计完成数、覆盖率变化曲线
- 图表 2：HRP-BWOA 与传统方法对比（任务数 + 运行时间）
- 同时输出统计表格，包含每窗口的最佳分配机制

---

## 三、两个星座说明

### 感知卫星星座（我方侦察星）

| 参数 | 值 | 含义 |
|------|-----|------|
| 轨道高度 | 490 km | 低地球轨道 |
| 轨道倾角 | 43.0° | 中等倾角 |
| 卫星总数 | 99 颗 | |
| 轨道面数 | 33 个 | |
| 每面卫星数 | 3 颗 | 33 × 3 = 99 |
| 相位因子 | 1 | Walker-delta 构型 |
| 偏心率 | 0 | 近圆轨道 |
| 感知距离 | 350 km | 最大可探测距离 |

这是一个 Walker-delta 构型的低轨星座，均匀分布在 33 个轨道面上，用于对目标星座进行侦察观测。

### 目标卫星星座（被侦察星，Starlink V1.5 近似）

| 参数 | 值 | 含义 |
|------|-----|------|
| 轨道高度 | 540 km | 略高于感知星 |
| 轨道倾角 | 53.2° | Starlink 典型倾角 |
| 卫星总数 | 1400 颗 | 近似 Starlink 规模 |
| 轨道面数 | 40 个 | |
| 每面卫星数 | 35 颗 | 40 × 35 = 1400 |
| 相位因子 | 1 | Walker-delta 构型 |
| 偏心率 | 0 | 近圆轨道 |

论文原文使用真实 Starlink TLE 数据（过滤后 1397 颗），本项目用 Walker-delta 构型近似替代，便于复现。

---

## 四、可调参数说明（`config.py`）

### 4.1 星座参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `SENSING_ALTITUDE_KM` | 490.0 | 感知卫星轨道高度（km） |
| `SENSING_INCLINATION_DEG` | 43.0 | 感知卫星轨道倾角（度） |
| `SENSING_TOTAL_SATS` | 99 | 感知卫星总数 |
| `SENSING_PLANES` | 33 | 感知卫星轨道面数 |
| `SENSING_PHASE_FACTOR` | 1 | 感知星座 Walker 相位因子（0 ~ P-1） |
| `SENSING_ECCENTRICITY` | 0.0 | 感知卫星偏心率 |
| `TARGET_ALTITUDE_KM` | 540.0 | 目标卫星轨道高度（km） |
| `TARGET_INCLINATION_DEG` | 53.2 | 目标卫星轨道倾角（度） |
| `TARGET_TOTAL_SATS` | 1400 | 目标卫星总数 |
| `TARGET_PLANES` | 40 | 目标卫星轨道面数 |
| `TARGET_PHASE_FACTOR` | 1 | 目标星座 Walker 相位因子 |
| `TARGET_ECCENTRICITY` | 0.0 | 目标卫星偏心率 |

> **注意**：卫星总数必须能被轨道面数整除，否则 `constellation.py` 会报错。

### 4.2 任务约束参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `D_MIN` | 10.0 | 最小观测时长（秒），低于此值的窗口会被丢弃 |
| `E_PER_TASK` | 0.1 | 每次观测消耗的电量（归一化，1.0 = 满电） |
| `E_MIN` | 0.2 | 最低电量阈值，低于此值无法执行任务 |
| `T_SUN_CHARGE` | 3600.0 | 充满电所需阳光照射时间（秒） |
| `T_DATA_PROCESS` | 120.0 | 每次观测后数据处理所需最小间隔（秒） |

### 4.3 姿态机动参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `OMEGA_MAX` | 1.0 | 最大姿态角速度（度/秒） |
| `J_INERTIA` | 15.0 | 卫星转动惯量 |
| `T_MAX_TORQUE` | 0.2 | 最大力矩 |

### 4.4 BWOA 算法参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `BWOA_POPULATION` | 50 | 鲸鱼种群大小 |
| `BWOA_ITERATIONS` | 10 | BWOA 迭代次数 |
| `BWOA_PI` | 0.5 | 包围猎物 vs 气泡网攻击的概率阈值 |
| `BWOA_B` | 1.0 | 气泡网攻击螺旋形状常数 |

### 4.5 仿真参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `ROLLING_WINDOW_HOURS` | 1.6 | 每个滚动窗口时长（小时） |
| `TOTAL_SIM_HOURS` | 12.0 | 总仿真时长（小时） |
| `NUM_ROLLING_WINDOWS` | 7 | 滚动窗口数量（论文要求 7 × 1.6h ≈ 11.2h ≤ 12h） |
| `TIME_STEP` | 15.0 | 可见窗口计算的时间步长（秒），越大越快但精度越低 |
| `SENSING_RANGE_KM` | 350.0 | 感知载荷最大探测距离（km） |

### 4.6 地球与轨道常数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `EARTH_RADIUS_KM` | 6371.0 | 地球半径（km） |
| `EARTH_MU` | 398600.4418 | 地球引力常数 μ |
| `EARTH_J2` | 1.08262668e-3 | J2 摄动系数 |

---

## 五、运行方式

### 安装依赖

```bash
pip install numpy tqdm plotly
```

### 运行仿真

```bash
python main.py
```

程序会依次输出：
1. 星座生成信息
2. 每个滚动窗口的进度（可见窗口计算 → 任务分配 → BWOA 调度 → 重规划）
3. 传统方法对比结果
4. HTML 报告生成路径

### 输出文件

- `report.html`：交互式 HTML 报告，包含：
  - 每窗口任务完成数柱状图
  - 累计完成数变化曲线
  - 覆盖率变化曲线
  - HRP-BWOA 与传统方法对比图
  - 统计表格

---

## 六、常见调整场景

| 目标 | 修改方式 |
|------|----------|
| 加速仿真 | 增大 `TIME_STEP`（如 30s），减少 `BWOA_ITERATIONS`（如 3~5），减少 `TARGET_TOTAL_SATS` |
| 提高精度 | 减小 `TIME_STEP`（如 5s），增大 `BWOA_POPULATION` 和 `BWOA_ITERATIONS` |
| 模拟更长周期 | 增大 `TOTAL_SIM_HOURS` 和 `NUM_ROLLING_WINDOWS` |
| 改变星座规模 | 调整 `*_TOTAL_SATS`、`*_PLANES`、`*_SATS_PER_PLANE`（注意整除约束） |
| 改变感知能力 | 调整 `SENSING_RANGE_KM`（探测距离越大，可见窗口越多） |
| 调整任务约束 | 修改 `D_MIN`、`E_PER_TASK`、`E_MIN`、`T_DATA_PROCESS` |
