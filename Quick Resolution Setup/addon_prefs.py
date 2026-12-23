# -*- coding:utf-8 -*-

import os
import bpy

# 引用 __init__.py 中的动态注册函数（由 __init__.py 在 register 时注入）
_on_n_panel_toggle = None
_on_display_author_toggle = None
_on_preset_path_toggle = None


def _default_preset_path():
    # {用户配置目录}/quick_resolution_setup_presets.json
    # return os.path.join(bpy.utils.user_resource('CONFIG'), 'config', 'presets.json')
    # {插件安装目录}/quick_resolution_setup_presets.json
    plugin_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(plugin_dir, 'config', 'presets.json')


def addon_prefs_update_n_panel(self, context):
    """偏好设置变更时动态注册/注销 N 面板"""
    global _on_n_panel_toggle
    if _on_n_panel_toggle is not None:
        _on_n_panel_toggle(self.show_in_n_panel)


def addon_prefs_update_display_author(self, context):
    """作者名称显示开关变更时立即刷新面板标题"""
    global _on_display_author_toggle
    if _on_display_author_toggle is not None:
        _on_display_author_toggle()


def addon_prefs_update_preset_path(self, context):
    """预设保存路径变更时重新从磁盘加载预设"""
    global _on_preset_path_toggle
    if _on_preset_path_toggle is not None:
        _on_preset_path_toggle()


def set_n_panel_toggle_callback(callback):
    global _on_n_panel_toggle
    _on_n_panel_toggle = callback


def set_display_author_toggle_callback(callback):
    global _on_display_author_toggle
    _on_display_author_toggle = callback


def set_preset_path_toggle_callback(callback):
    global _on_preset_path_toggle
    _on_preset_path_toggle = callback


class AUTORELOAD_PF_addon_prefs(bpy.types.AddonPreferences):
    bl_idname = __package__

    display_author: bpy.props.BoolProperty(
        name='Display author name?',
        default=True,
        update=addon_prefs_update_display_author,
    )

    show_in_n_panel: bpy.props.BoolProperty(
        name='Show in N-Panel (3D Viewport Sidebar)',
        description='Display the Resolution Adjustment panel in the 3D Viewport sidebar (N-Panel) in addition to the Output Properties panel.',
        default=True,
        update=lambda self, context: addon_prefs_update_n_panel(self, context),
    )

    n_panel_category: bpy.props.StringProperty(
        name='Name in N-Panel',
        description='The sidebar category (tab name) where the panel will appear in the N-Panel.',
        default='QCR',
    )

    preset_path: bpy.props.StringProperty(
        name='Preset Save Path',
        description='Local JSON file path for saving preset visibility and custom presets. A directory path is also accepted; the file name will be appended automatically.',
        default=_default_preset_path(),
        subtype='FILE_PATH',
        update=addon_prefs_update_preset_path,
    )

    def draw(self, context):
        layout = self.layout

        row = layout.row()
        row.alignment = "LEFT"
        row.prop(self, "display_author")

        layout.separator(type='LINE')

        row = layout.row()
        row.alignment = "LEFT"
        row.prop(self, "show_in_n_panel")

        if self.show_in_n_panel:
            row = layout.row()
            row.alignment = "LEFT"
            row.prop(self, "n_panel_category")

        layout.separator(type='LINE')
        
        layout.label(text="Preset Save Path")
        layout.prop(self, "preset_path", text="")


def get_addon_preferences():
    addon = bpy.context.preferences.addons.get(__package__)
    return getattr(addon, "preferences", None)


def register_module():
    bpy.utils.register_class(AUTORELOAD_PF_addon_prefs)


def unregister_module():
    bpy.utils.unregister_class(AUTORELOAD_PF_addon_prefs)