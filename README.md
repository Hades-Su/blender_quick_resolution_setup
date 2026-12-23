**[中文版(Chinese)](https://github.com/Hades-Su/blender_quick_resolution_setup/blob/main/README_zh.md)看这里.**

[Bilibili(哔哩哔哩)](https://space.bilibili.com/40026064) [Youtube](https://www.youtube.com/@hadessu)

# Quick Resolution Setup for Blender（快捷关键帧设置工具）

A Blender addon for quick, automatic and easy adjustment of camera resolution.

Lazy plugin, usually only a few common resolutions are needed in the creation process.

Strives to minimize the need for frequent switching between the keyboard and mouse, allowing resolution settings to be completed with just mouse operations.

一个用于快捷、自动且方便地调整相机分辨率的 Blender 插件。

懒人插件，在创作的过程中，通常只需要用到个别几个常用的分辨率。

力求尽量让你的手不用在键盘和鼠标之间频繁地来回移动，只需要在鼠标上操作就能完成分辨率设置。

## Environment

#### Applicable Versions

Blender v2.79 and newer
(all version)

#### Location

Properties Panel > Output Properties > (Resolution) Format

## Features

### Main Features

#### 1. Quick Resolution Setting

```
Directly set the resolution by selecting pre-set common resolution options, eliminating the need for frequent switching between the keyboard and mouse.
```

![image](https://github.com/user-attachments/assets/5137e6d4-9dd0-4bb1-83c1-b7e9d9104a3b)

#### 2. Lock Resolution Ratio

```
1. Enable resolution ratio lock.
2. (Optional) Select a ratio from the resolution ratio list; the other value is automatically calculated and adjusted based on the locked item and the ratio.
3. When modifying either the X or Y resolution value, the other value is automatically calculated and adjusted according to the ratio (ignoring the locked item during this operation).
```

#### 3. Resolution Zoom In or Out by 1x

```
Zoom in or out the resolution by 1x.
```

![image](https://github.com/user-attachments/assets/2ce9f9bd-ab2f-4b89-9dec-988996f9108f)

#### 4. Swap Resolution X and Y Values

```
Swap the X and Y values of the resolution, eliminating the need to manually re-enter the values.
```

![image](https://github.com/user-attachments/assets/06d84c05-a0bf-4643-9a81-cc5520743976)

#### 5. Preset List Management

```
Some users may only need a few of the presets in their daily work, so a preset management list is provided.
1. Hide/Show preset items.
2. Add/Delete custom preset items (built-in presets cannot be deleted, only hidden).
3. Move preset items up/down to adjust their order.
4. Move the currently selected preset item to the top/bottom.
5. Batch hide/show all preset items, and invert the visibility of all preset items.
6. Delete all custom preset items (use with caution).
7. Edit the name, resolution X/Y values, and resolution X/Y ratio values of custom preset items.
```

### Other Features (Less Important)

#### 1. Hide/Show Author Name

```
1. Open the plugin panel settings in the preferences
2. "Display Author Name" is checked by default; uncheck it to hide the author name.
```

#### 2. In N-Panel: Hide/Show Plugin + Display Name

```
1. Open the plugin panel settings in the preferences
2. "Show in N-Panel" is checked by default; uncheck it to hide the plugin from the N-Panel.
3. The display name is "QCR" by default and can be customized.
```

#### 3. Preset File Save Path

```
1. Open the plugin panel settings in the preferences
2. Select a new "Preset Save Path"
```

### Future Features (Development as Needed…)

#### 1. Import/Export Custom Presets

```
For easier preset management
```
