"""Scene-local preset management. Built-ins are immutable; visibility is per row."""

import os
import bpy
import json
import math

from bpy.props import BoolProperty, FloatProperty, IntProperty, StringProperty


_ADDON = None
_TABLES = {}
_defaults = {}
_EMPTY_KEYS = {'resolutions': set(), 'proportions': set()}
_init_history = {}
_quiet_depth = 0
_PROP = {
    'resolutions': dict(rows='resolutions', index='resolution_list_index', menu='qcr_resolution_setup',
        custom='Custom Format', units=(1920, 1080), min=(1, 1), max=(65536, 65536), title='Resolution'),
    'proportions': dict(rows='proportions', index='proportion_list_index', menu='qcr_proportion_select',
        custom='Custom Proportion', units=(16.0, 9.0), min=(.001, .001), max=(65536., 65536.), title='Proportion'),
}


def _rows(props, kind):
    return getattr(props, _PROP[kind]['rows'])


def _limits(row, kind, a, b):
    cfg = _PROP[kind]
    def one(v, low, high):
        v = max(low, min(high, v))
        return int(round(v)) if kind == 'resolutions' else float(v)
    return one(a, *cfg['min']), one(b, *cfg['max'])


def _default_custom_label(kind, n=None):
    # x, y = _PROP[kind]['units']
    # if kind == 'resolutions':
    #     # base = f'H: {int(x)} x {int(y)}'  # H: 1920 x 1080
    #     base = 'Custom Format'
    # else:
    #     # base = f'{x:g} : {y:g}'  # 16 : 9
    #     base = 'Custom Proportion'
    base = 'Custom'
    if n is None:
        return base
    return f'{base} {n}'

def _label(kind, x, y):
    return f'{x}x{y}' if kind == 'resolutions' else f'{x:.4f} : {y:.4f}'


def _find(props, kind, key):
    return next((r for r in _rows(props, kind) if r.identifier == key), None)


def _visible(row):
    return bool(row and row.enabled and not row.dirty)


def _redraw():
    wm = getattr(bpy.context, 'window_manager', None)
    if wm is None:
        return
    for win in wm.windows:
        if win.screen:
            for area in win.screen.areas:
                area.tag_redraw()


def _guard(props, kind):
    """Take the menu snapshot after committing to the preset store."""
    scene = props.id_data
    if hasattr(scene, 'update_tag'):
        scene.update_tag()
    _refresh_menu(props, kind)


def _transition(busy):
    global _quiet_depth
    _quiet_depth = _quiet_depth + 1 if busy else max(0, _quiet_depth - 1)


def _is_quiet(props):
    return _quiet_depth > 0 or bool(props.get('_qcr_quiet'))


class QCR_ResolutionItem(bpy.types.PropertyGroup):
    identifier: StringProperty(options={'HIDDEN'})
    group: StringProperty(options={'HIDDEN'})
    # label: StringProperty(name='Name', default='', options={'HIDDEN'})
    label: StringProperty(
        name='Name',
        default='',
        update=lambda r, c: _on_label_edit(r, 'resolutions'),
    )
    description: StringProperty(default='', options={'HIDDEN'})
    is_builtin: BoolProperty(default=False, options={'HIDDEN'})
    dirty: BoolProperty(default=False, options={'HIDDEN'})
    enabled: BoolProperty(
        name='Show in Dropdown', 
        default=True,
        update=lambda r, c: _on_toggle(r, 'resolutions')
    )
    value: bpy.props.IntVectorProperty(name='Resolution', description='Width and height', size=2, min=1, max=65536,
                                            default=(1920, 1080), update=lambda r, c: _on_edit(r, 'resolutions'), options={'SKIP_SAVE'})
    x: IntProperty(name='Resolution X', default=1920, min=1, max=65536, update=lambda r, c: _on_axis(r, 'resolutions', 0))
    y: IntProperty(name='Resolution Y', default=1080, min=1, max=65536, update=lambda r, c: _on_axis(r, 'resolutions', 1))


class QCR_ProportionItem(bpy.types.PropertyGroup):
    identifier: StringProperty(options={'HIDDEN'})
    group: StringProperty(options={'HIDDEN'})
    # label: StringProperty(name='Name', default='', options={'HIDDEN'})
    label: StringProperty(
        name='Name',
        default='',
        update=lambda r, c: _on_label_edit(r, 'proportions'),
    )
    description: StringProperty(default='', options={'HIDDEN'})
    is_builtin: BoolProperty(default=False, options={'HIDDEN'})
    dirty: BoolProperty(default=False, options={'HIDDEN'})
    enabled: BoolProperty(
        name='Show in Dropdown', 
        default=True,
        update=lambda r, c: _on_toggle(r, 'proportions')
    )
    ratio: bpy.props.FloatVectorProperty(name='Proportion', description='Width and height', size=2, min=.001, max=65536.,
                                             precision=4, default=(16., 9.), update=lambda r, c: _on_edit(r, 'proportions'), options={'SKIP_SAVE'})
    x: FloatProperty(name='Proportion X', default=16., min=.001, max=65536., precision=4, update=lambda r, c: _on_axis(r, 'proportions', 0))
    y: FloatProperty(name='Proportion Y', default=9., min=.001, max=65536., precision=4, update=lambda r, c: _on_axis(r, 'proportions', 1))


def _is_owner(props):
    return getattr(props, 'bl_rna', None) is not None and props.bl_rna.identifier == 'QCR_Properties'


def _saved(props):
    """Decode the flattened IDProperty snapshot into mutable preset lists."""
    raw = props.get('qcr_presets_saved')
    if not isinstance(raw, dict):
        return {}
    try:
        serialized = raw.get('data')
        saved = json.loads(serialized) if isinstance(serialized, str) else {}
    except (TypeError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}

def _plugin_dir():
    return os.path.dirname(os.path.abspath(__file__))

def _get_preset_path():
    try:
        prefs = _addon_module().addon_prefs.get_addon_preferences()
        path = getattr(prefs, 'preset_path', '') if prefs else ''
        if path:
            path = bpy.path.abspath(path)
            if os.path.isdir(path) or path.endswith(('/', '\\')):
                path = os.path.join(path, 'config', 'presets.json')
            return path
    except Exception:
        pass
    return os.path.join(_plugin_dir(), 'config', 'presets.json')

def _save_to_disk(saved):
    path = _get_preset_path()
    try:
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(saved, f, ensure_ascii=False, separators=(',', ':'))
    except Exception as exc:
        print(f"[QCR] Failed to save presets to {path}: {exc}")

def _load_from_disk():
    path = _get_preset_path()
    try:
        if os.path.isfile(path):
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception as exc:
        print(f"[QCR] Failed to load presets from {path}: {exc}")
    return {}


def _owner_props(row):
    """从 CollectionProperty 项拿到 QCR_Properties；row.id_data 可能返回 Scene。"""
    props = row.id_data
    if _is_owner(props):
        return props
    if isinstance(props, bpy.types.Scene):
        return props.qcr_properties
    scene = getattr(props, 'id_data', None)
    if scene is not None and hasattr(scene, 'qcr_properties'):
        return scene.qcr_properties
    return props

def _on_label_edit(row, kind):
    if row.is_builtin:
        return
    props = _owner_props(row)
    if not _is_owner(props) or _is_quiet(props):
        return
    row.dirty = False
    _guard(props, kind)
    _redraw()

def _recover_key_after_toggle(props, kind, row):
    menu = _PROP[kind]['menu']
    new_items = menu_items(props, kind)
    current_key = getattr(props, menu)
    v = next((idx for idx, item in enumerate(new_items) if item[0] == current_key), 0)

    rows = list(_rows(props, kind))
    row_idx = next((idx for idx, r in enumerate(rows) if r == row), -1)
    if row_idx < 0:
        return current_key

    if not row.enabled:
        # 刚刚被隐藏：row 原本在可见列表中的位置（含 default 占位）
        p = 1 + sum(1 for r in rows[:row_idx] if r.enabled and not r.dirty)
        if v == p:
            return None  # 刚刚被隐藏的正是当前选中项
        idx = v - 1 if v > p else v
    else:
        # 刚刚被显示
        p = 1 + sum(1 for r in rows[:row_idx] if r.enabled and not r.dirty)
        idx = v + 1 if v >= p else v

    if 0 <= idx < len(new_items):
        return new_items[idx][0]
    return 'default'

def _on_toggle(row, kind):
    props = _owner_props(row)
    if not _is_owner(props) or _is_quiet(props):
        return
    row.dirty = False
    saved_key = _recover_key_after_toggle(props, kind, row)
    menu = _PROP[kind]['menu']

    props['_qcr_quiet'] = True
    try:
        if saved_key is None:
            setattr(props, menu, 'default')
        elif saved_key != getattr(props, menu):
            setattr(props, menu, saved_key)
    finally:
        del props['_qcr_quiet']

    if saved_key is None:
        _addon_module()._qcr_after_hide(props, kind, row.identifier)

    _guard(props, kind)
    _redraw()

def _on_axis(row, kind, axis):
    props = _owner_props(row)
    if not _is_owner(props) or _is_quiet(props):
        return
    _on_edit(row, kind)

def _on_edit(row, kind):
    props = _owner_props(row)
    if not _is_owner(props) or _is_quiet(props):
        return
    values = getattr(row, 'value' if kind == 'resolutions' else 'ratio') if row.is_builtin else _limits(row, kind, row.x, row.y)
    _transition(True)
    try:
        setattr(row, 'value' if kind == 'resolutions' else 'ratio', values)
        row.x, row.y = values
        row.dirty = not row.is_builtin
        if not row.is_builtin and not row.label:
            row.label = _default_custom_label(kind)
        _refresh_menu(props, kind)
        if not row.is_builtin and _is_applied(props, kind, row.identifier):
            _apply_row(props, kind, row)
    finally:
        _transition(False)
    _redraw()


def _toggle_class(group):
    return 'HIDDEN' if group in {'Common Format', 'Uncommon Format', 'Common Proportion', 'Uncommon Proportion'} else 'RADIO'


def _seed(kind, groups):
    result = {}
    _EMPTY_KEYS[kind] = set()
    for group, entries in groups:
        if group == _PROP[kind]['custom']:
            _defaults[kind] = (group, entries)
        for entry in entries:
            if not entry:
                continue
            value, (key, label, desc) = entry
            if key == 'default':
                continue
            if key not in result:
                _EMPTY_KEYS[kind].add(key)
            is_custom = group == _PROP[kind]['custom']
            numbers = _PROP[kind]['units'] if is_custom else value
            result[key] = (not is_custom, group, label, desc, *numbers, key)
    return result


def init(resolution_items, proportion_items):
    global _TABLES
    _TABLES = {'resolutions': _seed('resolutions', resolution_items), 'proportions': _seed('proportions', proportion_items)}


def _addon_module():
    return _ADDON if _ADDON is not None else __import__(__package__, fromlist=['_qcr_apply_row'])


def _builtin_matches(row, kind, info):
    if row.label != info[2]:
        return False
    x, y = info[4], info[5]
    if kind == 'resolutions':
        ix, iy = int(x), int(y)
        if (row.x, row.y) != (ix, iy):
            return False
        if tuple(row.value) != (ix, iy):
            return False
    else:
        fx, fy = float(x), float(y)
        if abs(row.x - fx) > 1e-6 or abs(row.y - fy) > 1e-6:
            return False
        if abs(row.ratio[0] - fx) > 1e-6 or abs(row.ratio[1] - fy) > 1e-6:
            return False
    return True

def _sync_builtin_labels(props, kind):
    table = _TABLES.get(kind)
    if not table:
        return False
    changed = False
    _transition(True)
    try:
        for row in _rows(props, kind):
            if not row.is_builtin:
                continue
            info = table.get(row.identifier)
            if info is None:
                continue
            if row.label != info[2]:
                row.label = info[2]
                changed = True

            x, y = info[4], info[5]
            if kind == 'resolutions':
                ix, iy = int(x), int(y)
                if (row.x, row.y) != (ix, iy):
                    row.value = (ix, iy)
                    row.x, row.y = ix, iy
                    changed = True
                elif tuple(row.value) != (ix, iy):
                    row.value = (ix, iy)
                    changed = True
            else:
                fx, fy = float(x), float(y)
                if abs(row.x - fx) > 1e-6 or abs(row.y - fy) > 1e-6:
                    row.ratio = (fx, fy)
                    row.x, row.y = fx, fy
                    changed = True
                elif abs(row.ratio[0] - fx) > 1e-6 or abs(row.ratio[1] - fy) > 1e-6:
                    row.ratio = (fx, fy)
                    changed = True
    finally:
        _transition(False)
    return changed


def select_default_from_resolution(scene):
    """根据当前分辨率同步默认下拉选项；找不到则设为 default。"""
    props = scene.qcr_properties
    render = scene.render
    x, y = render.resolution_x, render.resolution_y
    if x <= 0 or y <= 0:
        return

    if props.qcr_lock_resolution_x or props.qcr_lock_resolution_y:
        divisor = math.gcd(x, y)
        key = f'{x // divisor}x{y // divisor}'
        row = _find(props, 'proportions', key)
        target = key if _visible(row) else 'default'
        field = 'qcr_proportion_select'
    else:
        key = f'{x}x{y}'
        row = _find(props, 'resolutions', key)
        target = key if _visible(row) else 'default'
        field = 'qcr_resolution_setup'

    if getattr(props, field) != target:
        _transition(True)
        try:
            setattr(props, field, target)
        finally:
            _transition(False)


def _restore_scene(scene):
    init_scene(scene)
    _transition(True)
    try:
        for kind in _PROP:
            props = scene.qcr_properties
            _refresh_menu(props, kind)
    finally:
        _transition(False)


def _write_row(props, rows, kind, data):
    builtin, group, label, desc, x, y = data[:6]
    _transition(True)
    try:
        row = rows.add()
        row.identifier = data[8] if len(data) > 8 else _label(kind, x, y)
        row.is_builtin, row.group, row.label, row.description = builtin, group, label, desc
        row.dirty = False
        row.enabled = bool(data[6]) if len(data) > 6 else True
        if kind == 'resolutions':
            ix, iy = int(x), int(y)
            row.value = (ix, iy)
            row.x, row.y = ix, iy
        else:
            fx, fy = float(x), float(y)
            row.ratio = (fx, fy)
            row.x, row.y = fx, fy
        _on_edit(row, kind)
    finally:
        _transition(False)
    return row


def init_scene(scene):
    props = scene.qcr_properties
    if props.get('qcr_presets_initialized', False) or not _TABLES:
        return False
    owner = scene.as_pointer()
    if owner not in _init_history:
        disk_saved = _load_from_disk()
        scene_saved = _saved(props)
        if disk_saved:
            merged = dict(disk_saved)
            for k, v in scene_saved.items():
                if v:
                    merged[k] = v
            _init_history[owner] = merged
        else:
            _init_history[owner] = scene_saved
    
    _transition(True)
    try:
        for kind, original in _TABLES.items():
            rows = _rows(props, kind)
            rows.clear()
            for ident, data in original.items():
                row = _write_row(props, rows, kind, data)
                row.identifier = ident
        _load_saved(props, _init_history[owner], initial=True)
        for kind in _PROP:
            setattr(props, _PROP[kind]['menu'], 'default')
        _load_saved(props, _saved(props))
        
        for kind in _PROP:
            _sync_builtin_labels(props, kind)
    finally:
        _transition(False)
    
    props['qcr_presets_initialized'] = True
    _store(props, 'resolutions')
    _store(props, 'proportions')
    select_default_from_resolution(scene)
    return True

def reload_from_disk():
    disk_saved = _load_from_disk()
    if not disk_saved:
        return
    for scene in bpy.data.scenes:
        props = getattr(scene, 'qcr_properties', None)
        if props is None:
            continue
        owner = scene.as_pointer()
        _init_history[owner] = disk_saved
        _transition(True)
        try:
            for kind in _PROP:
                rows = _rows(props, kind)
                rows.clear()
            for kind, original in _TABLES.items():
                rows = _rows(props, kind)
                for ident, data in original.items():
                    row = _write_row(props, rows, kind, data)
                    row.identifier = ident
            _load_saved(props, disk_saved, initial=True)
            for kind in _PROP:
                setattr(props, _PROP[kind]['menu'], 'default')
            _load_saved(props, _saved(props))

            for kind in _PROP:
                _sync_builtin_labels(props, kind)
        finally:
            _transition(False)
        
        props['qcr_presets_initialized'] = True
        _store(props, 'resolutions')
        _store(props, 'proportions')
        select_default_from_resolution(scene)
    _redraw()


def _payload(props):
    return {kind: [[r.is_builtin, r.group, r.label, r.description, r.x, r.y, r.enabled, r.dirty, r.identifier]
                   for r in _rows(props, kind)] for kind in _PROP}


def _store(props, kind):
    if _is_quiet(props):
        return
    saved = _saved(props)
    saved.update(_init_history.get(props.id_data.as_pointer(), {}))
    saved[kind] = _payload(props)[kind]
    _init_history[props.id_data.as_pointer()] = saved
    data = {'version': 1, 'data': json.dumps(saved, ensure_ascii=False, separators=(',', ':'))}
    if props.get('qcr_presets_saved') != data:
        props['qcr_presets_saved'] = data
        _save_to_disk(saved)


def _read_row(props, rows, kind, data):
    try:
        builtin, group, label, desc, x, y, enabled, dirty, key = data
        if not all(isinstance(n, (int, float)) and math.isfinite(n) for n in (x, y)):
            return False
        info = _TABLES[kind].get(key)
        if info:
            builtin, group, label, desc, x, y = info
            dirty = False
        elif builtin or not isinstance(key, str) or not key or key.startswith('default') or key in _EMPTY_KEYS[kind]:
            return False
        row = _write_row(props, rows, kind, [bool(builtin), str(group), str(label), str(desc), x, y, bool(enabled), bool(dirty), key])
        row.identifier = key
        return True
    except (TypeError, ValueError, KeyError, OverflowError):
        return False


def _is_valid_item(item):
    return (isinstance(item, (tuple, list)) and len(item) == 9 and isinstance(item[-1], str)
            and isinstance(item[6], bool) and isinstance(item[7], bool)
            and all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) for n in item[4:6]))

def _load_saved(props, saved, initial=False):
    if not isinstance(saved, dict):
        return
    for kind in _PROP:
        rows = _rows(props, kind)
        raw_old = saved.get(kind, [])
        if not isinstance(raw_old, (list, tuple)):
            continue

        # 按保存列表顺序去重，保留最后一次出现的数据
        ordered = {}
        for item in raw_old:
            if _is_valid_item(item):
                ordered[item[-1]] = item

        for key, data in ordered.items():
            row = _find(props, kind, key)
            if row is not None:
                row.enabled = data[6]
                if not row.is_builtin:
                    saved_label = data[2]
                    if isinstance(saved_label, str) and saved_label:
                        row.label = saved_label
            else:
                _read_row(props, rows, kind, data)

        # 按保存顺序重排；未保存的内置项追加到末尾
        desired = []
        for key in ordered.keys():
            if _find(props, kind, key) is not None:
                desired.append(key)
        for r in list(rows):
            if r.identifier not in ordered:
                desired.append(r.identifier)

        for target_index, key in enumerate(desired):
            cur = next((i for i, r in enumerate(rows) if r.identifier == key), -1)
            if cur >= 0 and cur != target_index:
                rows.move(cur, target_index)

        index = getattr(props, _PROP[kind]['index'])
        if rows and not 0 <= index < len(rows):
            setattr(props, _PROP[kind]['index'], 0)


def menu_items(props, kind):
    group, entries = _defaults[kind]
    default = next(entry[1] for entry in entries if entry and entry[1][0] == 'default')
    return [default] + [(r.identifier, r.label, r.description) for r in _rows(props, kind) if _visible(r)]


def _refresh_menu(props, kind, *, redraw=False, store=True):
    if _is_quiet(props):
        return
    if store:
        menu = _PROP[kind]['menu']
        key = getattr(props, menu)
        _transition(True)
        try:
            if key != 'default' and not _visible(_find(props, kind, key)):
                setattr(props, menu, 'default')
                _addon_module()._qcr_after_hide(props, kind, key)
        finally:
            _transition(False)
        _store(props, kind)
        scene = props.id_data
        if hasattr(scene, 'update_tag'):
            scene.update_tag()
    if redraw:
        _redraw()


def _is_applied(props, kind, key):
    return not _is_quiet(props) and key != 'default' and getattr(props, _PROP[kind]['menu']) == key


def _apply_row(props, kind, row):
    _addon_module()._qcr_apply_row(props.id_data, kind, row.identifier)


def _after_remove(scene, kind, key):
    _addon_module()._qcr_after_remove(scene, kind, key)


def _draw_add(layout, kind):
    row = layout.row(align=True)
    row.operator('qcr.preset_add', text='Add', icon='ADD').kind = kind
    return row


def _draw_remove(column, kind):
    op = column.operator('qcr.preset_remove', text='Remove', icon='X')
    op.kind = kind
    return op


def _enum(self, context):
    return menu_items(self, 'resolutions')


def _ratio_enum(self, context):
    return menu_items(self, 'proportions')


class QCR_UL_PresetList(bpy.types.UIList):
    
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if item is None or self.layout_type not in {'DEFAULT', 'COMPACT', 'ICONS'}:
            return
        if self.layout_type == 'ICONS':
            layout.label(text=item.label, icon='LOCKED' if item.is_builtin else 'UNLOCKED')
        else:
            split = layout.split(factor=0.68)

            row_left = split.row(align=True)
            row_left.label(text=item.label)

            row_right = split.row(align=True)
            row_right.alignment = 'RIGHT'
            row_right.prop(item, 'enabled', text='', emboss=True)
            row_right.separator(factor=1)
            row_right.label(text='', icon='LOCKED' if item.is_builtin else 'UNLOCKED')

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        pattern = getattr(self, 'filter_name', '').casefold()
        matches = [item.label.casefold().find(pattern) != -1 for item in items]
        flags = [self.bitflag_filter_item if match else 0 for match in matches]
        order = [i for i, match in enumerate(matches) if match]
        if self.use_filter_sort_alpha:
            order.sort(key=lambda i: items[i].label.casefold())
        if self.use_filter_sort_reverse:
            order.reverse()
        return flags, order

    def draw_filter(self, context, layout):
        row = layout.row(align=True)
        row.prop(self, 'filter_name', text='')
        row.prop(self, 'filter_show_filter', text='', icon='FILTER')


class QCR_OT_PresetAdd(bpy.types.Operator):
    bl_idname = 'qcr.preset_add'
    bl_label = 'Add Custom Preset'
    bl_description = 'Add a custom preset'
    bl_options = {'REGISTER', 'UNDO'}
    kind: StringProperty(default='resolutions')

    def execute(self, context):
        if self.kind not in _PROP:
            return {'CANCELLED'}
        props = context.scene.qcr_properties
        _restore_scene(context.scene)
        cfg = _PROP[self.kind]
        rows = _rows(props, self.kind)
        used = {r.identifier for r in rows} | set(_TABLES[self.kind])
        n = 1
        while f'qcr-{self.kind}-{n}' in used:
            n += 1

        saved_key = getattr(props, cfg['menu'])

        props['_qcr_quiet'] = True
        try:
            _write_row(
                props, rows, self.kind,
                [False, cfg['custom'], _default_custom_label(self.kind, n), '', *cfg['units'], True, False, f'qcr-{self.kind}-{n}']
            )
            new_index = len(rows) - 1
            if new_index > 0:
                rows.move(new_index, 0)
                new_index = 0
            setattr(props, cfg['index'], new_index)

            if saved_key == 'default' or _visible(_find(props, self.kind, saved_key)):
                setattr(props, cfg['menu'], saved_key)
            else:
                setattr(props, cfg['menu'], 'default')
        finally:
            del props['_qcr_quiet']

        _guard(props, self.kind)
        _redraw()
        return {'FINISHED'}


class QCR_OT_PresetRemove(bpy.types.Operator):
    bl_idname = 'qcr.preset_remove'
    bl_label = 'Remove Custom Preset'
    bl_description = 'Remove the selected custom preset'
    bl_options = {'REGISTER', 'UNDO'}
    kind: StringProperty(default='resolutions')

    @classmethod
    def poll(cls, context):
        return context.scene is not None and hasattr(context.scene, 'qcr_properties')

    def execute(self, context):
        if self.kind not in _PROP or not self.poll(context):
            return {'CANCELLED'}

        props = context.scene.qcr_properties
        cfg = _PROP[self.kind]
        rows = _rows(props, self.kind)
        index = getattr(props, cfg['index'])

        if not 0 <= index < len(rows) or rows[index].is_builtin:
            return {'CANCELLED'}

        key = rows[index].identifier
        saved_key = getattr(props, cfg['menu'])

        props['_qcr_quiet'] = True
        try:
            rows.remove(index)
            setattr(props, cfg['index'], min(index, len(rows) - 1))

            if saved_key == key:
                setattr(props, cfg['menu'], 'default')
            elif saved_key == 'default' or _visible(_find(props, self.kind, saved_key)):
                setattr(props, cfg['menu'], saved_key)
            else:
                setattr(props, cfg['menu'], 'default')
        finally:
            del props['_qcr_quiet']

        if saved_key == key:
            _after_remove(context.scene, self.kind, key)
        elif saved_key != 'default' and not _visible(_find(props, self.kind, saved_key)):
            _addon_module()._qcr_after_hide(props, self.kind, saved_key)

        _guard(props, self.kind)
        _redraw()
        return {'FINISHED'}

class QCR_OT_PresetMove(bpy.types.Operator):
    bl_idname = 'qcr.preset_move'
    bl_label = 'Move Preset'
    bl_description = 'Move the selected preset'
    bl_options = {'REGISTER', 'UNDO'}
    kind: StringProperty(default='resolutions')
    direction: StringProperty(default='UP')  # UP / DOWN / TOP / BOTTOM

    def execute(self, context):
        if self.kind not in _PROP:
            return {'CANCELLED'}
        props = context.scene.qcr_properties
        cfg = _PROP[self.kind]
        rows = _rows(props, self.kind)
        index = getattr(props, cfg['index'])
        if not 0 <= index < len(rows):
            return {'CANCELLED'}

        new_index = index
        if self.direction == 'UP' and index > 0:
            new_index = index - 1
        elif self.direction == 'DOWN' and index < len(rows) - 1:
            new_index = index + 1
        elif self.direction == 'TOP':
            new_index = 0
        elif self.direction == 'BOTTOM':
            new_index = len(rows) - 1

        if new_index == index:
            return {'CANCELLED'}

        saved_key = getattr(props, cfg['menu'])

        _transition(True)
        try:
            rows.move(index, new_index)
            setattr(props, cfg['index'], new_index)
            if saved_key != 'default' and _visible(_find(props, self.kind, saved_key)):
                setattr(props, cfg['menu'], saved_key)
        finally:
            _transition(False)

        _guard(props, self.kind)
        _redraw()
        return {'FINISHED'}


class QCR_OT_PresetToggleAll(bpy.types.Operator):
    bl_idname = 'qcr.preset_toggle_all'
    bl_label = 'Set All Presets'
    bl_options = {'REGISTER', 'UNDO'}
    kind: StringProperty(default='resolutions')
    action: StringProperty(default='SHOW')  # SHOW / HIDE / INVERT

    def execute(self, context):
        if self.kind not in _PROP:
            return {'CANCELLED'}

        props = context.scene.qcr_properties
        cfg = _PROP[self.kind]
        rows = _rows(props, self.kind)
        if not rows:
            return {'CANCELLED'}

        saved_key = getattr(props, cfg['menu'])

        props['_qcr_quiet'] = True
        try:
            for row in rows:
                if self.action == 'SHOW':
                    row.enabled = True
                elif self.action == 'HIDE':
                    row.enabled = False
                elif self.action == 'INVERT':
                    row.enabled = not row.enabled

            if saved_key == 'default' or _visible(_find(props, self.kind, saved_key)):
                setattr(props, cfg['menu'], saved_key)
            else:
                setattr(props, cfg['menu'], 'default')
        finally:
            del props['_qcr_quiet']

        if saved_key != 'default' and not _visible(_find(props, self.kind, saved_key)):
            _addon_module()._qcr_after_hide(props, self.kind, saved_key)

        _guard(props, self.kind)
        _redraw()
        return {'FINISHED'}


class QCR_OT_PresetRemoveAll(bpy.types.Operator):
    bl_idname = 'qcr.preset_remove_all'
    bl_label = 'Remove All Custom Presets'
    bl_description = 'Remove all non-built-in presets in the current list'
    bl_options = {'REGISTER', 'UNDO'}
    kind: StringProperty(default='resolutions')

    @classmethod
    def poll(cls, context):
        return context.scene is not None and hasattr(context.scene, 'qcr_properties')

    def execute(self, context):
        if self.kind not in _PROP:
            return {'CANCELLED'}

        props = context.scene.qcr_properties
        cfg = _PROP[self.kind]
        rows = _rows(props, self.kind)

        removed_keys = [r.identifier for r in rows if not r.is_builtin]
        if not removed_keys:
            return {'CANCELLED'}

        current_index = getattr(props, cfg['index'])
        saved_key = getattr(props, cfg['menu'])

        props['_qcr_quiet'] = True
        try:
            for i in range(len(rows) - 1, -1, -1):
                if not rows[i].is_builtin:
                    rows.remove(i)

            setattr(props, cfg['index'], min(current_index, len(rows) - 1) if rows else -1)

            if saved_key in removed_keys:
                setattr(props, cfg['menu'], 'default')
            elif saved_key == 'default' or _visible(_find(props, self.kind, saved_key)):
                setattr(props, cfg['menu'], saved_key)
            else:
                setattr(props, cfg['menu'], 'default')
        finally:
            del props['_qcr_quiet']

        if saved_key in removed_keys:
            _after_remove(context.scene, self.kind, saved_key)
        elif saved_key != 'default' and not _visible(_find(props, self.kind, saved_key)):
            _addon_module()._qcr_after_hide(props, self.kind, saved_key)

        _guard(props, self.kind)
        _redraw()
        return {'FINISHED'}


def _draw_preset_menu(layout, context, kind):
    op = layout.operator('qcr.preset_move', text='Move to Top')
    op.kind = kind
    op.direction = 'TOP'

    op = layout.operator('qcr.preset_move', text='Move to Bottom')
    op.kind = kind
    op.direction = 'BOTTOM'

    layout.separator()

    op = layout.operator('qcr.preset_toggle_all', text='Show All')
    op.kind = kind
    op.action = 'SHOW'

    op = layout.operator('qcr.preset_toggle_all', text='Hide All')
    op.kind = kind
    op.action = 'HIDE'

    op = layout.operator('qcr.preset_toggle_all', text='Invert All Visibility')
    op.kind = kind
    op.action = 'INVERT'

    layout.separator()

    props = context.scene.qcr_properties if context.scene else None
    rows = _rows(props, kind) if props is not None else []
    has_custom = any(not r.is_builtin for r in rows)

    remove_all_row = layout.row(align=True)
    remove_all_row.enabled = has_custom
    op = remove_all_row.operator('qcr.preset_remove_all', text='Delete All Custom Presets')
    op.kind = kind


class QCR_MT_ResolutionPresetMenu(bpy.types.Menu):
    bl_idname = 'QCR_MT_resolution_preset_menu'
    bl_label = 'Resolution Preset Menu'
    kind = 'resolutions'

    def draw(self, context):
        _draw_preset_menu(self.layout, context, self.kind)


class QCR_MT_ProportionPresetMenu(bpy.types.Menu):
    bl_idname = 'QCR_MT_proportion_preset_menu'
    bl_label = 'Proportion Preset Menu'
    kind = 'proportions'

    def draw(self, context):
        _draw_preset_menu(self.layout, context, self.kind)


def _needs_label_sync(props, kind):
    table = _TABLES.get(kind)
    if not table:
        return False
    for row in _rows(props, kind):
        if row.is_builtin:
            info = table.get(row.identifier)
            if info is not None and not _builtin_matches(row, kind, info):
                return True
    return False

def _layout(layout, context, kind):
    p = context.scene.qcr_properties
    cfg = _PROP[kind]
    if p.get('qcr_presets_initialized', False):
        _restore_scene(context.scene)
        if _needs_label_sync(p, kind):
            scene = context.scene
            def _delayed_sync_labels():
                props = scene.qcr_properties
                _transition(True)
                try:
                    _sync_builtin_labels(props, kind)
                    _refresh_menu(props, kind)
                finally:
                    _transition(False)
                _store(props, kind)
                _redraw()
                return None
            bpy.app.timers.register(_delayed_sync_labels, first_interval=0.0)
    else:
        scene = context.scene
        def _delayed_restore():
            _restore_scene(scene)
            _redraw()
            return None
        bpy.app.timers.register(_delayed_restore, first_interval=0.0)
    rows = _rows(p, kind)
    i = getattr(p, cfg['index'])
    if not 0 <= i < len(rows):
        i = 0
        setattr(p, cfg['index'], i if rows else -1)
    
    layout.use_property_split = True
    layout.use_property_decorate = False
    
    owner = layout.row(align=True)
    owner.template_list('QCR_UL_PresetList', 'preset_'+kind, p, cfg['rows'], p, cfg['index'], rows=5, maxrows=7)

    # 与按钮列之间留间距
    owner.separator(factor=0.5)

    buttons = owner.column(align=True)

    buttons.operator('qcr.preset_add', text='', icon='ADD').kind = kind

    can_remove = 0 <= i < len(rows) and not rows[i].is_builtin
    remove_row = buttons.row(align=True)
    remove_row.enabled = can_remove
    remove_row.operator('qcr.preset_remove', text='', icon='REMOVE').kind = kind

    buttons.separator()

    menu_id = ('QCR_MT_resolution_preset_menu'
               if kind == 'resolutions'
               else 'QCR_MT_proportion_preset_menu')
    buttons.menu(menu_id, icon='DOWNARROW_HLT', text='')

    buttons.separator()

    op = buttons.operator('qcr.preset_move', text='', icon='TRIA_UP')
    op.kind = kind
    op.direction = 'UP'

    op = buttons.operator('qcr.preset_move', text='', icon='TRIA_DOWN')
    op.kind = kind
    op.direction = 'DOWN'

    if not 0 <= i < len(rows):
        layout.label(text='Select a preset', icon='INFO')
        return
    
    item = rows[i]
    can_edit = not item.is_builtin

    name_row = layout.row(align=True)
    name_row.enabled = can_edit
    name_row.prop(item, 'label', text='Name')

    layout.prop(item, 'enabled', text='Show')

    for axis, suffix in (('x', 'X'), ('y', 'Y')):
        line = layout.row(align=True)
        line.enabled = can_edit
        line.prop(item, axis, text=cfg['title'] + ' ' + suffix)


def _configure_menu(panel, context):
    # 面板绘制期间禁止写入 ID 属性；菜单状态在交互回调中已刷新。
    pass


class QCR_ResolutionListPanel(bpy.types.Panel):
    bl_idname = 'VIEW3D_PT_qcr_resolution_presets'
    bl_label = 'Resolution Format Preset'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCR'
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 10

    def draw(self, context):
        _configure_menu(self, context)
        _layout(self.layout, context, 'resolutions')


class QCR_ProportionListPanel(bpy.types.Panel):
    bl_idname = 'VIEW3D_PT_qcr_proportion_presets'
    bl_label = 'Resolution Proportion Preset'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCR'
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 11

    def draw(self, context):
        _configure_menu(self, context)
        _layout(self.layout, context, 'proportions')


def editable(context, kind, field):
    if context.scene is None:
        return False
    props = context.scene.qcr_properties
    rows = _rows(props, kind)
    i = getattr(props, _PROP[kind]['index'])
    if not 0 <= i < len(rows):
        return False
    return field in {'enabled', 'remove'} or (field in {'x', 'y'} and not rows[i].is_builtin)
