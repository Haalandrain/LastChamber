"""Rendering for the menu, match, and dialogs. All state changes go through App."""

from math import cos, sin
from typing import TYPE_CHECKING

from .ammunition import Shell
from .dealer_ai import Difficulty
from .game import MODES, Shot
from .items import ITEMS, Item
from .player import Side
from .theme import AMBER, BG, DIM, HEIGHT, LINE, MUTED, PANEL, PLATE, RED, TEAL, TEXT, WIDTH, Hit, mix_color

if TYPE_CHECKING:
    from .interface import App


def draw(app: "App") -> None:
    board = app.board
    board.rect(0, 0, WIDTH, HEIGHT, BG)
    if app.match is None:
        _menu(app)
    else:
        _arena(app)
    if app.overlay:
        board.hits.clear()
        _dialog(app)


def _mark(board, x, y) -> None:
    board.rect(x, y, 32, 32, "#28211b", "#70513b")
    for offset in (0, 7, 14):
        board.line(x + 6 + offset, y + 23, x + 13 + offset, y + 9, color=AMBER, stroke=2)


def _menu(app: "App") -> None:
    b, profile = app.board, app.profile
    settings = profile.settings
    b.art("menu", 0, 0, WIDTH, HEIGHT)
    b.rect(0, 0, WIDTH, 82, "#101111", stipple="gray50")
    b.line(40, 80, 1240, 80, color="#51473a")
    _mark(b, 42, 25)
    b.text(86, 30, "闭锁试验场", size=18, bold=True)
    b.button("rules", 1032, 23, 96, 38, "规则", lambda: app.open_overlay("rules"))
    b.button("settings", 1140, 23, 100, 38, "设置", lambda: app.open_overlay("settings"))

    b.rect(48, 128, 29, 2, AMBER)
    b.text(87, 116, "单人回合制 · 概率对决", size=16, color=AMBER, bold=True)
    b.text(43, 147, "最后一发", size=91, bold=True)
    b.text(50, 254, "L A S T   C H A M B E R", size=25, color="#d7b383", bold=True, latin=True)
    b.text(50, 318, "装填灯亮起。你的对手已经就位。", size=19, color=MUTED)

    b.rect(44, 385, 497, 299, "#171918", "#4b4337")
    b.rect(44, 385, 3, 299, "#8d5b3c")
    b.text(65, 402, "对局模式", size=15, color=MUTED, bold=True)
    for i, (key, mode) in enumerate(MODES.items()):
        b.button(f"mode-{key}", 65 + i * 150, 430, 140, 42, mode.name,
                 lambda key=key: app.select("mode", key), style="selected" if settings.mode == key else "plain")
    mode = MODES[settings.mode]
    b.text(66, 483, f"{mode.hp} 点初始生命   /   每轮 {mode.minimum_shells}–{mode.maximum_shells} 发   /   补给 {mode.supply} 件", size=14, color=MUTED)
    b.text(65, 519, "庄家难度", size=15, color=MUTED, bold=True)
    for i, level in enumerate(Difficulty):
        b.button(f"level-{level.name}", 65 + i * 150, 546, 140, 42, level.value,
                 lambda level=level: app.select("difficulty", level.name), style="selected" if settings.difficulty == level.name else "plain")
    b.button("start", 65, 611, 440, 52, "开始对局", app.start_match, style="primary", size=20)

    b.rect(0, 721, WIDTH, 79, "#101111", stipple="gray50")
    b.line(40, 726, 1240, 726, color="#51473a")
    stats = profile.stats
    win_rate = f"{stats.wins / stats.completed:.0%}" if stats.completed else "—"
    b.text(48, 753, f"战绩   {stats.wins} 胜  /  {stats.losses} 负     胜率 {win_rate}     最佳连胜 {stats.best_streak}", size=15, color=MUTED)
    b.text(1238, 753, "F11  全屏", size=14, color=MUTED, anchor="ne")


def _arena(app: "App") -> None:
    b, match = app.board, app.match
    view = match.view(Side.PLAYER)
    player = view.players[Side.PLAYER]
    _mark(b, 40, 26)
    b.text(83, 28, "最后一发", size=23, bold=True)
    b.line(192, 32, 192, 54, color=LINE)
    b.text(208, 32, f"{match.mode.name}模式  /  {app.dealer.difficulty.value}庄家", size=16, color=MUTED)
    b.button("pause", 1124, 23, 116, 39, "暂停", lambda: app.open_overlay("pause"))
    b.line(40, 78, 1240, 78, color=LINE)

    b.art("arena", 40, 102, 772, 353)
    b.rect(40, 102, 772, 353, border="#68513d")
    b.rect(40, 233, 342, 222, "#0d0e0d", stipple="gray50")
    _health(b, view, Side.PLAYER, 58, 121)
    _health(b, view, Side.DEALER, 585, 121)
    _stage(app, view)
    _ammunition(b, view)
    _log(app)

    b.text(40, 474, "你的道具", size=19, bold=True)
    b.text(145, 477, f"库存 {sum(player.stock)} / 7", size=14, color=MUTED)
    can_act = app.can_act
    for item in Item:
        _item(app, view, item, 40 + item * 202, 510, can_act)

    b.line(40, 650, 1240, 650, color=LINE)
    b.button("shoot-opponent", 40, 669, 375, 66, Shot.OPPONENT.value,
             (lambda: app.human_action(Shot.OPPONENT)) if can_act else None,
             style="primary", key="D", size=21, hint="打出实弹会伤害庄家，射击后交出行动权。")
    b.button("shoot-self", 430, 669, 382, 66, Shot.SELF.value,
             (lambda: app.human_action(Shot.SELF)) if can_act else None,
             key="A", size=21, hint="打出空包弹可继续行动。实弹会伤害你，随后交出行动权。")
    b.rect(836, 669, 404, 66, PLATE, LINE)
    hovered = next((hit for hit in b.hits if hit.name == (b.hover or b.focus)), None)
    hint = hovered.hint if hovered and hovered.hint else ("使用道具可继续行动，射击前查看弹药读数。" if can_act else "当前动作结束后，射击与道具按钮会重新启用。")
    b.text(852, 681, "行动提示", size=13, color=AMBER, bold=True)
    b.text(852, 703, hint, size=13, color=MUTED, width=369)
    b.text(40, 761, "A / D  射击     1–6  道具     Esc  暂停", size=14, color=MUTED)
    b.text(1240, 761, "Tab  切换操作     Enter  选择", size=14, color=MUTED, anchor="ne")


def _health(b, view, side, x, y) -> None:
    player = view.players[side]
    color = TEAL if side is Side.PLAYER else RED
    active = view.actor is side and view.winner is None
    b.rect(x, y, 208, 86, "#171917", color if active else "#52463c")
    b.rect(x, y, 3, 86, color if active else "#52463c")
    b.text(x + 15, y + 10, "玩家 / 你" if side is Side.PLAYER else "机械庄家", size=16, color=TEXT, bold=True)
    b.text(x + 193, y + 11, f"{player.hp:02} / {player.maximum:02}", size=16, color=color, anchor="ne", latin=True)
    segment = (178 - (player.maximum - 1) * 4) / player.maximum
    for i in range(player.maximum):
        left = x + 15 + i * (segment + 4)
        b.rect(left, y + 44, segment, 8, color if player.hp > i else "#33332d")
    status = []
    if player.boosted:
        status.append("增伤 +1")
    if player.cuffed:
        status.append("下回受限")
    if side is Side.DEALER:
        status.append(f"库存 {sum(player.stock)}")
    b.text(x + 15, y + 60, "  ·  ".join(status) if status else "状态正常", size=13, color=AMBER if player.boosted or player.cuffed else MUTED)


def _stage(app: "App", view) -> None:
    b = app.board
    color = TEAL if view.actor is Side.PLAYER else AMBER
    state = "对局结束" if view.winner is not None else ("你的回合" if view.actor is Side.PLAYER else "庄家回合")
    label = "选择道具或射击目标" if view.actor is Side.PLAYER else "庄家正在判断下一步"
    effect = app.effect
    if effect:
        event = effect.event
        state = event.title
        label = event.detail
        if event.kind == "shot":
            state = "实弹命中" if event.damage else "空包弹"
        color = RED if event.damage else AMBER
        if not app.profile.settings.reduced_motion:
            _impact(b, event, effect.progress)
    b.line(63, 247, 88, 247, color=color, stroke=2)
    b.text(100, 234, f"第 {view.round_number:02} 轮", size=17, color=color, bold=True)
    b.text(62, 267, state, size=42, bold=True)
    b.text(64, 330, label, size=16, color=TEXT, width=306)
    if view.known_shell is not None:
        revealed = view.known_shell
        b.rect(64, 398, 157, 34, "#191917", "#5c4d3e")
        b.text(77, 404, f"待发  /  {revealed.value}", size=15, color=RED if revealed is Shell.LIVE else TEAL, bold=True)


def _impact(b, event, progress: float) -> None:
    if event.kind not in ("shot", "item", "reload"):
        return
    tint = RED if event.damage else AMBER
    if progress < 0.64:
        b.rect(42, 104, 768, 349, border=mix_color(tint, "#534135", min(1, progress * 1.55)), stroke=2)
    if event.kind != "shot" or not event.damage:
        return
    origin = 161 if event.target is Side.PLAYER else 689
    b.rect(origin - 104, 121, 208, 86, border=mix_color(RED, "#613e34", progress), stroke=3)
    for i in range(11):
        angle = i * 0.571
        radius = (25 + 42 * progress) * (0.8 + ((i * 7) % 5) * 0.12)
        x = origin + cos(angle) * radius
        y = 192 + sin(angle) * radius * 0.50
        length = 7 * (1 - progress)
        b.line(x, y, x + length * cos(angle), y + length * sin(angle), color=mix_color("#efb27b", "#483531", progress), stroke=2)


def _ammunition(b, view) -> None:
    b.rect(836, 102, 404, 164, PLATE, LINE)
    b.text(854, 116, "弹药读数", size=19, bold=True)
    b.text(1222, 118, f"剩余 {view.total} 发", size=14, color=MUTED, anchor="ne")
    b.line(854, 151, 1222, 151, color=LINE)
    b.text(854, 165, f"实弹  {view.live}", size=17, color=RED, bold=True)
    b.text(1036, 165, f"空包弹  {view.blank}", size=17, color=TEAL, bold=True)
    for left, count, color in ((854, view.live, RED), (1036, view.blank, TEAL)):
        for index in range(count):
            b.shell(left + index * 17, 194, color, scale=0.73)
        if not count:
            b.line(left, 204, left + 14, 204, color=DIM)
    probability = view.live_probability
    if probability is not None:
        b.text(854, 233, "下一发实弹概率", size=13, color=MUTED)
        b.rect(980, 239, 176, 5, "#30332e")
        if probability:
            b.rect(980, 239, 176 * probability, 5, RED)
        b.text(1222, 230, f"{probability:.0%}", size=19, color=TEXT, bold=True, anchor="ne", latin=True)


def _log(app: "App") -> None:
    b = app.board
    b.rect(836, 281, 404, 174, PLATE, LINE)
    b.text(854, 295, "回合日志", size=19, bold=True)
    b.button("log", 1157, 290, 65, 28, "全部", lambda: app.open_overlay("log"), size=13)
    b.line(854, 324, 1222, 324, color=LINE)
    for index, event in enumerate(reversed(app.match.history(Side.PLAYER, 4))):
        _log_row(b, event, 854, 334 + index * 27, size=13)


def _log_row(b, event, x, y, *, size=14) -> None:
    color = RED if event.damage else (TEAL if event.kind == "shot" else AMBER)
    if event.kind == "reload":
        color = DIM
    b.rect(x, y + 5, 4, 13, color)
    message = f"{event.title}  /  {event.detail}"
    b.text(x + 12, y, message, size=size, color=TEXT if event.damage else MUTED)


def _item(app, view, item, x, y, can_act) -> None:
    b, meta = app.board, ITEMS[item]
    count = view.players[Side.PLAYER].stock[item]
    name = f"item-{item.value}"
    reason = view.invalid_reason(item) if view.actor is Side.PLAYER else "等待庄家行动"
    enabled = can_act and not reason
    focused = name in (b.hover, b.focus)
    accent = meta.color if count else "#66695e"
    border = accent if focused else ("#524b40" if count else "#2d302c")
    b.rect(x, y, 190, 116, PANEL if count else "#151717", border)
    if enabled and focused:
        b.rect(x + 4, y + 4, 182, 108, border=accent)
    b.rect(x + 14, y + 13, 42, 42, "#171917", "#3b3b33")
    b.item_icon(item, x + 19, y + 18, accent)
    b.text(x + 162, y + 13, f"×{count}", size=19, color=accent, bold=True, anchor="ne", latin=True)
    b.key(x + 154, y + 82, str(item.value + 1), enabled=enabled)
    b.text(x + 14, y + 63, meta.name, size=17, color=TEXT if count else MUTED, bold=True)
    b.text(x + 14, y + 89, reason if count and reason and can_act else meta.summary, size=13, color=accent if count else DIM)
    command = (lambda: app.human_action(item)) if enabled else None
    b.hits.append(Hit(name, (x, y, 190, 116), command, meta.description))


def _dialog(app: "App") -> None:
    b = app.board
    panel = {
        "settings": (347, 196, 586, 400), "rules": (274, 86, 732, 628),
        "pause": (385, 218, 510, 364), "result": (323, 188, 634, 424),
        "log": (286, 107, 708, 586), "leave": (385, 244, 510, 312),
    }[app.overlay]
    x, y, w, h = panel
    b.rect(0, 0, WIDTH, HEIGHT, "#080909", stipple="gray50")
    b.rect(x + 7, y + 8, w, h, "#090a0a")
    b.rect(x, y, w, h, PLATE, "#665243")
    b.rect(x, y, w, 3, "#956149")
    if app.overlay == "rules":
        _rules(app, x, y, w)
    elif app.overlay == "settings":
        _settings(app, x, y, w)
    elif app.overlay == "result":
        _result(app, x, y, w)
    elif app.overlay == "log":
        _expanded_log(app, x, y, w)
    elif app.overlay == "pause":
        b.text(x + 27, y + 24, "对局已暂停", size=30, bold=True)
        b.text(x + 28, y + 79, "继续对局后，庄家会从当前状态行动。", size=15, color=MUTED)
        b.button("resume", x + 28, y + 124, w - 56, 51, "继续对局", app.close_overlay, style="primary", size=19)
        b.button("pause-settings", x + 28, y + 190, 220, 45, "设置", lambda: app.open_overlay("settings"))
        b.button("pause-rules", x + 262, y + 190, 220, 45, "规则", lambda: app.open_overlay("rules"))
        b.button("leave", x + 28, y + 250, w - 56, 45, "返回主菜单", lambda: app.open_overlay("leave"))
        b.text(x + 28, y + 318, "Esc  继续对局", size=14, color=MUTED)
    else:
        b.text(x + 27, y + 26, "结束当前对局？", size=29, bold=True)
        b.text(x + 28, y + 89, "返回主菜单会清除本局进度。", size=17, color=MUTED)
        b.button("cancel-leave", x + 28, y + 166, w - 56, 48, "保留对局", app.close_overlay, style="primary")
        b.button("confirm-leave", x + 28, y + 226, w - 56, 47, "结束并返回主菜单", app.go_menu)


def _settings(app: "App", x, y, w) -> None:
    b, settings = app.board, app.profile.settings
    b.text(x + 27, y + 24, "游戏设置", size=30, bold=True)
    rows = (
        ("sound", "音效", "播放射击、装填和道具的声音。"),
        ("reduced_motion", "减少动画", "简化命中动画，加快回合反馈。"),
        ("fullscreen", "全屏", "F11 也可切换。"),
    )
    for i, (key, title, detail) in enumerate(rows):
        top = y + 89 + 69 * i
        b.line(x + 27, top, x + w - 27, top)
        b.text(x + 28, top + 9, title, size=17, bold=True)
        b.text(x + 28, top + 37, detail, size=14, color=MUTED)
        value = getattr(settings, key)
        b.button(f"toggle-{key}", x + w - 117, top + 15, 90, 38, "开启" if value else "关闭",
                 lambda key=key, value=value: app.select(key, not value), style="selected" if value else "plain")
    if app.save_error:
        b.text(x + 28, y + 302, "本地设置保存失败，本次改动仍可使用。", size=14, color=RED)
    b.button("close", x + w - 152, y + 332, 125, 43, "完成", app.close_overlay, style="primary")


def _rules(app: "App", x, y, w) -> None:
    b = app.board
    b.text(x + 27, y + 23, "对局规则", size=30, bold=True)
    b.text(x + 28, y + 71, "生命归零即输。弹药耗尽时自动装填，双方同时获得补给。", size=16, color=MUTED)
    for index, (title, text) in enumerate((
        ("对准庄家  /  D", "实弹使庄家失去生命。无论弹种，射击后交出行动权。"),
        ("对准自己  /  A", "实弹使你失去生命并交出行动权。空包弹让你继续行动。"),
    )):
        start = y + 108 + index * 69
        b.rect(x + 28, start, w - 56, 57, PANEL, LINE)
        b.text(x + 40, start + 7, title, size=16, color=AMBER, bold=True)
        b.text(x + 40, start + 31, text, size=14, color=MUTED)
    b.text(x + 28, y + 250, "道具说明  /  1–6", size=17, bold=True)
    for index, (item, meta) in enumerate(ITEMS.items()):
        start = y + 284 + index * 43
        b.line(x + 28, start, x + w - 28, start)
        b.text(x + 29, start + 8, meta.name, size=15, color=meta.color, bold=True)
        b.text(x + 138, start + 8, meta.description, size=14, color=MUTED)
    b.button("close", x + w - 152, y + 559, 125, 43, "返回", app.close_overlay, style="primary")


def _result(app: "App", x, y, w) -> None:
    b, match = app.board, app.match
    won = match.view(Side.PLAYER).winner is Side.PLAYER
    b.text(x + 28, y + 27, "试验结束", size=16, color=AMBER, bold=True)
    b.text(x + 27, y + 57, "你赢了" if won else "庄家获胜", size=48, color=TEAL if won else RED, bold=True)
    view = match.view(Side.PLAYER)
    b.text(x + 28, y + 126, f"{match.mode.name}模式  /  {app.dealer.difficulty.value}庄家", size=16, color=MUTED)
    for i, (label, value) in enumerate((
        ("装填轮数", view.round_number), ("你的射击", match.totals.shots), ("你的实弹", match.totals.live_shots), ("道具使用", match.totals.items_used),
    )):
        left = x + 28 + 147 * i
        b.rect(left, y + 174, 137, 87, PANEL, LINE)
        b.text(left + 12, y + 187, label, size=14, color=MUTED)
        b.text(left + 12, y + 213, f"{value:02}", size=26, color=TEXT, bold=True, latin=True)
    stats = app.profile.stats
    b.text(x + 28, y + 277, f"累计 {stats.wins} 胜 / {stats.losses} 负     最佳连胜 {stats.best_streak}", size=15, color=MUTED)
    if app.save_error:
        b.text(x + 28, y + 303, "本局战绩暂未写入本地。", size=14, color=RED)
    b.button("menu", x + 28, y + 348, 276, 49, "返回主菜单", app.go_menu)
    b.button("rematch", x + 318, y + 348, 288, 49, "再来一局", app.start_match, style="primary", size=18)


def _expanded_log(app: "App", x, y, w) -> None:
    b = app.board
    b.text(x + 27, y + 24, "回合日志", size=30, bold=True)
    records = app.match.history(Side.PLAYER, None)
    offset = app.log_page * 11
    for index, event in enumerate(list(reversed(records))[offset:offset + 11]):
        yrow = y + 86 + index * 37
        b.line(x + 28, yrow, x + w - 28, yrow)
        _log_row(b, event, x + 28, yrow + 8, size=15)
    b.button("newer", x + 28, y + 515, 106, 42, "较新", (lambda: app.change_log_page(-1)) if offset else None)
    b.button("older", x + 145, y + 515, 106, 42, "较早", (lambda: app.change_log_page(1)) if offset + 11 < len(records) else None)
    b.text(x + 268, y + 526, f"第 {app.log_page + 1} / {(len(records) + 10) // 11} 页", size=15, color=MUTED)
    b.button("close", x + w - 153, y + 515, 125, 42, "返回", app.close_overlay, style="primary")
