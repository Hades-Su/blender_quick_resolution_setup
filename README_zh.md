**Read this in [English(英文版)](https://github.com/Hades-Su/blender_quick_resolution_setup/blob/main/README.md).**

[哔哩哔哩(Bilibili)](https://space.bilibili.com/40026064) [Youtube](https://www.youtube.com/@hadessu)

# Quick Resolution Setup for Blender（快捷关键帧设置工具）

一个用于快捷、自动且方便地调整相机分辨率的 Blender 插件。

懒人插件，在创作的过程中，通常只需要用到个别几个常用的分辨率。

力求尽量让你的手不用在键盘和鼠标之间频繁地来回移动，只需要在鼠标上操作就能完成分辨率设置。

A Blender addon for quick, automatic and easy adjustment of camera resolution.

Lazy plugin, usually only a few common resolutions are needed in the creation process.

Strives to minimize the need for frequent switching between the keyboard and mouse, allowing resolution settings to be completed with just mouse operations.

## 环境

#### 适用版本

Blender v2.79 以及新版本
（适用所有版本）

#### 位置

属性面板 > 输出属性 > （分辨率）格式

## 功能

### 主要功能

#### 1.快速设置分辨率

```
通过选择提前预设好的常用分辨率选项直接设置分辨率，省去在键盘和鼠标之间频繁地来回移动。
```

![image](https://github.com/user-attachments/assets/c2e31070-1e9b-47cf-ab70-3f325a0bbae1)

#### 2.锁定分辨率比例

```
1. 开启分辨率比例X/Y锁定。
2. （可选）在分辨率比例列表中选择一个比例，自动根据锁定项以及比例计算并调整另一项。
3. 当修改分辨率X/Y中的其中一项时，自动根据比例计算并调整另一项（此操作忽略锁定项）。
```

#### 3.分辨率放大/缩小1倍

```
将分辨率放大/缩小1倍。
```

![image](https://github.com/user-attachments/assets/8fba3fdb-fd8f-48a0-a6e2-5ac5768d2e4c)

#### 4.调转分辨率的X和Y值

```
将分辨率的X和Y进行调转，省去手动为它们重新输入数值。
```

![image](https://github.com/user-attachments/assets/e1f23481-9436-44a6-b758-e920095971df)

#### 5.预设列表管理

```
个别用户的日常工作中可能只需要其中某几个预设即可，增加预设管理列表功能
1. 隐藏/显示预设项。
2. 新增/删除自定义预设项（内置预设不可删除，仅可隐藏）。
3. 向上/向下移动调整预设项顺序。
4. 置顶/置底当前选中的预设项。
5. 批量隐藏/显示所有预设项，以及反转所有预设项的显示状态。
6. 删除全部自定义预设项（谨慎操作）。
7. 编辑自定义预设项的名称、分辨率X值/Y值、分辨率X/Y的比例值。
```

### 其他功能（不重要）

#### 1.隐藏/显示作者名称

```
1. 打开偏好设置中的插件面板设置
2. 默认勾选“显示作者名称”，取消勾选则隐藏作者名称。
```

#### 2.在N面板中：隐藏/显示插件 + 显示名称

```
1. 打开偏好设置中的插件面板设置
2. 默认勾选“显示在N面板”，取消勾选则在N面板中隐藏插件。
3. 默认显示名称为”QCR“，可自行修改。
```

#### 3.预设文件保存路径

```
1. 打开偏好设置中的插件面板设置
2. 选择新的“预设文件保存路径”
```

### 后续功能（看情况开发...）

#### 1.导入/导出自定义预设

```
方便预设管理
```
