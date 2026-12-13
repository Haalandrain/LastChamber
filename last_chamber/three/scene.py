"""Real geometry, dynamic shadows, camera movement and view-space picking."""

from math import sin, cos, pi, exp
from random import Random
from panda3d.core import (
    BitMask32,
    CardMaker,
    Filename,
    GraphicsOutput,
    NodePath,
    OrthographicLens,
    Point2,
    Point3,
    Shader,
    Texture,
    Vec3,
    Vec4,
    TransparencyAttrib,
    CollisionBox,
    CollisionNode,
    CollisionRay,
    CollisionTraverser,
    CollisionHandlerQueue,
)
from direct.filter.FilterManager import FilterManager

from .displays import Display, health, counter, text_plate, inventory, AMBER, RED, TEAL, BLUE
from ..items import Item
from ..player import Side

SHADOW = BitMask32.bit(1)
PICK = BitMask32.bit(3)


def filename(path):
    return Filename.fromOsSpecific(str(path))


def glow(parent, pos, w, h, color):
    maker = CardMaker("light")
    maker.setFrame(-w / 2, w / 2, -h / 2, h / 2)
    node = parent.attachNewNode(maker.generate())
    node.setPos(*pos)
    node.setColor(*color)
    node.setShaderOff(20)
    node.setLightOff()
    node.hide(SHADOW)
    return node


class Room:
    def __init__(self, app):
        self.app = app
        self.root = app.render.attachNewNode("pressure testing room")
        self.assets = app.assets
        self.root.setShader(self.shader("metal"))
        self.root.setShaderInput("highlight", 0.0)
        self.root.setShaderInput("lamps", Vec4(1, 0, 0, 0))
        self.root.setShaderInput("eye", Vec3(0, -6, 4))
        self.root.setShaderInput(
            "patina", app.loader.loadTexture(filename(self.assets / "surface/patina.png"))
        )
        self.root.setTwoSided(True)
        self._shadows()
        self.filters = None
        self.quality = ""
        self.pickables = {}
        self.targets = {}
        self.panels = {}
        self._picking()
        self.model("room")
        self.model("bench")
        self.fan = self.model("fan", (0, 5.39, 2.96))
        self.lamp = self.model("lamp", (-1.6, -1.4, 5.4))
        self.dealer = self.root.attachNewNode("warden")
        self.dealer.setPos(0, 2.55, 0.28)
        self.dealer.setScale(1.13)
        self.body = self.model("coat", parent=self.dealer)
        self.head = self.model("mask", (0, -0.14, 2.2), self.dealer)
        self.eye = glow(self.head, (0, -0.62, 0.082), 0.76, 0.051, (1, 0.54, 0.12, 1))
        self.arms = []
        for side in (-1, 1):
            arm = self.model("arm", (1.18 * side, -0.03, 0.29), self.dealer)
            self.arms.append(arm)
        self.model("relay", (0, -0.78, 0))
        self.dial = self.model("dial", (0, -0.78, 0.482))
        self.hit("dial", self.dial, (0, 0, -0.12), (0.71, 0.64, 0.31))
        self.panel("player", (-3.04, 0.91, 0.77), 2.09, 0.99, -26, 12, (600, 285))
        self.panel("dealer", (3.04, 0.91, 0.77), 2.09, 0.99, -26, -12, (600, 285))
        self.lights = [
            glow(self.targets[name], (0, -0.044, 0.565), 0.75, 0.037, (1, 0.72, 0.32, 1))
            for name in ("player", "dealer")
        ]
        self.panel("meter", (0, 0.45, 0.58), 2.32, 0.954, -33, 0, (600, 249))
        self.panel("log", (2.93, -0.82, 0.43), 1.37, 0.56, -44, -12, (400, 160))
        self.panel("turn", (-2.93, -0.82, 0.43), 1.37, 0.56, -44, 12, (400, 160))
        for side, name in ((-1, "self"), (1, "opponent")):
            self.panel(name, (side * 1.52, -0.83, 0.278), 0.898, 0.424, -76, 0, (340, 158), case=False)
        self.items = {}
        self.item_labels = {}
        for item in Item:
            x = item.value - 2.5
            node = self.model("item" + str(item.value), (x, -1.96, 0.141))
            node.setH((-23, -12, 16, -15, 19, 9)[item])
            node.setScale(0.85)
            self.items[item] = node
            tag = "item" + str(item.value)
            socket = self.root.attachNewNode("tray " + tag)
            socket.setPos(x, -2.02, 0.22)
            self.hit(tag, socket, (0, 0, 0), (0.465, 0.49, 0.19), node)
            label = Display(socket, tag, (300, 68), (-0.432, 0.432, -0.098, 0.098))
            label.node.setPos(0, -0.49, -0.05)
            label.node.setP(-62)
            self.item_labels[item] = label
        self.dust = []
        rng = Random(42)
        for i in range(68):
            x, y, z = rng.uniform(-5, 5), rng.uniform(-2, 4), rng.uniform(0.5, 4.5)
            mote = glow(self.root, (x, y, z), 0.009, 0.009, (0.94, 0.82, 0.65, 0.38))
            mote.setTransparency(TransparencyAttrib.MAlpha)
            self.dust.append((mote, x, y, z))
        self.sparks = []
        for i in range(16):
            spark = glow(self.root, (0, 0, 0), 0.028, 0.062, (1, 0.69, 0.32, 1))
            spark.setTransparency(TransparencyAttrib.MAlpha)
            spark.hide()
            self.sparks.append(spark)
        self.camera_pos = Vec3(-2, -4.6, 2.77)
        self.aim = Vec3(-1.1, 2, 1.92)
        self.hover = ""
        self.set_quality(app.settings.quality)

    def shader(self, name):
        path = self.assets / "shaders" / name
        return Shader.load(
            Shader.SL_GLSL, filename(path.with_suffix(".vert")), filename(path.with_suffix(".frag"))
        )

    def model(self, name, pos=(0, 0, 0), parent=None):
        node = self.app.loader.loadModel(filename(self.assets / "models" / (name + ".bam")))
        node.reparentTo(parent or self.root)
        node.setPos(*pos)
        return node

    def panel(self, name, position, w, h, pitch, heading, size, case=True):
        stand = self.root.attachNewNode(name)
        stand.setPos(*position)
        stand.setHpr(heading, pitch, 0)
        if case:
            housing = self.model("meter", parent=stand)
            housing.setScale(w, 1, h)
        surface = Display(stand, name, size, (-w / 2, w / 2, -h / 2, h / 2))
        surface.node.setY(-0.095 if case else -0.065)
        self.panels[name] = surface
        self.hit(name, stand, (0, 0, 0), (w * 0.53, 0.10, h * 0.56))

    def _shadows(self):
        app = self.app
        app.cam.node().setCameraMask(BitMask32.bit(0))
        self.shadow_buffer = app.win.makeTextureBuffer("key light", 1536, 1536)
        self.shadow_buffer.setSort(-200)
        depth = Texture("depth")
        depth.setFormat(Texture.FDepthComponent)
        depth.setMinfilter(Texture.FTNearest)
        depth.setMagfilter(Texture.FTNearest)
        self.shadow_buffer.addRenderTexture(depth, GraphicsOutput.RTMBindOrCopy, GraphicsOutput.RTPDepth)
        lens = OrthographicLens()
        lens.setFilmSize(12, 12)
        lens.setNearFar(0.1, 20)
        cam = app.makeCamera(self.shadow_buffer, lens=lens, scene=app.render, mask=SHADOW)
        cam.reparentTo(app.render)
        cam.setPos(-1.6, -1.4, 5.4)
        cam.lookAt(0, 1, 0)
        state = NodePath("depth only")
        state.setShaderOff(100)
        state.setLightOff(100)
        state.setTextureOff(100)
        cam.node().setInitialState(state.getState())
        self.root.setShaderInput("depthMap", depth)
        self.root.setShaderInput("shadowVP", app.render.getMat(cam) * lens.getProjectionMat())

    def set_quality(self, quality):
        if self.quality == quality:
            return
        self.quality = quality
        level = ("low", "medium", "high").index(quality)
        self.root.setShaderInput("grade", float(level))
        self.shadow_buffer.setActive(level > 0)
        if self.filters:
            self.filters.cleanup()
            self.filters = None
        if level:
            self.filters = FilterManager(self.app.win, self.app.cam)
            color = Texture("lit")
            depth = Texture("distance")
            self.quad = self.filters.renderSceneInto(colortex=color, depthtex=depth)
            self.quad.setShader(self.shader("lens"))
            self.quad.setShaderInput("scene", color)
            self.quad.setShaderInput("depthTex", depth)
            self.quad.setShaderInput("fx", Vec4(0, 0, 0, 0))
        for i, (mote, *_) in enumerate(self.dust):
            mote.show(BitMask32.bit(0)) if i < level * 34 else mote.hide(BitMask32.bit(0))

    def _picking(self):
        self.traverser = CollisionTraverser("cursor")
        self.hits = CollisionHandlerQueue()
        node = CollisionNode("cursor")
        node.setFromCollideMask(PICK)
        node.setIntoCollideMask(BitMask32.allOff())
        self.ray = CollisionRay()
        node.addSolid(self.ray)
        self.traverser.addCollider(self.app.cam.attachNewNode(node), self.hits)

    def hit(self, name, parent, center, extent, model=None):
        collider = CollisionNode(name)
        collider.setIntoCollideMask(PICK)
        collider.setFromCollideMask(BitMask32.allOff())
        collider.addSolid(CollisionBox(Point3(*center), *extent))
        parent.attachNewNode(collider)
        self.pickables[name] = model or parent
        self.targets[name] = parent

    def pick(self, mouse):
        self.ray.setFromLens(self.app.camNode, mouse.x, mouse.y)
        self.hits.clearEntries()
        self.traverser.traverse(self.root)
        if self.hits.getNumEntries():
            self.hits.sortEntries()
            return self.hits.getEntry(0).getIntoNodePath().getName()
        return ""

    def project(self, name):
        point = Point2()
        relative = self.app.cam.getRelativePoint(self.targets[name], Point3(0))
        assert self.app.camLens.project(relative, point), name
        return point

    def frame(self, dt, t, mouse):
        app = self.app
        view = app.match.view(Side.PLAYER) if app.match else None
        motion = not app.settings.reduced_motion
        e = app.event
        p = app.progress
        pulse = sin(p * pi) if e else 0
        shot = e and e.kind == "shot"
        live = shot and e.damage
        flash = max(0, 1 - abs(p - 0.26) * 7) if live and motion else 0
        self.fan.setR(t * 13)
        self.lamp.setR(1.7 * sin(0.6 * t))
        power = 1 + 0.018 * sin(7 * t) + 0.017 * sin(t * 19) if motion else 1.0
        self.root.setShaderInput("lamps", Vec4(power, flash, 0, 0))
        if self.filters:
            self.quad.setShaderInput("fx", Vec4(t, flash, int(self.quality == "high"), 0))
        for i, (mote, x, y, z) in enumerate(self.dust):
            if motion and self.quality != "low":
                mote.setPos(x + 0.083 * sin(t * 0.65 + i), y, z + 0.13 * sin(t * 0.4 + i))
        self._pose(t, view, e, pulse, mouse)
        self._items(view, e, pulse, p)
        self._camera(dt, t, mouse, view, e, pulse, flash)
        if view:
            self._readings(view, t, e, p)
        else:
            self._standby()
        hover = app.hover if app.page in ("play", "target") else ""
        if hover != self.hover:
            if self.hover in self.pickables:
                self.pickables[self.hover].clearShaderInput("highlight")
            if hover in self.pickables:
                self.pickables[hover].setShaderInput("highlight", 1.0)
            self.hover = hover

    def _pose(self, t, view, e, pulse, mouse):
        thinking = view and view.actor is Side.DEALER and not e
        strike = pulse if e and e.target is Side.DEALER and e.damage else 0
        lost = view and view.winner is Side.PLAYER
        won = view and view.winner is Side.DEALER
        reach = pulse if e and e.actor is Side.DEALER else 0
        self.head.setZ(2.18 + 0.017 * sin(t * 1.75) - (0.18 if lost else 0))
        self.head.setHpr(
            4 * sin(t * 0.87) + mouse.x * 6 + reach * 12,
            (21 if lost else -6 if won else 8 if thinking else 1) + reach * 13 - strike * 25,
            2 * sin(t * 0.8),
        )
        self.eye.setColor((0.16, 0.078, 0.042, 1) if lost else (1, 0.32 + 0.18 * sin(t * 2.4), 0.055, 1))
        self.body.setP(-strike * 6)
        for i, arm in enumerate(self.arms):
            use = reach if i == 0 else 0.25 * reach
            arm.setY(-0.03 - use * 0.55)
            arm.setP(-use * 24 + strike * 8 + 0.65 * sin(t * 1.9 + i))
            arm.setH((-12 + use * 38) * (1 if i == 0 else -1))
        self.dial.setZ(0.482 - (pulse * 0.101 if e and e.kind == "shot" else 0))
        self.dial.setH(360 * self.app.progress if e and e.kind == "reload" else 0)

    def _items(self, view, e, pulse, p):
        for item, node in self.items.items():
            available = view and view.players[Side.PLAYER].stock[item]
            using = e and e.item is item
            if not available and not using:
                node.hide()
                continue
            node.show()
            scale = 0.85
            start = Vec3(item.value - 2.5, -1.96, 0.141)
            if e and e.kind == "reload":
                scale *= max(0.001, min(1, p * 2.1 - item.value * 0.19))
                start.z += 0.28 * (1 - scale / 0.85)
            angle = (-23, -12, 16, -15, 19, 9)[item]
            if using:
                if e.actor is Side.DEALER:
                    start = Vec3(-0.55, 1.33, 0.7)
                destinations = (
                    (-0.23, -1.17, 1.3),
                    (-1.9, -0.4, 0.87),
                    (0.8, -0.55, 1.2),
                    (1.22, 1.45, 0.89),
                    (0, -0.62, 1.24),
                    (0, -0.45, 1.1),
                )
                target = Vec3(*destinations[item])
                if e.actor is Side.DEALER:
                    target = Vec3(-0.58, 0.92, 1.43)
                start += (target - start) * pulse
                scale *= min(1, (1 - p) * 5)
                angle += pulse * (150 if item is Item.CUFFS else 34)
            node.setScale(max(0.001, scale))
            node.setPos(start)
            node.setHpr(angle, (-43 if item is Item.LENS else 65) * pulse if using else 0, 0)
        for i, spark in enumerate(self.sparks):
            if not e or self.app.settings.reduced_motion or e.kind not in ("item", "shot"):
                spark.hide()
                continue
            spark.show(BitMask32.bit(0))
            a = i * 2.4
            smoke = e.item is Item.CIGARETTE
            radius = (0.17 if smoke else 0.86) * p
            pos = self.items[e.item].getPos() if e.kind == "item" else Vec3(0, -0.78, 0.5)
            spark.setPos(pos + Vec3(radius * cos(a), radius * sin(a), p * (0.5 + 0.12 * (i % 5))))
            spark.setR(i * 45 + p * 90)
            tint = (
                (0.76, 0.77, 0.75)
                if smoke
                else (0.41, 0.94, 1)
                if e.item is Item.INVERTER
                else (1, 0.64, 0.29)
            )
            spark.setColor(*tint, pulse * 0.7)
            spark.setScale(0.25 + p * 1.8 if smoke else pulse)

    def _camera(self, dt, t, mouse, view, e, pulse, flash):
        app = self.app
        pos = Vec3(0, -6.48, 4.52)
        aim = Vec3(0, 0, 1.28)
        if not view:
            pos = Vec3(-1.82 + 0.15 * sin(t * 0.25), -4.38, 2.85)
            aim = Vec3(-1.58, 2.1, 1.92)
        elif app.page in ("inspect", "log"):
            focus = self.targets[app.focus].getPos(self.root)
            aim = focus
            pos = focus + Vec3(0, -2.66, 2.2)
        elif app.page == "item":
            aim = Vec3(app.selection.value - 2.5, -1.96, 0.2)
            pos = aim + Vec3(0, -2.15, 2.22)
        elif view.winner is not None and not e:
            pos = Vec3(0.12, -3, 2.56)
            aim = Vec3(-1.16, 2, 2.37)
        elif e and e.actor is Side.DEALER:
            aim.z += pulse * 0.68
            pos.y += pulse * 0.61
        elif e and e.item is not None:
            pos.y += pulse * 0.48
            aim.z -= pulse * 0.45
        if not app.settings.reduced_motion:
            pos.x += mouse.x * 0.074 + flash * 0.05 * sin(t * 111)
            pos.z += flash * 0.064 * sin(t * 145)
            aim.x += mouse.x * 0.095
            aim.z += mouse.y * 0.052
        blend = 1 if app.settings.reduced_motion else 1 - exp(-6.8 * dt)
        self.camera_pos += (pos - self.camera_pos) * blend
        self.aim += (aim - self.aim) * blend
        app.camera.setPos(self.camera_pos)
        app.camera.lookAt(self.aim)
        self.root.setShaderInput("eye", self.camera_pos)

    def _readings(self, view, t, e, p):
        app = self.app
        for side, name in ((Side.PLAYER, "player"), (Side.DEALER, "dealer")):
            damage = bool(e and e.damage and e.target is side and p < 0.62)
            health(
                self.panels[name],
                side,
                view.players[side],
                view.winner is None and view.actor is side,
                t,
                damage,
            )
            light = (0.13, 0.14, 0.13, 1)
            if e and e.kind == "reload":
                light = (1, 0.68, 0.18, 1)
            elif view.winner is None and view.actor is side:
                light = (0.33, 1, 0.83, 1) if side is Side.PLAYER else (1, 0.25, 0.13, 1)
            self.lights[side].setColor(*light)
        roll = (
            int(78 * max(0, 1 - p * 2.4))
            if e and (e.kind in ("reload", "shot") or e.item in (Item.BEER, Item.INVERTER))
            else 0
        )
        counter(self.panels["meter"], view, app.settings.probability, roll)
        for item, panel in self.item_labels.items():
            inventory(panel, item, view.players[Side.PLAYER].stock[item])
        if e:
            status = e.title
            subtitle = "双方补给" if e.kind == "reload" else "行动反馈"
            color = RED if e.damage else AMBER
        elif view.winner is not None:
            status, subtitle, color = "已结束", "试验关闭", AMBER
        elif view.actor is Side.PLAYER:
            status, subtitle, color = "你的回合", "选择目标" if app.page == "target" else "等待输入", TEAL
        else:
            status, subtitle, color = "庄家回合", "判断中", RED
        text_plate(self.panels["turn"], status, subtitle, color)
        text_plate(self.panels["log"], "记录终端", "查看日志  L", BLUE)
        selected = app.page in ("target", "confirm")
        for name, title, key in (("self", "自己", "A"), ("opponent", "庄家", "D")):
            color = TEAL if name == "self" else RED
            text_plate(
                self.panels[name],
                title + "  " + key,
                "选择目标" if selected else "",
                color if selected else "#c2aa86",
            )

    def _standby(self):
        for light in self.lights:
            light.setColor(0.23, 0.21, 0.16, 1)
        for name, panel in self.panels.items():
            text_plate(
                panel,
                {
                    "player": "PLAYER",
                    "dealer": "DEALER",
                    "meter": "STANDBY",
                    "log": "LOG",
                    "turn": "LOCKED",
                    "self": "A",
                    "opponent": "D",
                }[name],
            )
        for item, panel in self.item_labels.items():
            inventory(panel, item, 0)
