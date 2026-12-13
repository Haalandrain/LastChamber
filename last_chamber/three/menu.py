"""Overlay for menus, contextual captions and confirmations."""

from PIL import Image
from .displays import Display, label, AMBER, CREAM, DIM, TEAL, RED
from ..dealer_ai import Difficulty
from ..game import MODES, Shot
from ..items import ITEMS
from ..player import Side

RESOLUTIONS = ("1280x720", "1600x900", "1920x1080", "2560x1440")
LEVELS = ("low", "medium", "high")


class Menu:
    def __init__(self, app):
        self.app = app
        self.overlay = Display(app.render2d, "menus", (1600, 900), (-1, 1, -1, 1), True)
        self.overlay.node.setBin("fixed", 40)
        self.controls = []
        self.hot = ""
        self.last = None
        self.gradient = Image.new("RGBA", (1600, 1))
        self.gradient.putdata([(7, 11, 12, int(243 * max(0, 1 - (x / 982) ** 2))) for x in range(1600)])
        self.gradient = self.gradient.resize((1600, 900))

    def hit(self, mouse):
        x, y = 800 * (1 + mouse.x), 450 * (1 - mouse.y)
        for name, a, b, w, h in self.controls:
            if a <= x < a + w and b <= y < b + h:
                return name
        return ""

    def button(self, key, x, y, w, h, title, kind="", size=24):
        hot = key == self.hot
        bg, edge, ink = ("#202727", "#4a504b", CREAM)
        if kind == "chosen":
            bg, edge, ink = "#3f3023", "#b57b4d", AMBER
        if kind == "primary":
            bg, edge, ink = "#a5412c", "#e57a53", "#fff0d7"
        if hot:
            bg, edge, ink = ("#ca5939" if kind == "primary" else "#493826", AMBER, "#fff4dc")
        d = self.draw
        d.rectangle((x, y, x + w, y + h), fill=bg, outline=edge, width=2)
        if kind or hot:
            d.rectangle((x, y, x + 4, y + h), fill=edge)
        label(d, x + w / 2, y + h / 2 - 2, title, size, ink, "bold", "mm")
        self.controls.append((key, x, y, w, h))

    def row(self, title, keys, values, selected, y, x=104, w=490):
        label(self.draw, x, y, title, 22, DIM, "bold")
        width = (w - 10 * (len(keys) - 1)) / len(keys)
        for i, (key, value) in enumerate(zip(keys, values)):
            self.button(
                key, x + (width + 10) * i, y + 26, width, 55, value, "chosen" if key == selected else "", 22
            )

    def plate(self, title):
        d = self.draw
        d.rectangle((0, 0, 1600, 900), fill=(0, 3, 5, 149))
        d.rectangle((349, 77, 1251, 823), fill=(16, 22, 23, 251), outline="#675642", width=2)
        d.rectangle((350, 77, 1250, 82), fill="#ae6444")
        label(d, 403, 147, title, 44, CREAM, "bold")
        d.line((404, 203, 1196, 203), fill="#565247", width=2)

    def update(self):
        a = self.app
        event = a.event
        # Cache the UI between actions. Mouse movement over the 3D scene stays on the GPU.
        key = (
            a.page,
            self.hot,
            a.hover,
            a.selection,
            a.focus,
            a.log_page,
            repr(a.settings),
            a.notice,
            event,
            a.match,
            a.revision,
            a.save_failed,
        )
        if key == self.last:
            return
        self.last = key
        self.controls.clear()
        self.draw = self.overlay.begin((0, 0, 0, 0))
        if a.page == "home":
            self.home()
        elif a.page == "settings":
            self.settings()
        elif a.page == "rules":
            self.rules()
        elif a.page == "stats":
            self.stats()
        elif a.page == "pause":
            self.plate("对局暂停")
            for i, (key, title) in enumerate(
                (
                    ("back", "继续对局"),
                    ("settings", "设置"),
                    ("rules", "规则"),
                    ("leave", "返回主菜单"),
                    ("quit", "退出游戏"),
                )
            ):
                self.button(key, 505, 253 + i * 101, 590, 71, title, "primary" if i == 0 else "")
        elif a.page == "leave":
            self.plate("结束当前对局？")
            label(self.draw, 405, 304, "回到主菜单将丢失本局进度。未结算的对局不计入战绩。", 24)
            self.button("back", 405, 666, 380, 73, "继续保留", "primary")
            self.button("home", 815, 666, 380, 73, "结束并返回")
        elif a.page == "log":
            self.log()
        elif a.page == "result":
            self.result()
        else:
            self.play()
        if a.save_failed:
            label(self.draw, 800, 866, "本地存储暂不可用，当前更改仅在本次运行生效。", 20, RED, "zh", "mm")
        self.overlay.upload()

    def home(self):
        a = self.app
        s = a.settings
        self.overlay.image.paste(self.gradient, (0, 0))
        d = self.draw
        for x in (106, 119, 132):
            d.line((x, 103, x + 12, 78), fill=AMBER, width=5)
        label(d, 167, 89, "闭锁试验场     /     单人对决", 23, AMBER, "bold")
        label(d, 96, 204, "最后一发", 122, CREAM, "bold")
        label(d, 108, 300, "L A S T    C H A M B E R", 33, AMBER, "title")
        self.row("对局模式", list(MODES), [mode.name for mode in MODES.values()], s.mode, 395)
        mode = MODES[s.mode]
        label(
            d,
            104,
            511,
            f"{mode.hp} 点生命     /     每轮 {mode.minimum_shells}–{mode.maximum_shells} 发     /     补给 {mode.supply} 件",
            21,
            DIM,
        )
        self.row("庄家难度", [v.name for v in Difficulty], [v.value for v in Difficulty], s.difficulty, 583)
        self.button("start", 104, 706, 490, 78, "开始对局", "primary", 30)
        for i, (key, title) in enumerate(
            (("rules", "规则"), ("settings", "设置"), ("stats", "战绩"), ("quit", "退出"))
        ):
            self.button(key, 104 + i * 125, 804, 115, 52, title, size=21)

    def settings(self):
        s = self.app.settings
        self.plate("游戏设置")
        for i, (key, name) in enumerate(
            (
                ("sound", "环境音与音效"),
                ("fullscreen", "全屏显示    F11"),
                ("probability", "显示实弹概率"),
                ("reduced_motion", "减少镜头运动与闪光"),
            )
        ):
            y = 242 + 68 * i
            label(self.draw, 405, y + 12, name, 25)
            value = getattr(s, key)
            self.button(key, 1044, y - 12, 150, 51, "开启" if value else "关闭", "chosen" if value else "")
        self.row("画质", LEVELS, ("低", "中", "高"), s.quality, 528, 405, 789)
        self.row(
            "窗口分辨率",
            RESOLUTIONS,
            [v.replace("x", " × ") for v in RESOLUTIONS],
            s.resolution,
            641,
            405,
            789,
        )
        self.button("back", 990, 747, 205, 53, "完成", "primary")

    def rules(self):
        self.plate("对局规则")
        d = self.draw
        for i, text in enumerate(
            (
                "点击中央红色脉冲盘，再选目标并确认。任一方生命归零即结束。",
                "D 对准庄家，射击后换手。A 对准自己，空包弹可继续行动。",
                "实弹扣 1 点生命。弹药耗尽自动装填，每轮补给道具，最多 7 件。",
                "点击仪表可放大读数。L 打开记录，Esc 暂停或返回。",
            )
        ):
            label(d, 404, 244 + i * 42, text, 22)
        for i, meta in enumerate(ITEMS.values()):
            y = 438 + i * 49
            label(d, 405, y, f"{i + 1}   {meta.name}", 23, meta.color, "bold")
            label(d, 550, y, meta.description, 19, DIM)
        self.button("back", 990, 747, 205, 53, "返回", "primary")

    def stats(self):
        self.plate("历史战绩")
        stats = self.app.profile.stats
        rate = f"{stats.wins / stats.completed:.1%}" if stats.completed else "—"
        for i, (key, value) in enumerate(
            (
                ("累计对局", stats.completed),
                ("胜利", stats.wins),
                ("失败", stats.losses),
                ("胜率", rate),
                ("当前连胜", stats.current_streak),
                ("最佳连胜", stats.best_streak),
            )
        ):
            y = 259 + i * 76
            label(self.draw, 405, y, key, 25, DIM)
            label(self.draw, 1193, y, value, 39, TEAL, "number", "rm")
        self.button("back", 990, 747, 205, 53, "返回", "primary")

    def log(self):
        self.plate("记录终端")
        a = self.app
        records = a.match.history(Side.PLAYER, None)[::-1]
        index = a.log_page * 10
        for i, e in enumerate(records[index : index + 10]):
            y = 249 + i * 48
            label(self.draw, 405, y, e.title, 21, RED if e.damage else AMBER, "bold")
            label(self.draw, 575, y, e.detail, 21)
        if index:
            self.button("newer", 405, 747, 142, 53, "较新")
        if index + 10 < len(records):
            self.button("older", 562, 747, 142, 53, "较早")
        label(self.draw, 812, 772, f"{a.log_page + 1} / {(len(records) + 9) // 10}", 24, DIM, "number")
        self.button("back", 990, 747, 205, 53, "返回", "primary")

    def result(self):
        a = self.app
        won = a.match.view(Side.PLAYER).winner is Side.PLAYER
        totals = a.match.totals
        stats = a.profile.stats
        d = self.draw
        d.rectangle((0, 0, 656, 900), fill=(10, 15, 16, 237))
        label(
            d,
            74,
            105,
            "试验结束   /   " + a.match.mode.name + " · " + a.ai.difficulty.value,
            24,
            AMBER,
            "bold",
        )
        label(d, 68, 204, "你赢了" if won else "庄家获胜", 80, TEAL if won else RED, "bold")
        seconds = int(a.elapsed)
        results = (
            ("对局时长", f"{seconds // 60:02}:{seconds % 60:02}"),
            ("装填轮数", a.match.view(Side.PLAYER).round_number),
            ("射击次数", totals.shots),
            ("使用道具", totals.items_used),
            ("造成伤害", totals.dealt),
            ("承受伤害", totals.received),
            ("历史胜率", f"{stats.wins / stats.completed:.1%}"),
        )
        for i, (name, value) in enumerate(results):
            y = 327 + 56 * i
            label(d, 75, y, name, 24, DIM)
            label(d, 563, y, value, 30, CREAM, "number", "rm")
            d.line((75, y + 28, 565, y + 28), fill="#3a3a33")
        self.button("home", 74, 754, 222, 73, "主菜单")
        self.button("start", 314, 754, 252, 73, "再来一局", "primary")

    def play(self):
        a = self.app
        d = self.draw
        if a.page in ("item", "confirm", "inspect"):
            d.rectangle((0, 705, 1600, 900), fill=(9, 14, 15, 238))
            if a.page == "inspect":
                label(d, 90, 785, "仪表特写", 38, AMBER, "bold")
                self.button("back", 1260, 765, 235, 65, "返回  Esc")
                return
            if a.page == "item":
                meta = ITEMS[a.selection]
                title, description = meta.name, meta.description
            else:
                title = a.selection.value
                description = (
                    "空包弹可继续行动，实弹会使你受伤。"
                    if a.selection is Shot.SELF
                    else "本次射击结束后交出行动权。"
                )
            label(d, 87, 765, title, 39, AMBER, "bold")
            label(d, 89, 830, description, 25, CREAM)
            self.button("back", 1029, 769, 211, 68, "取消  Esc")
            self.button("apply", 1260, 769, 253, 68, "确认  Enter", "primary")
            return
        if a.page == "target":
            message = "选择目标     A  自己        D  庄家        右键取消"
        elif a.event:
            message = a.event.title + "    /    " + a.event.detail
        elif a.notice:
            message = a.notice
        elif a.hover.startswith("item"):
            item = next(k for k in ITEMS if k.value == int(a.hover[-1]))
            view = a.match.view(Side.PLAYER)
            hint = view.invalid_reason(item) if a.ready else "等待行动"
            message = ITEMS[item].name + "    /    " + (hint or ITEMS[item].description)
        else:
            message = {
                "player": "查看玩家监测器",
                "dealer": "查看庄家监测器",
                "meter": "查看弹药计数仪",
                "dial": "点击脉冲盘选择目标",
                "self": "A   对准自己",
                "opponent": "D   对准庄家",
                "log": "L   查看回合日志",
                "turn": "查看行动指示器",
            }.get(a.hover, "")
        if not message and a.ready and a.match.totals.shots == 0:
            message = "点击红色脉冲盘选择目标，或点击道具使用"
        if message:
            width = max(355, len(message) * 23 + 75)
            d.rounded_rectangle(
                (800 - width / 2, 20, 800 + width / 2, 76), 6, fill=(9, 14, 15, 232), outline="#79634a"
            )
            label(d, 800, 47, message, 22, CREAM, "bold", "mm")
        self.button("pause", 1455, 22, 119, 47, "暂停  Esc", size=19)
