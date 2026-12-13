# 最后一发 · Last Chamber 3D

## 下载 Windows 版

**[下载 Windows x64 免安装版（v1.0.0）](https://github.com/Haalandrain/LastChamber/releases/download/v1.0.0/LastChamber3D-Windows-x64.zip)**

1. 下载并完整解压 ZIP。
2. 打开解压后的 `LastChamber3D` 文件夹，双击 `LastChamber3D.exe`。请保留同目录下的 `_internal` 文件夹。

适用于 Windows 10/11 x64，无需安装 Python。

一款用 Python 和 Panda3D 开发的第一人称单人策略游戏。机械庄家坐在实验桌对面。玩家通过桌上的生命监测器、机械计数仪、道具槽和记录终端判断下一步行动。

![运行中的 3D 对局](docs/3D/arena.png)

## 直接运行

在 Windows x64 上双击项目根目录的 `StartGame.cmd`，或运行 `dist/LastChamber3D/LastChamber3D.exe`。分发时请使用 `dist/LastChamber3D-Windows-x64.zip`。完整解压后双击其中的 EXE，同级的 `_internal` 包含 Python、图形引擎和游戏资源。

建议在 Windows 10 或 11 x64 中文环境下使用支持 OpenGL 3.2 和 GLSL 1.50 的显卡驱动。默认窗口为 1280 × 720，按 F11 切换无边框全屏。中文优先使用 Windows 微软雅黑。

## 第一次对局

选择模式和庄家难度后点击「开始对局」。点击红色脉冲盘，再选择「自己」或「庄家」，按 Enter 确认。鼠标右键或 Esc 可取消。点击桌上的实体道具可查看说明并确认使用。点击生命监测器和弹药计数仪可查看特写。

## 源码运行

开发版本使用官方 Windows x64 CPython 3.13。当前工作区可执行 `D:\python\python.exe main.py`。新机器可在项目目录中运行以下 PowerShell 命令。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

游戏会把设置和累计战绩写入 `%LOCALAPPDATA%\LastChamber\profile.json`。沿用旧版战绩，新增的画质选项在首次运行时使用默认值。正在进行的单局仅保存在内存中。

## 文件导航

| 目录或文件 | 用途 |
| --- | --- |
| `main.py` | 游戏入口 |
| `last_chamber/` | 规则、库存、AI、配置与战绩 |
| `last_chamber/three/` | Panda3D 场景、世界空间交互、仪表绘制、菜单和控制器 |
| `assets/models/`、`assets/surface/`、`assets/shaders/`、`assets/audio/` | 原创模型、材质、着色器和音效 |
| `scripts/` | 模型生成与 Windows 构建 |
| `tests/` | 核心规则、3D 渲染、实机性能和免安装包验证 |
| `docs/3D/` | 实际渲染截图和性能原始数据 |

## 项目文档

- [操作说明](docs/操作说明.md)
- [架构与算法](docs/架构与算法.md)
- [素材生成与打包](docs/素材与打包.md)
- [测试与性能报告](docs/测试报告.md)
- [期末项目报告初稿](docs/期末项目报告初稿.md)
- [主菜单截图](docs/3D/menu.png) · [仪表特写](docs/3D/meter.png) · [胜利结算](docs/3D/win.png)

工作区内的 `backup/LastChamber-2D.zip` 是升级前的完整备份，包含原始源码、资源、文档与 2D 版分发包。
