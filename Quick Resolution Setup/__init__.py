'''
Copyright (C) 2018 苏冥 (Hades Su)

Created by 苏冥(Hades Su)

    This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''

bl_info = {
    "name": "Quick Resolution Setup",
    "author": "苏冥(Hades Su)",
    "version": (2, 0, 0),
    "blender": (2, 80, 0),
    "category": "Render",
    # "wiki_url": "",  # 插件的文档URL
    "doc_url": "https://github.com/Hades-Su/blender_quick_resolution_setup",
    "tracker_url": "https://github.com/Hades-Su/blender_quick_resolution_setup/issues",  # 插件的bug跟踪URL
    "description": "Adjust camera resolution quickly, automatically and easily.",
    "location": "Properties > Render > Format",
}

import bpy
import math
import sys
from . import addon_prefs, translation, preset_management


# 可用
# 在【输出属性】面板的【格式】子面板中添加子面板

# v4
"""
1.监听参数变化的方式从bpy.app.handlers改成bpy.msgbus
# bpy.app.handlers.depsgraph_update_post.append(qcr_update_resolution)
# subscribe_to = bpy.types.Scene, "qcr_lock_proportion"
subscribe_to = bpy.types.RenderSettings, "resolution_x"
bpy.msgbus.subscribe_rna(
    key=subscribe_to,
    owner=object(),
    args=(),
    notify=qcr_update_select,
)
2.判断选项是否为default，是则跳过
3.将属性都收入PropertyGroup
4.修复消息订阅与下拉框选中事件之间形成的死循环BUG
5.增加N面板
6.增加预设管理列表
"""

# 两种模式
# 1.设置分辨率比例：基于x将y的值设置为指定比例，也就是按比例设置，比如原来16x15，要设置为16:9，那么就是将y设置为9
# 2.设置分辨率尺寸(大小)：另一个就是固定分辨率，按钮是16:9，那么不管x和y是多少，都设置为1920x1080

# =========================================================

# -- 初始化下拉框内容 [["Group Name", [((1920, 1080), ("1920x1080", "1920x1080", "...")), ...], ...]
# -> [(值, (键, 名, 描述))]

# 下拉框"分辨率格式"选项列表内容
qcr_resolution_items = [
    # ["", [
    #     (None, ("default1", "Select Format", "")),
    #     None,
    #     (None, ("default2", "Select Format", "")),
    # ]], 
    # ["Default", [
    #     (None, ("default", "Select Format", "")),
    # ]], 
    ["Custom Format", [  # 选项分组名称：自定义格式
        (None, ("default", "Select Format", "")),
    ]], 
    ["Common Format", [  # 选项分组名称：常用的格式
        ((640, 360), ("640x360", "H: 640 x 360 (360P)", "360p is a common format for low-resolution video, often used for web videos and mobile devices.")), 
        ((720, 480), ("720x480", "H: 720 x 480 (480P)", "480p is a common resolution for standard definition video.")), 
        ((1280, 720), ("1280x720", "H: 1280 x 720 (720P)", "720p, also known as 720i, is the standard resolution for high definition, suitable for small displays such as mobile phones and tablets.")), 
        ((1920, 1080), ("1920x1080", "H: 1920 x 1080 (1080P)", "1080p, also known as 1080i, is the standard resolution of Full HD and is the most widely used, suitable for most computer monitors and TVs.")), 
        ((2560, 1440), ("2560x1440", "H: 2560 x 1440 (2K)", "1440p, also known as 2k, is a resolution between 1080p and 4K, suitable for professional users to perform fine processing of graphics and video content, while also providing an excellent gaming experience.")),
        ((3840, 2160), ("3840x2160", "H: 3840 x 2160 (4K)", "2160p, also known as 4k, is the standard resolution for ultra-high definition and is widely used in fields such as professional graphic design, video editing, and high-definition movies.")),
        ((5120, 2880), ("5120x2880", "H: 5120 x 2880 (5K)", "5K is suitable for fields such as professional graphic design, video editing and photography, providing higher image quality and detail performance than 4K.")), 
        ((7680, 4320), ("7680x4320", "H: 7680 x 4320 (8K)", "8K is the current highest resolution display standard, suitable for experimental purposes and high-end applications, providing extremely high image quality‌.")), 
        None,
        ((360, 640), ("360x640", "V: 360 x 640", "")), 
        ((480, 720), ("480x720", "V: 480 x 720", "")), 
        ((720, 1280), ("720x1280", "V: 720 x 1280", "")), 
        ((1080, 1448), ("1080x1448", "V: 1080 x 1448", "")), 
        ((1080, 1920), ("1080x1920", "V: 1080 x 1920", "")),  # 1080p通常指的是1920x1080的分辨率，因为这种分辨率下的视频具有宽屏效果，且像素数较高，能够提供清晰、细腻的画质。1080x1920的分辨率通常被称为“竖屏1080p”或“1080p竖屏”，以区别于传统的1920x1080宽屏1080p分辨率。
        None,
        ((100, 100), ("100x100", "S: 100 x 100", "")), 
        ((512, 512), ("512x512", "S: 512 x 512", "It is commonly used in areas such as video generation and editing, super-resolution video enhancement, etc. in generative video tools.")), 
        ((1024, 1024), ("1024x1024", "S: 1024 x 1024", "Commonly used in areas such as generative video tools, ultra-high-definition video applications, infrared thermal imagers, convolutional neural network applications, and full-body image generation.")), 
    ]], 
    ["Uncommon Format", [  # 选项分组名称：不常用的格式
        ((1998, 1080), ("1998x1080", "H: 1998 x 1080", "")), 
        ((2534, 1080), ("2534x1080", "H: 2534 x 1080", "")), 
        ((1920, 960), ("1920x960", "H: 1920 x 960", "For editing monoscopic equirectangular VR files in 1920h x 960v 2:1 video format.")), 
        ((3840, 1920), ("3840x1920", "H: 3840 x 1920", "For editing monoscopic equirectangular VR files in 3840h x 1920v 2:1 video format.")), 
        ((4096, 2048), ("4096x2048", "H: 4096 x 2048", "For editing monoscopic equirectangular VR files in 4096h x 2048v 2:1 video format.")), 
        ((4096, 2304), ("4096x2304", "H: 4096 x 2304", "For editing stereographic VR files in 4096h x 2304v 16:9 video format.")), 
        ((8192, 4096), ("8192x4096", "H: 8192 x 4096", "For editing monoscopic equirectangular VR files in 8192h x 4096v 2:1 video format.")), 
        None,
        ((640, 853), ("640x853", "V: 640x853", "")), 
        ((1080, 1448), ("1080x1448", "V: 1080 x 1448", "")), 
        ((1080, 2338), ("1080x2338", "V: 1080 x 2338", "")), 
        None,
        ((2048, 2048), ("2048x2048", "S: 2048 x 2048", "For editing stereographic VR files in 2048h x 2048v 1:1 video format.")), 
        ((2880, 2880), ("2880x2880", "S: 2880 x 2880", "For editing stereographic VR files in 2880h x 2880v 1:1 video format.")), 
        ((4096, 4096), ("4096x4096", "S: 4096 x 4096", "For editing stereographic VR files in 4096h x 4096v 1:1 video format.")), 
        ((6144, 6144), ("6144x6144", "S: 6144 x 6144", "For editing stereographic VR files in 6144h x 6144v 1:1 video format.")), 
        ((8192, 8192), ("8192x8192", "S: 8192 x 8192", "For editing stereographic VR files in 8192h x 8192v 1:1 video format.")), 
    ]], 
]
# 下拉框"分辨率比例"选项列表内容
qcr_proportion_items = [
    ["Custom Proportion", [  # 选项分组名称：自定义比例
        (None, ("default", "Custom", "")),
    ]], 
    ["Common Proportion", [  # 选项分组名称：常用的比例
        ((1, 1), ("1x1", "1 : 1", "Square ratio, suitable for icons, logos, social media avatars, etc. Common resolution formats: 100x100, 512x512, 1024x1024.")),
        None,
        ((2, 3), ("2x3", "2 : 3", "Portrait ratio, suitable for mobile phone photography, social media vertical video and other scenes. Common resolution formats: 640x960, 1080x1620, 1280x1920.")),
        ((3, 4), ("3x4", "3 : 4", "Portrait ratio, suitable for mobile phone photography, social media vertical video and other scenes. Common resolution formats: 640x853, 1080x1448, 1280x1707.")),
        ((9, 16), ("9x16", "9 : 16", "Vertical screen ratio, suitable for scenes such as mobile phone videos and social media vertical screen videos. Common resolution formats: 1080x1920, 1280x2272, 1440x2560.")),
        None,
        ((4, 3), ("4x3", "4 : 3", "Horizontal screen ratio, suitable for computer monitors, TV programs, slides, etc. Common resolution formats: 1024x768, 1280x960, 1600x1200.")),
        ((16, 9), ("16x9", "16 : 9", "Horizontal screen ratio, suitable for movies, TV shows, computer monitors, smart phones, etc. Common resolution formats: 1280x720, 1920x1080, 2560x1440.")),
        ((21, 9), ("21x9", "21 : 9", "Ultra-wide screen ratio, suitable for movies, games, professional displays, etc. Common resolution formats: 2560x1080, 3440x1440, 3840x1600.")),
    ]], 
    ["Uncommon Proportion", [  # 选项分组名称：不常用的比例
        ((1, 2), ("1x2", "1 : 2", "Long strip ratio, suitable for banner ads, web design and other scenarios. Common resolution formats: 100x200, 200x400, 500x1000.")),
        ((1, 3), ("1x3", "1 : 3", "Long strip ratio, suitable for banner ads, web design and other scenarios. Common resolution formats: 100x300, 200x600, 500x1500.")),
        ((9, 14), ("9x14", "9 : 14", "Vertical screen ratio, suitable for scenes such as mobile phone videos and social media vertical screen videos. Common resolution formats: 1080x1680, 1280x1920, 1440x2240.")),
        ((9, 21), ("9x21", "9 : 21", "Ultra-wide screen ratio, suitable for movies, games, professional displays, etc. Common resolution formats: 1920x4320, 2560x5760, 3840x8640.")),
        None,
        ((2, 1), ("2x1", "2 : 1", "Long strip ratio, suitable for banner ads, web design and other scenarios. Common resolution formats: 200x100, 400x200, 1000x500.")),
        ((3, 1), ("3x1", "3 : 1", "Long strip ratio, suitable for banner ads, web design and other scenarios. Common resolution formats: 300x100, 600x200, 1500x500.")),
        ((3, 2), ("3x2", "3 : 2", "Vertical screen ratio, suitable for mobile phone photography, social media vertical screen video and other scenes. Common resolution formats: 640x960, 1080x1440, 1280x1920.")),
        ((5, 4), ("5x4", "5 : 4", "Horizontal screen ratio, suitable for computer monitors, TV programs, slides, etc. Common resolution formats: 800x640, 1280x1024, 1600x1280.")),
        ((14, 9), ("14x9", "14 : 9", "Ultra-wide screen ratio, suitable for movies, games, professional displays, etc. Common resolution formats: 1920x1080, 2560x1440, 3840x2160.")),
        ((16, 10), ("16x10", "16 : 10", "Ultra-wide screen ratio, suitable for movies, games, professional displays, etc. Common resolution formats: 1280x800, 1600x1000, 2560x1600.")),
        None,
        ((1.850000023841858, 1), ("1.85x1", "1.85 : 1", "")),  # 1998x1080
        ((2.333333333333333, 1), ("4.5k", "4.5k (2.33 : 1)", "2.3333~x1")), 
        ((2.3462962962962962962962962962963, 1), ("2.35x1", "2.35 : 1", "")),  # 2534x1080
        ((2.390000104904175, 1), ("2.39x1", "2.39 : 1", "")),
        ((1, 2.1648148148148148148148148148148), ("1x2.16", "5.8''", "")),  # 1080x2338
    ]], 
]

# -- 转换结构
# 转成符合EnumProperty的结构 [("", "Group Name", ""), ("1920x1080", "H: 1920 x 1080 (1080P)", "1080p, also known ..."), None, ...]

# 分辨率格式选项列表
qcr_resolution_setup_items = [item[1] if item else None for group_items in qcr_resolution_items if group_items[0] != "Custom Format" for item in group_items[1]]

# 分辨率比例选项列表
qcr_proportion_select_items = [item[1] if item else None for group_items in qcr_proportion_items if group_items[0] != "Custom Proportion" for item in group_items[1]]

# -- 转换结构
# 将所有非None选项的值都筛选出来 {"default": None, "1920x1080": (1920, 1080), ...}
qcr_resolution_options = {item[1][0]: item[0] for group_items in qcr_resolution_items for item in group_items[1] if item}
qcr_proportion_options = {item[1][0]: item[0] for group_items in qcr_proportion_items for item in group_items[1] if item}
preset_management.init(qcr_resolution_items, qcr_proportion_items)
# 保留原有的预设键名、显示名称和小数比例精度。
# 初始化历史分辨率及比例记录
qcr_pre_px = 0
qcr_pre_py = 0
qcr_aspect_ratio = 0.0

# =========================================================

# -- 消息订阅 --


def _qcr_sync_presets(*_args):
    if not isinstance(bpy.data, bpy.types.BlendData):
        return
    for scene in bpy.data.scenes:
        if getattr(scene, "qcr_properties", None) is not None:
            preset_management._restore_scene(scene)
            preset_management.select_default_from_resolution(scene)


def _qcr_delayed_sync():
    """注册完成后再填充当前场景的预设。"""
    _qcr_sync_presets()
    return None


# 订阅分辨率消息

def subscribe_to_resolution(prop_name, notify, args=()):
    key = (bpy.types.RenderSettings, prop_name)
    bpy.msgbus.subscribe_rna(
        key=key,
        owner=bpy.app.driver_namespace.setdefault('qcr_resolution_subscriptions', object()),
        args=args,
        notify=notify,
    )


def unsubscribe_to_resolution():
    owner = bpy.app.driver_namespace.pop('qcr_resolution_subscriptions', None)
    if owner is not None:
        bpy.msgbus.clear_by_owner(owner)


def _proportion_mode(props):
    return bool(props.qcr_lock_resolution_x or props.qcr_lock_resolution_y)


def _push_setting_locks(props):
    props['_qcr_setting_locks'] = props.get('_qcr_setting_locks', 0) + 1


def _pop_setting_locks(props):
    count = props.get('_qcr_setting_locks', 0) - 1
    if count > 0:
        props['_qcr_setting_locks'] = count
    elif '_qcr_setting_locks' in props:
        del props['_qcr_setting_locks']

def _qcr_parameters(scene):
    key = scene.as_pointer()
    x, y, ratio = qcr_pre_px_py.get(key, (0, 0, 0.0))
    props = scene.qcr_properties
    if _proportion_mode(props) and (not ratio or (x, y) != (qcr_pre_px, qcr_pre_py)):
        ratio = qcr_aspect_ratio
    qcr_pre_px_py[key] = (x, y, ratio)
    return x, y, ratio


def qcr_update_select():
    render = bpy.context.scene.render
    if render.resolution_x > 65535 or render.resolution_y > 65535:
        return
    _qcr_resolution_changed()


def _qcr_resolution_changed():
    scene = bpy.context.scene
    props = scene.qcr_properties
    prev_x, prev_y, prev_aspect = _qcr_parameters(scene)
    render = scene.render
    x, y = render.resolution_x, render.resolution_y

    if _proportion_mode(props):
        if prev_aspect and x != prev_x and y == prev_y:
            y = math.ceil(x / prev_aspect)
            render.resolution_y = y
            qcr_pre_px_py[scene.as_pointer()] = (x, y, prev_aspect)
        elif prev_aspect and x == prev_x and y != prev_y:
            x = math.ceil(y * prev_aspect)
            render.resolution_x = x
            qcr_pre_px_py[scene.as_pointer()] = (x, y, prev_aspect)
    elif x != prev_x or y != prev_y:
        qcr_pre_px_py[scene.as_pointer()] = (x, y, 0.0)
        name = f'{x}x{y}'
        row = preset_management._find(props, 'resolutions', name)
        target = name if preset_management._visible(row) else 'default'
        if props.qcr_resolution_setup != target:
            props.qcr_resolution_setup = target


def qcr_update_proportion_select(self, context):
    if not preset_management._is_owner(self) or isinstance(self, bpy.types.Scene):
        return
    if preset_management._is_quiet(self):
        return

    row = preset_management._find(self, 'proportions', self.qcr_proportion_select)
    if not preset_management._visible(row):
        return

    w, h = row.ratio
    if not w or not h:
        return

    global qcr_aspect_ratio
    qcr_aspect_ratio = w / h

    scene = self.id_data
    if not isinstance(scene, bpy.types.Scene):
        scene = bpy.context.scene

    render = scene.render
    lock_x, lock_y = self.qcr_lock_resolution_x, self.qcr_lock_resolution_y

    if lock_x and not lock_y:
        x = render.resolution_x
        y = math.ceil(x / qcr_aspect_ratio)
        qcr_pre_px_py[scene.as_pointer()] = (x, y, qcr_aspect_ratio)
        render.resolution_y = y

    elif lock_y and not lock_x:
        y = render.resolution_y
        x = math.ceil(y * qcr_aspect_ratio)
        qcr_pre_px_py[scene.as_pointer()] = (x, y, qcr_aspect_ratio)
        render.resolution_x = x

    scene.update_tag()


def qcr_update_resolution_setup(self, context):
    if not preset_management._is_owner(self) or isinstance(self, bpy.types.Scene):
        return
    if preset_management._is_quiet(self):
        return

    row = preset_management._find(self, 'resolutions', self.qcr_resolution_setup)
    if not preset_management._visible(row):
        return

    scene = self.id_data
    if not isinstance(scene, bpy.types.Scene):
        scene = bpy.context.scene

    x, y = row.value
    scene.render.resolution_x = x
    scene.render.resolution_y = y
    qcr_pre_px_py[scene.as_pointer()] = (
        x, y, qcr_aspect_ratio if _proportion_mode(self) else 0.0
    )
    scene.update_tag()


def _is_applied(props, kind, key):
    field = 'qcr_resolution_setup' if kind == 'resolutions' else 'qcr_proportion_select'
    return key != 'default' and not preset_management._is_quiet(props) and getattr(props, field) == key


def _apply_row(scene, kind, key):
    props = scene.qcr_properties
    if preset_management._is_quiet(props) or not _is_applied(props, kind, key):
        return
    if kind == 'resolutions':
        qcr_update_resolution_setup(props, None)
    else:
        qcr_update_proportion_select(props, None)
        if _proportion_mode(props):
            qcr_update_select()


def _qcr_apply_row(scene, kind, key):
    _apply_row(scene, kind, key)


def _qcr_after_hide(props, kind, key):
    global qcr_aspect_ratio
    scene = props.id_data
    field = 'qcr_resolution_setup' if kind == 'resolutions' else 'qcr_proportion_select'
    if kind == 'proportions':
        scene['_qcr_removed_aspect'] = _qcr_field_aspect(props, key)
        props['_qcr_quiet'] = True
        try:
            props.qcr_proportion_select = 'default'
        finally:
            del props['_qcr_quiet']
        if _proportion_mode(props):
            qcr_aspect_ratio = scene.get('_qcr_removed_aspect', 0.0)
            qcr_pre_px_py[scene.as_pointer()] = (
                scene.render.resolution_x,
                scene.render.resolution_y,
                qcr_aspect_ratio,
            )
    elif not _proportion_mode(props) and getattr(props, field) == key:
        props.qcr_resolution_setup = 'default'
        qcr_update_select()


def _qcr_after_remove(scene, kind, key):
    global qcr_aspect_ratio
    props = scene.qcr_properties
    removed_aspect = scene.get('_qcr_removed_aspect', 0.0) or _qcr_field_aspect(props, key)
    props['_qcr_quiet'] = True
    try:
        if kind == 'proportions':
            render = scene.render
            x, y = render.resolution_x, render.resolution_y
            if _proportion_mode(props):
                if not removed_aspect:
                    removed_aspect = qcr_aspect_ratio
                qcr_pre_px_py[scene.as_pointer()] = (x, y, removed_aspect)
                if removed_aspect:
                    qcr_aspect_ratio = removed_aspect
            props.qcr_proportion_select = 'default'
        else:
            props.qcr_resolution_setup = 'default'
            if not _proportion_mode(props):
                qcr_update_select()
    finally:
        del props['_qcr_quiet']


def _qcr_field_aspect(props, key):
    if key == 'default':
        return qcr_aspect_ratio
    row = preset_management._find(props, 'proportions', key)
    return row.ratio[0] / row.ratio[1] if row is not None else 0.0


def _setting_locks(props):
    return bool(props.get('_qcr_setting_locks', 0))


def qcr_check_lock_proportion(self, context):
    _qcr_lock_changed(self, self.id_data)


def _qcr_lock_changed(props, scene):
    global qcr_aspect_ratio
    render = scene.render

    if _proportion_mode(props):
        x, y = render.resolution_x, render.resolution_y
        qcr_aspect_ratio = x / y if y else 0.0
        qcr_pre_px_py[scene.as_pointer()] = (x, y, qcr_aspect_ratio)
    else:
        qcr_pre_px_py[scene.as_pointer()] = (0, 0, 0.0)

    if not _setting_locks(props):
        preset_management.select_default_from_resolution(scene)

    _tag_redraw_all_areas()


def qcr_check_lock_resolution_x(self, context):
    props = self.id_data.qcr_properties
    _push_setting_locks(props)
    try:
        if props.qcr_lock_resolution_x and props.qcr_lock_resolution_y:
            props.qcr_lock_resolution_y = False
    finally:
        _pop_setting_locks(props)
    _qcr_lock_changed(props, self.id_data)


def qcr_check_lock_resolution_y(self, context):
    props = self.id_data.qcr_properties
    _push_setting_locks(props)
    try:
        if props.qcr_lock_resolution_y and props.qcr_lock_resolution_x:
            props.qcr_lock_resolution_x = False
    finally:
        _pop_setting_locks(props)
    _qcr_lock_changed(props, self.id_data)


def _qcr_set_resolution_name(prop, name):
    prop.qcr_resolution_setup = name


def _qcr_set_proportion_name(prop, name):
    prop.qcr_proportion_select = name


class QCR_Properties(bpy.types.PropertyGroup):
    qcr_resolution_setup: bpy.props.EnumProperty(name='Setup Resolution', items=preset_management._enum, default=0, update=qcr_update_resolution_setup)
    qcr_proportion_select: bpy.props.EnumProperty(name='Select Proportion', items=preset_management._ratio_enum, default=0, update=qcr_update_proportion_select)
    resolutions: bpy.props.CollectionProperty(type=preset_management.QCR_ResolutionItem)
    proportions: bpy.props.CollectionProperty(type=preset_management.QCR_ProportionItem)
    resolution_list_index: bpy.props.IntProperty(default=0, min=-1, options={'SKIP_SAVE'})
    proportion_list_index: bpy.props.IntProperty(default=0, min=-1, options={'SKIP_SAVE'})
    qcr_lock_proportion: bpy.props.BoolProperty(name='Lock', default=False, update=qcr_check_lock_proportion)
    qcr_lock_resolution_x: bpy.props.BoolProperty(name='X', default=False, update=qcr_check_lock_resolution_x)
    qcr_lock_resolution_y: bpy.props.BoolProperty(name='Y', default=False, update=qcr_check_lock_resolution_y)



qcr_npanel_preset_classes = (preset_management.QCR_ResolutionListPanel, preset_management.QCR_ProportionListPanel)
_qcr_npanel_registered = False
_qcr_npanel_registered_classes = []
_qcr_panel_instances = {}
qcr_pre_px_py = {}


def _remember_scene(scene):
    qcr_pre_px_py[scene.as_pointer()] = (0, 0, 0.0)


def _callback_scene():
    scene = bpy.context.scene
    qcr_pre_px_py.setdefault(scene.as_pointer(), (0, 0, 0.0))
    return scene


# 订阅分辨率消息
class QCR_ButtonOperator(bpy.types.Operator):
    bl_idname = "qcr.render_format_setup"
    bl_label = "Render Format Setup"
    bl_description = ""
    bl_options = {"REGISTER", "UNDO"}

    mode: bpy.props.IntProperty()

    def execute(self, context):
        global qcr_aspect_ratio

        qcr_px = context.scene.render.resolution_x
        qcr_py = context.scene.render.resolution_y

        # print(context.scene.render.resolution_x, context.scene.render.resolution_y)
        if self.mode == 1:  # 调换
            context.scene.render.resolution_x = qcr_py
            context.scene.render.resolution_y = qcr_px

            # 判断是否处于锁定比例状态下
            if _proportion_mode(context.scene.qcr_properties):
                # -- 如果处于锁定比例的状态下，调换之后也要重新计算比例
                qcr_aspect_ratio = qcr_py / qcr_px
                # -- 如果处于锁定比例的状态下，调换之后也要重新更新下拉框选项
                # 获取当前分辨率的(最大)公约数 1920x1080的公约数是120，也就是1920/120=16、1080/120=9，所以最小比例是16x9
                qcr_pxpy_gcd = math.gcd(qcr_py, qcr_px)
                qcr_axay = f"{int(qcr_py / qcr_pxpy_gcd)}x{int(qcr_px / qcr_pxpy_gcd)}"  # e.g.9x16
                qcr_pre_px_py[context.scene.as_pointer()] = (qcr_py, qcr_px, qcr_aspect_ratio)
                if qcr_axay in qcr_proportion_options.keys():
                    preset_management._refresh_menu(context.scene.qcr_properties, "proportions")
                    if preset_management._visible(preset_management._find(context.scene.qcr_properties, "proportions", qcr_axay)):
                        _qcr_set_proportion_name(context.scene.qcr_properties, qcr_axay)
                    else:
                        _qcr_set_proportion_name(context.scene.qcr_properties, 'default')
            else:
                # 根据"当前分辨率"更新格式下拉框选项
                qcr_pre_px_py[context.scene.as_pointer()] = (qcr_py, qcr_px, 0.0)
                qcr_pxpy = f"{qcr_py}x{qcr_px}"  # e.g.640x360
                preset_management._refresh_menu(context.scene.qcr_properties, "resolutions")
                if preset_management._visible(preset_management._find(context.scene.qcr_properties, "resolutions", qcr_pxpy)):
                    _qcr_set_resolution_name(context.scene.qcr_properties, 'default')
                else:
                    _qcr_set_resolution_name(context.scene.qcr_properties, qcr_pxpy)
        elif self.mode == 2:  # 缩小
            context.scene.render.resolution_x = math.ceil(qcr_px / 2)
            context.scene.render.resolution_y = math.ceil(qcr_py / 2)
            qcr_pre_px_py[context.scene.as_pointer()] = (math.ceil(qcr_px / 2), math.ceil(qcr_py / 2), 0.0)
            qcr_px_scale = math.ceil(qcr_px / 2)
            qcr_py_scale = math.ceil(qcr_py / 2)

            if not _proportion_mode(context.scene.qcr_properties):
                # 根据"当前分辨率"更新格式下拉框选项
                qcr_pxpy = f"{qcr_px_scale}x{qcr_py_scale}"  # e.g.640x360
                preset_management._refresh_menu(context.scene.qcr_properties, 'resolutions')
                if preset_management._visible(preset_management._find(context.scene.qcr_properties, 'resolutions', qcr_pxpy)):
                    _qcr_set_resolution_name(context.scene.qcr_properties, 'default')
                else:
                    _qcr_set_resolution_name(context.scene.qcr_properties, qcr_pxpy)
        elif self.mode == 3:  # 放大
            context.scene.render.resolution_x = math.ceil(qcr_px * 2)
            context.scene.render.resolution_y = math.ceil(qcr_py * 2)
            qcr_pre_px_py[context.scene.as_pointer()] = (math.ceil(qcr_px * 2), math.ceil(qcr_py * 2), 0.0)
            qcr_px_scale = math.ceil(qcr_px * 2)
            qcr_py_scale = math.ceil(qcr_py * 2)

            if not _proportion_mode(context.scene.qcr_properties):
                # 根据"当前分辨率"更新格式下拉框选项
                qcr_pxpy = f"{qcr_px_scale}x{qcr_py_scale}"  # e.g.640x360
                preset_management._refresh_menu(context.scene.qcr_properties, 'resolutions')
                if preset_management._visible(preset_management._find(context.scene.qcr_properties, 'resolutions', qcr_pxpy)):
                    _qcr_set_resolution_name(context.scene.qcr_properties, 'default')
                else:
                    _qcr_set_resolution_name(context.scene.qcr_properties, qcr_pxpy)
        else:
            pass
        # print(context.scene.render.resolution_x, context.scene.render.resolution_y)

        return {"FINISHED"}

def _draw_qcr_controls(self, context):
    """
    锁定比例、分辨率比例/格式下拉框与快捷按钮
    （属性面板直接绘制；N 面板放在折叠子面板 Resolution Adjustment 中绘制）
    """
    layout = self.layout
    if not hasattr(context.scene, "qcr_properties"):
        layout.label(text="QCR properties not registered. Please reload the add-on.")
        return

    layout.use_property_split = True
    layout.use_property_decorate = False

    preset_management._refresh_menu(
        context.scene.qcr_properties,
        'proportions' if _proportion_mode(context.scene.qcr_properties) else 'resolutions',
        store=False,
    )

    _callback_scene()
    qcr_prop = context.scene.qcr_properties

    # 下拉框
    if qcr_prop.qcr_lock_resolution_x or qcr_prop.qcr_lock_resolution_y:
        layout.prop(qcr_prop, "qcr_proportion_select", text="Select Proportion", expand=False)
    else:
        layout.prop(qcr_prop, "qcr_resolution_setup", text="Setup Resolution", expand=False)

    # 复选框（锁定分辨率）
    layout_lock_col = layout.column(heading="Lock Resolution")
    layout_lock_row = layout_lock_col.row(heading="")
    layout_lock_row.prop(qcr_prop, "qcr_lock_resolution_x", text="X")
    layout_lock_row.prop(qcr_prop, "qcr_lock_resolution_y", text="Y")

    # 按钮（便捷按钮）
    layout_row = layout.row(heading="", align=False)
    layout_row.operator('qcr.render_format_setup', text='Scale / 2', icon="ZOOM_OUT", emboss=True, depress=False).mode = 2
    layout_row.operator('qcr.render_format_setup', text='Swap X/Y', icon="FILE_REFRESH", emboss=True, depress=False).mode = 1
    layout_row.operator('qcr.render_format_setup', text='Scale * 2', icon="ZOOM_IN", emboss=True, depress=False).mode = 3

class QCR_Panel(bpy.types.Panel):
    """输出属性面板中的分辨率快捷设置面板"""
    bl_idname = 'OBJECT_PT_quick_camera_resolution'
    bl_label = 'Resolution Adjustment'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'output'
    bl_order = 0
    bl_parent_id = 'RENDER_PT_format'
    bl_ui_units_x = 0

    def draw(self, context):
        _remember_panel_instance(self)
        _draw_qcr_controls(self, context)
        # 每次重绘时根据偏好设置更新面板标题
        self.bl_label = _get_panel_label()

# -----

# --- START：暂时只需要同步分辨率X和Y，其他属性后续再考虑 ---
# _frame_rate_args_prev = None
# _frame_rate_ret = None
# _framerate_preset_class = None

# def _draw_framerate_label(fps, fps_base, preset_label):
#     global _frame_rate_args_prev, _frame_rate_ret

#     if _frame_rate_args_prev == (fps, fps_base, preset_label):
#         return _frame_rate_ret

#     if fps_base == 1.0:
#         fps_rate = round(fps)
#     else:
#         fps_rate = round(fps / fps_base, 2)

#     custom_framerate = (
#         fps_rate not in {6, 8, 12, 23.98, 24, 25, 29.97, 30, 50, 59.94, 60, 120, 240}
#     )

#     if custom_framerate:
#         fps_label_text = f"Custom ({fps_rate:.4g} fps)"
#         show_framerate = True
#     else:
#         fps_label_text = f"{fps_rate:.4g} fps"
#         show_framerate = (preset_label == "Custom")

#     _frame_rate_args_prev = (fps, fps_base, preset_label)
#     _frame_rate_ret = (fps_label_text, show_framerate)
#     return _frame_rate_ret


# def draw_framerate(layout, rd):
#     global _framerate_preset_class

#     if _framerate_preset_class is None:
#         _framerate_preset_class = getattr(bpy.types, "RENDER_MT_framerate_presets", None)

#     if _framerate_preset_class is None:
#         # 兜底：如果内置菜单类不可用，至少显示 fps 输入
#         col = layout.column(align=True)
#         col.prop(rd, "fps")
#         col.prop(rd, "fps_base", text="Base")
#         return

#     preset_label = _framerate_preset_class.bl_label
#     fps_label_text, show_framerate = _draw_framerate_label(
#         rd.fps, rd.fps_base, preset_label
#     )

#     layout.menu("RENDER_MT_framerate_presets", text=fps_label_text)

#     if show_framerate:
#         col = layout.column(align=True)
#         col.prop(rd, "fps")
#         col.prop(rd, "fps_base", text="Base")
# --- END：暂时只需要同步分辨率X和Y，其他属性后续再考虑 ---

class QCR_NPanel(bpy.types.Panel):
    """3D 视口侧边栏（N 面板）中的分辨率快捷设置面板"""
    bl_idname = 'VIEW3D_PT_quick_camera_resolution'
    bl_label = 'Quick Resolution Setup'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCR'
    bl_order = 0

    def draw(self, context):
        _remember_panel_instance(self)
        layout = self.layout

        # 启用属性分割，将属性标签和值分开显示
        layout.use_property_split = True
        # 禁用属性的装饰，即不显示动画关键帧图标
        layout.use_property_decorate = False  # No animation.

        # -----

        # 分辨率面板，直接绑定 RenderSettings，修改时与原面板自动同步
        render = context.scene.render
        
        # 分辨率 X / Y / % 数值
        layout_col = layout.column(heading="Resolution")
        layout_col.prop(render, "resolution_x", text="Resolution X")
        layout_col.prop(render, "resolution_y", text="Resolution Y")
        # --- START：暂时只需要同步分辨率X和Y，其他属性后续再考虑 ---
        # layout_col.prop(render, "resolution_percentage", text="%")

        # # 宽高比 X / Y 数值
        # layout_col = layout.column(align=True)
        # layout_col.prop(render, "pixel_aspect_x", text="Aspect X")
        # layout_col.prop(render, "pixel_aspect_y", text="Aspect Y")

        # # 区域渲染 / 裁切至区域渲染框
        # layout_col = layout.column(align=True)
        # layout_col.prop(render, "use_border")
        # sub = layout_col.column(align=True)
        # sub.active = render.use_border
        # sub.prop(render, "use_crop_to_border")

        # # 帧率数值
        # layout_col = layout.column(heading="Frame Rate")
        # draw_framerate(layout_col, render)
        # --- END：暂时只需要同步分辨率X和Y，其他属性后续再考虑 ---

        # -----

        # 每次重绘时根据偏好设置更新面板标题（跟随 Display Author 开关）
        self.bl_label = _get_npanel_label()
        # _draw_qcr_controls(self, context)  # 已在QCR_NPanel_Sub中绘制

class QCR_NPanel_Sub(bpy.types.Panel):
    """N 面板中的折叠子面板：分辨率快捷调整（标题固定，不跟随 Display Author 开关）"""
    bl_idname = 'VIEW3D_PT_quick_camera_resolution_adjust'
    bl_label = 'Resolution Adjustment'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCR'
    bl_parent_id = 'VIEW3D_PT_quick_camera_resolution'
    bl_order = 0

    def draw(self, context):
        previous_split = self.layout.use_property_split
        _draw_qcr_controls(self, context)
        self.layout.use_property_split = previous_split

def _remember_panel_instance(panel):
    """记录面板实例，供偏好设置变更时立即更新 bl_label"""
    _qcr_panel_instances[panel.bl_idname] = panel

def _get_panel_label():
    """输出属性面板标题（跟随 Display Author 开关）"""
    prefs = addon_prefs.get_addon_preferences()
    if prefs is None or prefs.display_author:
        return 'Resolution Adjustment (by Hades Su)'
    return 'Resolution Adjustment'

def _get_npanel_label():
    """N 面板标题（跟随 Display Author 开关）"""
    prefs = addon_prefs.get_addon_preferences()
    if prefs is None or prefs.display_author:
        return 'Quick Resolution Setup (by Hades Su)'
    return 'Quick Resolution Setup'

def _tag_redraw_all_areas():
    """标记所有窗口区域重绘，使面板标题等变化立即生效"""
    wm = bpy.context.window_manager
    if wm is None:
        return
    for window in wm.windows:
        if window.screen is None:
            continue
        for area in window.screen.areas:
            area.tag_redraw()

def _update_panel_label():
    """立即更新两个面板的标题并刷新界面"""
    panel_label = _get_panel_label()
    npanel_label = _get_npanel_label()
    QCR_Panel.bl_label = panel_label
    QCR_NPanel.bl_label = npanel_label
    # 同步更新已创建的面板实例，确保本次重绘的标题即为新值（避免标题滞后一次重绘）
    for bl_idname, label in (
        ('OBJECT_PT_quick_camera_resolution', panel_label),
        ('VIEW3D_PT_quick_camera_resolution', npanel_label),
    ):
        panel = _qcr_panel_instances.get(bl_idname)
        if panel is not None:
            try:
                panel.bl_label = label
            except Exception:
                _qcr_panel_instances.pop(bl_idname, None)
    _tag_redraw_all_areas()

def _toggle_n_panel(show):
    """动态注册/注销 N 面板（父面板、折叠子面板与两个预设列表子面板一起处理）"""
    global _qcr_npanel_registered
    if show == _qcr_npanel_registered:
        return
    _qcr_show_panels(show)

def _update_n_panel_class():
    prefs = addon_prefs.get_addon_preferences()
    if prefs:
        for cls in (*qcr_npanel_classes, *qcr_npanel_preset_classes):
            cls.bl_category = prefs.n_panel_category or 'QCR'

def _qcr_show_panels(show):
    if not show:
        global _qcr_npanel_registered
        _qcr_panel_instances.clear()
        try:
            for cls in reversed(_qcr_npanel_registered_classes):
                bpy.utils.unregister_class(cls)
        finally:
            _qcr_npanel_registered_classes.clear()
            _qcr_npanel_registered = False
            _tag_redraw_all_areas()
        return
    _update_n_panel_class()
    registered = []
    try:
        # The adjustment panel is a child of the main N panel.
        for cls in (*qcr_npanel_classes, *qcr_npanel_preset_classes):
            bpy.utils.register_class(cls)
            registered.append(cls)
    except Exception as error:
        for cls in reversed(registered):
            bpy.utils.unregister_class(cls)
        print(f"[QCR] N-Panel registration failed: {error}")
        return
    _qcr_npanel_registered_classes[:] = registered
    _qcr_npanel_registered = True
    _tag_redraw_all_areas()

# ------------------------------------------------------------------

qcr_npanel_classes = (QCR_NPanel, QCR_NPanel_Sub)
classes = (QCR_Panel, QCR_Properties, QCR_ButtonOperator)


def register():
    preset_management._ADDON = sys.modules[__name__]
    preset_management.init(qcr_resolution_items, qcr_proportion_items)
    # Register in dependency order. Avoid unregistering live classes on reload.
    classes_to_register = (
        preset_management.QCR_ResolutionItem, preset_management.QCR_ProportionItem,
        preset_management.QCR_UL_PresetList, preset_management.QCR_OT_PresetAdd,
        preset_management.QCR_OT_PresetRemove, QCR_Properties, QCR_Panel, QCR_ButtonOperator,
        preset_management.QCR_OT_PresetMove,
        preset_management.QCR_OT_PresetToggleAll, preset_management.QCR_OT_PresetRemoveAll,
        preset_management.QCR_MT_ResolutionPresetMenu, preset_management.QCR_MT_ProportionPresetMenu,
    )
    
    registered = []
    try:
        for cls in classes_to_register:
            bpy.utils.register_class(cls)
            registered.append(cls)
        if 'qcr_properties' in bpy.types.Scene.__annotations__:
            raise ValueError('QCR properties are already registered; reload the add-on.')
        bpy.types.Scene.qcr_properties = bpy.props.PointerProperty(type=QCR_Properties)
        subscribe_to_resolution('resolution_x', notify=qcr_update_select)
        subscribe_to_resolution('resolution_y', notify=qcr_update_select)
    except Exception:
        if 'qcr_properties' in bpy.types.Scene.__annotations__:
            del bpy.types.Scene.qcr_properties
        unsubscribe_to_resolution()
        for cls in reversed(registered):
            bpy.utils.unregister_class(cls)
        raise
    
    addon_prefs.register_module()
    addon_prefs.set_n_panel_toggle_callback(_toggle_n_panel)
    addon_prefs.set_display_author_toggle_callback(_update_panel_label)
    addon_prefs.set_preset_path_toggle_callback(preset_management.reload_from_disk)

    _update_panel_label()
    
    prefs = addon_prefs.get_addon_preferences()
    if prefs is None or prefs.show_in_n_panel:
        _qcr_show_panels(True)
    
    translation.register_module()
    
    _qcr_sync_presets()
    
    if _qcr_sync_presets not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_qcr_sync_presets)
    
    bpy.app.timers.register(_qcr_delayed_sync, first_interval=.1, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_qcr_delayed_sync):
        bpy.app.timers.unregister(_qcr_delayed_sync)
    if _qcr_sync_presets in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_qcr_sync_presets)
    
    _qcr_show_panels(False)
    
    addon_prefs.set_n_panel_toggle_callback(None)
    addon_prefs.set_display_author_toggle_callback(None)
    addon_prefs.set_preset_path_toggle_callback(None)

    unsubscribe_to_resolution()
    
    classes_to_unregister = (
        QCR_ButtonOperator, QCR_Panel, QCR_Properties,
        preset_management.QCR_UL_PresetList,
        preset_management.QCR_OT_PresetRemove, preset_management.QCR_OT_PresetAdd,
        preset_management.QCR_ProportionItem, preset_management.QCR_ResolutionItem,
        preset_management.QCR_OT_PresetMove,
        preset_management.QCR_OT_PresetToggleAll, preset_management.QCR_OT_PresetRemoveAll,
        preset_management.QCR_MT_ResolutionPresetMenu, preset_management.QCR_MT_ProportionPresetMenu,
    )
    for cls in classes_to_unregister:
        bpy.utils.unregister_class(cls)
    
    if hasattr(bpy.types.Scene, 'qcr_properties'):
        try:
            del bpy.types.Scene.qcr_properties
        except AttributeError:
            pass
    
    _qcr_panel_instances.clear()
    
    translation.unregister_module()
    addon_prefs.unregister_module()
    
    preset_management._ADDON = None


if __name__ == '__main__':
    register()
