"""The new carrier. Change the numbers in `Spec` and rebuild: hull, bulkheads, engines, controls and plating all follow."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from .evade import Guard
from .fandrive import FanDrive
from .airops import Tower
from .approach import ApproachAid
from .deckgear import Holdback, Lift, Wire, deck_computer
from .micro import micro
from .helm import helm_computer
from .surround import Surround
from .importer import main_parts, place
from .panel import switches
from .bay import Bay
from .control_room import Console, two_helms
from .parts import part
from .piping import Pipes
from .services import Bilge, lights
from .shapes import Loft
from .status import Status
from .structure import Structure
from .vehicle import IDENTITY, Vehicle, rot

STILL = ((-1, 0, 0), (0, -1, 0), (0, 0, 1))
FACE_AFT = rot(x="+x", y="-z")      # wall-mounted, upright, looking astern
FACE_FORE = rot(x="-x", y="+z")     # the same, looking ahead
FACE_DIAL = rot(x="-x", y="-z")     # the same for dials, whose upright is the other way round
DOWN = STILL                    # part hanging under a surface, fore-aft axis unchanged
JET_FUEL = dict(fluid_type=2, fluid_filter=4294967295)

# Finished launchers from the workshop, bolted to the deck as they are. Only the seat, screens and switches their operator uses stand on the bridge, to each other as in the original.
# file, place, heading, (how far the controls move, {their cells in the file: new label or None}), stand that carries the screens on the bridge (two corners)
# passes a press of the trigger to one rack; to the next one only for a press that begins after the last round of the first has gone
# the hardpoints of the Pantsir's spare missiles (tools/pantsir_spares.py prints them). Its own computer says "launched" at every shot, also after its twelfth: from then on the shot comes from here
PANTSIR_SPARES = [(59, 14, -18), (75, 14, -18), (59, 13, -18), (75, 13, -18), (59, 12, -18), (75, 12, -18), (59, 11, -18), (75, 11, -18), (59, 10, -18), (75, 10, -18), (59, 9, -18), (75, 9, -18)]
SPARES = "n,full,last,h=0,0,false,{} function onTick() local l,c=input.getBool(1),input.getNumber(1) full=c>=12 and full+1 or 0 if l and not last and full>30 and n<12 then n=n+1 h[n]=120 end last=l for i=1,12 do h[i]=math.max(0,(h[i] or 0)-1) output.setBool(i,h[i]>0) end output.setNumber(1,n) end"
NEXT = "held,past=false,false function onTick() local p,e=input.getBool(1),input.getBool(2) if p and not held then past=e end held=p output.setBool(1,p and not past) output.setBool(2,p and past) end"

LAUNCHERS = {
    "smithy": ("vls.xml", (38, 5, -92), 90, ((-5, 15, 30), {(-26, -2, -3): "Launcher seat", (-26, 1, 2): "Launcher screen", (-23, -1, 1): None, (-23, 1, 1): None}), ((36, 18, -40), (36, 23, -32))),
    "claymore": ("claymore.xml", (37, 6, -67), 0, ((-6, 16, 52), {(-1, -4, -21): "Launcher seat", (3, -1, -21): "Launcher screen", (3, -1, -23): "Launcher camera", (3, 0, -23): "Launcher radar warning", (2, -1, -19): "Launcher turret heading",
        (2, -2, -20): None, (2, -2, -21): None, (2, -2, -22): None, (2, 0, -19): None, (0, 0, -19): None, (3, -2, -23): None}), ((35, 18, -40), (35, 23, -32))),
}


@dataclass
class Spec:
    paint: str = "4A5058"
    deck_paint: str = "33383D"
    lines: tuple = ("wires",)                 # painted lines besides the centre line and the hook boxes: "edges", "wires", "take-off", "lift". Each costs 500-1,500: they break up the large plates
    bottom_paint: str = "5A1E1E"
    profile: list = field(default_factory=lambda: [(-45, 48), (1, 48)])     # (height, half-width). Upright sides: 15,000 cheaper than sloping ones ([(-45, 41), (-43, 41), (-7, 50), (1, 48)]), which are only for show
    taper: list = field(default_factory=lambda: [(-200, 0), (96, 0), (200, -26)])                            # (length, half-width change)
    island: tuple = (34, [(1, 12), (33, 4)], [(-20, -10), (-10, 0), (20, 0), (30, -10)], -30)                # x, profile, taper, shift along the ship
    bridge_floor: int = 17
    hangar_floor: int = -27
    bulkheads: tuple = tuple(range(-160, 180, 33))      # 32 cells between them: two plates of 16, whole. The same for the keel walls (with 28 and 18 cells the hull took 270 plates more)
    keel_walls: tuple = (-15, 14)
    engines: tuple = (-34, -23, 0, 23, 34)      # far apart: she is steered by the difference in thrust
    engine_rooms: tuple = (-31, -20)          # turbine heights: one room below the watertight deck, one above it
    engine_z: int = -174
    stabiliser: tuple = STILL
    fan_rows: int = 5                         # rows of two fans behind each turbine
    generators: tuple = (-34, 34)             # which engines also drive a generator, in each room
    fuel_holds: tuple = ((-61,), (-28,))      # start of the centre-line holds filled with jet fuel, for the lower and upper engine room
    fuel_pumps: int = 1                       # in series per system (measured: a second one changes nothing)

    wires: tuple = (-145, -114, -83, -52, -21)      # arresting wires, from the stern
    wire_span: tuple = (-43, 14)
    launch: dict = field(default_factory=lambda: {"A": (-30, 26), "B": (8, 9)})     # holdback (x, z); its magnets reach 26 cells further forward and must stay clear of the lift
    touchdown: float = -36.0                  # where the aircraft's centre should meet the deck, metres from midships
    lift: tuple = ((-26, 36), (26, 104))
    # control room: inside of the box (first corner, last corner), in the hull under the island, well away from the ship's side
    room: tuple = ((6, -26, -56), (24, -15, -38))
    bay: tuple = ((19, -160), (37, -108))     # platform of the weapon bay (x, z), hi not included
    bay_depth: int = 12
    pantsir_at: tuple = (-33, -2, -62)        # where the launcher files are put down
    pantsir_auto: tuple = (69, 7, -12)
    guillotine_at: tuple = (28, 6, -147)     # on the centre line of the platform: one cell beside it, and the platform no longer moves (measured)
    fourth: str = "MK41"                      # the fourth weapon: "MK41" (8 fast rounds) or "Hornet" (12 small slow ones), both under their own lids flush with the deck, or "Iskander" (2 heavy ones on the platform)
    mk41_at: tuple = (30, -1, 32)             # clear sky above the lids, between the island and the aircraft lift
    iskander_at: tuple = (28, 0, -112)
    hornet_at: tuple = (29, -8, -93)
    map_pad: bool = False                     # the game's own large keypad under the number screen as well: X and Y in one go. Needed for tests on the server (a screen cannot be touched there), or if touching the screen fails
    hornet_setting: tuple = (1500, 300)       # the author's own two settings: how far from the point it starts to look (100-3100 m), cruise height (50-1270 m)
    launcher: str = "trio"                    # which finished launcher stands on deck: a name from LAUNCHERS below, or "" for none
    counterweight: tuple | None = (3773, 32.3, -81.2)      # used only without a launcher: mass, x, z of what is missing then
    housing: tuple | None = None              # a sloped cover round the launcher: foot (x), profile, taper, opening. None since it was found that the missiles jam in their cells with any cover (measured, however wide the opening)


# the round to launch: the first one still there. One press, one round, and only while armed
HORNET = """h,k,r=true,0,0
function onTick() local b,n=input.getBool(1),input.getNumber(1) if b and not h and input.getBool(2) and n>0 then r,k=13-n,10 end h=b k=k-1
 output.setNumber(1,k>0 and r or 0) output.setNumber(2,n)"""


# passes a press on to the author's launch computer as a press of key 1 of his seat, only while armed. The cells report what hangs in them
MK41 = """h,k=true,0
function onTick() local b,n=input.getBool(1),0 if b and not h and input.getBool(2) then k=6 end h=b k=k-1
 for i=1,8 do if input.getNumber(i)>0 then n=n+1 end end output.setNumber(1,n) output.setBool(1,k>0) end"""


class Carrier:
    def __init__(self, spec=None):
        self.spec = s = spec or Spec(); self.ship = v = Vehicle(s.paint); self.net = []
        (rx, ry, rz), (rX, _, _) = s.room; self.room_floor = ((rx + rX) // 2, ry + 2, rz + 7) if s.launcher == "trio" else None          # where ?room puts a player
        self.y0, self.y1, self.z0, self.z1 = s.profile[0][0], s.profile[-1][0], s.taper[0][0], s.taper[-1][0]
        self.hull = Structure(v, (-64, self.y0 - 8, self.z0 - 4), (64, 60, self.z1 + 4), 10**6, sheets=True)
        self._hull(); self._bridge(); self._engines(); self._flight_deck(); self._services(); self._station(); self._access(); self._damage_control(); self._air_operations(); self._self_protection(); self._display(); self._markings(); v.power(*self.net); self.hull.build()

    # -- shell, watertight deck, compartments --------------------------------------------------------------------
    def _hull(self):
        s, h, v, f = self.spec, self.hull, self.ship, self.spec.hangar_floor
        h.add(Loft(s.profile, s.taper))
        h.paint((-64, self.y1 - 1, self.z0), (64, self.y1, self.z1), s.deck_paint); h.paint((-64, self.y0 - 8, self.z0), (64, -38, self.z1), s.bottom_paint)
        h.wall("+y", (-64, f, self.z0), (64, f + 1, self.z1))
        ix, ip, it, io = s.island; under = [(ix - ip[0][1], ix + ip[0][1], it[0][0] + io, it[-1][0] + io)]
        if s.launcher and s.housing: hx, hp, ht, _ = s.housing; under.append((hx, hx + hp[0][1], ht[0][0], ht[-1][0]))
        for xa, xb, za, zb in under: h.wall("+y", (xa, self.y1 - 1, za), (xb, self.y1, zb))       # flight deck runs on under the island and housing
        h.wall("+z", (-64, f + 1, s.engine_z + 6), (64, self.y1, s.engine_z + 7))                  # upper engine room / hangar
        for z in s.bulkheads: h.wall("+z", (-64, self.y0, z), (64, f + 1, z + 1))
        for x in s.keel_walls: h.wall("+x", (x, self.y0, s.bulkheads[0]), (x + 1, f + 1, self.z1))          # walls run up through the deck so water cannot pass inside its plates
        if s.stabiliser: v.add("wheel_advanced_3", (0, f - 3, 0), s.stabiliser, attrs=dict(wheel_size="-2"))              # keeps the ship level in any sea

    # -- island: door, ladder, bridge with all-round slit windows -------------------------------------------------
    def _bridge(self):
        s, h, v = self.spec, self.hull, self.ship; x, p, t, o = s.island; f = s.bridge_floor; t = [(z + o, w) for z, w in t]
        posts = lambda z: [((x - 14, f + 4, a), (x + 15, f + 8, a + 6)) for a in range(z + o, 30 + o, 8)]
        h.add(Loft(p, t, x0=x), gaps=[((x - 14, 1, o), (x - 6, 9, o + 4)), *posts(-8)])
        h.wall("+y", (x - 12, f, self.z0), (x + 12, f + 1, self.z1)); h.wall("-z", (x - 12, 1, o + 9), (x + 12, f, o + 10)); h.cut((x - 1, f, o + 6), (x + 2, f + 1, o + 9))
        for y in range(1, f, 4): v.add("ladder_small", (x, y, o + 8), IDENTITY)
        self.seat = v.add("seat_helm", (x, f + 4, o + 18), IDENTITY, attrs=dict(custom_name="Helm", hat_mesh=0))
        self.motion = v.add("physics_sensor", (x + 3, f + 1, o + 16), IDENTITY); self.compass = v.add("compass_sensor", (x + 3, f + 1, o + 14), rot(x="+x", y="+z"))
        self.helm = c = v.add(helm_computer((x - 6, f + 1, o + 10))); L = v.link
        L(self.seat, "Axis 1", c, "Turn"); L(self.seat, "Axis 2", c, "Lever"); L(self.compass, "Compass Reading", c, "Compass"); L(self.motion, "Composite Output", c, "Motion")
        for k, n in ((1, "Heading hold"), (2, "All stop"), (3, "Engines"), (4, "Into wind")): L(self.seat, f"Hotkey {k}", c, n)
        self.helm_inputs = {c.node(n)[0] for n in ("Turn", "Lever", "Heading hold", "All stop", "Engines", "Into wind")}
        for i, (n, lo, hi) in enumerate((("Speed kn", 0, 120), ("Lever %", -100, 100), ("Fuel %", 0, 100), ("Sea state", 0, 8))):
            d = v.add("dial", (x - 3 + i * 2, f + 6, o + 20), FACE_DIAL, attrs=dict(custom_name=n), inner=f'<min_value text="{lo}" value="{lo}"/><max_value text="{hi}" value="{hi}"/>'); L(c, n, d, "Value to Display"); self.net.append(d)
        self.net += [self.motion, self.compass]
        vane = v.add("wind_sensor", (x + 2, p[-1][0], o), rot(x="-x", y="+y")); L(vane, "Wind Speed", c, "Wind speed"); L(vane, "Wind Direction", c, "Wind direction")
        b = v.add("button_push", (x - 1, f + 3, o + 20), FACE_AFT, attrs=dict(custom_name="Into wind")); L(b, "Pressed", c, "Into wind 2"); lamp = v.add("indicator", (x + 1, f + 3, o + 20), FACE_AFT, color="181818", attrs=dict(glow="10FF30")); L(c, "Facing wind", lamp, "Indicator Light"); self.net += [b, lamp]

    # -- two separated rooms of jet-driven fans, nozzles in the transom ------------------------------------------
    def _engines(self):
        s, v, h, z0 = self.spec, self.ship, self.hull, self.z0; self.drives, self.tanks, L = [], [], v.link
        self.batteries = [v.add("battery_medium", (x, s.hangar_floor - 4, -130), IDENTITY, attrs=dict(custom_name=f"Battery {i + 1}")) for i, x in enumerate((-16, 16))]; self.net += self.batteries
        for room, ey in enumerate(s.engine_rooms):
            h.carve((min(s.engines) - 6, ey - 3, z0), (max(s.engines) + 6, ey + 3, z0 + s.fan_rows + 2))
            for x in s.engines:
                side = "Port" if x < 0 else "Starboard" if x > 0 else "Centre"
                d = FanDrive(v, x, ey, s.engine_z, fan_z=z0 + s.fan_rows, stations=s.fan_rows, fan_y=ey, floor_y=ey - 4, ecu_cell=(x + 2 if x < 20 else x - 5, ey - 5, s.engine_z - 8), generator=x in s.generators); self.drives.append(d); self.net += d.electric
                L(self.helm, "Run", d.ecu, "Run"); L(self.helm, side + " throttle", d.ecu, "Throttle"); L(self.batteries[room], "Charge", d.ecu, "Battery")
                g = v.add("dial", (x + 3, ey - 5, s.engine_z - 2), IDENTITY, attrs=dict(custom_name=f"RPS {room + 1} {x}"), inner='<min_value text="0"/><max_value text="300" value="300"/>'); L(d.jet.turbine, "RPS 2", g, "Value to Display"); self.net.append(g)
            self._fuel(room, ey)

    def _fuel(self, room, ey):
        """Centre-line holds as fuel tanks -> pump -> manifold under the burners of one engine room. The two systems share nothing."""
        s, v = self.spec, self.ship; P = Pipes(v); x, keel, step = (-3, 3)[room], self.y0 + 1, s.bulkheads[1] - s.bulkheads[0]
        drives = self.drives[-len(s.engines):]; fz = drives[0].fuel[2]; fy = drives[0].fuel[1] - 1; up = fz if room == 0 else s.engine_z + 10; pump = -40 if room == 0 else -36; top = pump + 3 * s.fuel_pumps - 1
        first = max(s.fuel_holds[room]) + step // 2; walls = [(x, keel, z) for z in s.bulkheads] + [(x, s.hangar_floor, up), (x, fy, s.engine_z + 6)]
        P.run((x, keel, first), (x, keel, up), (x, pump - 2, up), end=(0, 1, 0), block=walls)
        P.run((x, top, up), (x, fy, up), start=(0, -1, 0)) if up == fz else P.run((x, top, up), (x, fy, up), (x, fy, fz), start=(0, -1, 0), block=walls)
        P.run((min(s.engines), fy, fz), (max(s.engines), fy, fz))
        for d in drives: P.open[(d.fuel[0], fy, fz)].add((0, 1, 0)); P.run(d.fuel, d.fuel, start=(0, 1, 0)); P.open[tuple(d.fuel)].add((0, -1, 0))
        for i in range(s.fuel_pumps): self.net.append(v.add("water_pump", (x, pump + 3 * i, up), rot(x="+y", z="+z"))); v.link(self.helm, "Run", self.net[-1], "On/Off")
        for n, z in enumerate(s.fuel_holds[room]):
            z += step // 2; P.open[(x, keel, z)].add((0, 1, 0)); v.add("fluid_port_end", (x, keel + 1, z), IDENTITY)
            v.add("water_spawner", (x + 2, keel, z), IDENTITY, attrs=JET_FUEL); self.tanks.append(v.add("water_measure", (x + 4, keel, z), IDENTITY, attrs=JET_FUEL))
        for n, out in (("Fuel", "Liquid Level"), ("Capacity", "Fluid Capacity")): v.link(self.tanks[-1], out, self.helm, f"{n} {'AB'[room]}")
        P.build()

    # -- wires, holdbacks and lift, all run from buttons on the bridge ---------------------------------------------
    def _flight_deck(self):
        s, v, L = self.spec, self.ship, self.ship.link; deck = self.y1 - 1; x, f, o = s.island[0], s.bridge_floor, s.island[3]
        self.wires = [Wire(v, *s.wire_span, deck, z) for z in s.wires]; self.holdbacks = {k: Holdback(v, px, deck, pz, belly=(-3, 1) if px < 0 else (-3, 3)) for k, (px, pz) in s.launch.items()}
        self.lift = Lift(self.hull, *s.lift, deck, s.hangar_floor); self.deck = c = v.add(deck_computer((x + 2, f + 1, o + 10)))
        for i, n in enumerate(("Launch A", "Launch B", "Reset wires", "Lift")):
            b = v.add("button_push", (x - 3 + 2 * i, f + 4, o + 20), FACE_AFT, attrs=dict(custom_name=n)); L(b, "Pressed", c, n); self.net.append(b)
        for w in self.wires:
            for b in w.bases: L(c, "Wire speed", b, "Slider Speed"); self.net.append(b)
            for m in w.magnets: L(c, "Release wires", m, "Release Connector")
        for k, h in self.holdbacks.items():
            for m in h.magnets: L(c, f"Release {k}", m, "Release Connector")
        for b in self.lift.bases: L(c, "Lift up", b, "Up"); L(c, "Lift down", b, "Down"); self.net.append(b)

    # -- automatic bilge pumps, lamps ------------------------------------------------------------------------------
    def _services(self):
        s, v = self.spec, self.ship; x, f, o = s.island[0], s.bridge_floor, s.island[3]; low, high = s.engine_rooms; aft = s.engine_z - 12; hangar = s.engine_z + 6
        rooms = [(1, 5, self.y0 + 1, low - 3, aft, []), (1, -6, self.y0 + 1, low - 3, aft, []), (2, 5, s.hangar_floor + 1, high - 3, aft, []), (2, -6, s.hangar_floor + 1, high - 3, aft, []),
                 (3, -5, s.hangar_floor + 1, high - 2, hangar + 3, [hangar]), (3, 16, s.hangar_floor + 1, high - 2, hangar + 3, [hangar])]
        self.bilge = b = Bilge(v, rooms, self.z0 + s.fan_rows + 2, (x + 2, f + 1, o + 5)); self.net += b.electric
        d = v.add("dial", (x + 5, f + 6, o + 20), FACE_DIAL, attrs=dict(custom_name="Water in hull"), inner='<min_value text="0"/><max_value text="20000" value="20000"/>'); v.link(b.computer, "Water L", d, "Value to Display")
        lamp = v.add("button_toggle", (x + 5, f + 4, o + 20), FACE_AFT, attrs=dict(custom_name="Lights")); self.net += [d, lamp]
        inside = [(px, self.y1 - 2, z) for px in (-46, 40) for z in range(-150, 100, 30)]
        self.net += lights(v, lamp, "Toggled", inside, DOWN)

    # -- finished manned launcher from the workshop (see LAUNCHERS), its circuits untouched, fed from the ship's generators ----
    def _station(self):
        s = self.spec
        if not s.launcher: return self._counterweight()
        if s.launcher == "trio": return self._arsenal()
        file, at, turn, controls, (lo, hi) = LAUNCHERS[s.launcher]; parts = place(self.ship, file, at, turn, paint=s.paint, controls=controls); self.net += [p for p in parts if p.name.startswith("battery")][:1]
        for x in range(lo[0], hi[0] + 1):
            for y in range(lo[1], hi[1] + 1):
                for z in range(lo[2], hi[2] + 1):
                    if (x, y, z) not in self.ship.taken: self.ship.add("01_block", (x, y, z), IDENTITY)
        if s.housing: x, profile, taper, top = s.housing; self.hull.add(Loft(profile, taper, x0=x, sides=(1,)), gaps=[top])

    def _arsenal(self):
        """Pantsir on deck, Guillotine and Iskander in the weapon bay, all without their vehicles and worked from the control room in the hull."""
        s, v, h = self.spec, self.ship, self.hull; deck = self.y1 - 1; (x0, y0, z0), (x1, y1, z1) = s.room
        for z in (z0 - 1, z1 + 1): h.wall("+z", (x0 - 1, y0, z), (x1 + 2, y1 + 1, z + 1))
        for x in (x0 - 1, x1 + 1): h.wall("+x", (x, y0, z0 - 1), (x + 1, y1 + 1, z1 + 2))
        h.wall("+y", (x0 - 1, y1 + 1, z0 - 1), (x1 + 2, y1 + 2, z1 + 2)); v.add("door_manual", (x1 + 1, y0 + 3, z1 - 3), IDENTITY)      # at the foot of the ladder from the bridge
        # everything is let into the walls (one cell further out than the room), so that nothing stands out
        self.console = c = Console(v, (x0 + x1) // 2, y0 - 1, z1 + 1, self._shelf, {"MK41": ("MK41", 2, 8), "Hornet": ("Hornet", 2, 12), "Iskander": ("Iskander", 3, 2)}[s.fourth], s.map_pad); B = c.button; made = c.made
        # to the left of the display one row for each launcher, from left to right in the order of use, the red buttons last; to the right the number keys
        for name, kind, dx, dy in (("Pantsir power", "toggle", -8, 8), ("Pantsir radar", "toggle", -7, 8), ("Pantsir manual / auto", "push", -6, 8), ("Missile arm", "toggle", -7, 7), ("Missile select", "push", -6, 7), ("Missile fire", "push", -5, 7),
                ("Gun arm", "toggle", -7, 6), ("Gun select", "push", -6, 6), ("Gun fire", "push", -5, 6), ("Weapon bay", "push", -8, 5), ("Guillotine raise", "toggle", -7, 5), ("Guillotine arm", "toggle", -6, 5), ("Guillotine fire", "push", -5, 5),
                (f"{s.fourth} arm", "toggle", -6, 4), (f"{s.fourth} fire", "push", -5, 4)): B(name, kind, dx, dy)
        out = lambda n: (c.keys.computer, "select") if n == "select" else (made[n], "Toggled" if made[n].name == "button_toggle" else "Pressed"); at = lambda n, o: made[n].node(o)[0]; sw = lambda keys, gate=None: switches(v, self._shelf(3, 3), {k: out(n) for k, n in keys.items()}, gate).node("out")[0]
        for n in ("Missile", "Gun"): v.link(made[f"{n} select"], "Pressed", c.keys.computer, f"{n.lower()} select")
        self.bay = bay = Bay(h, *s.bay, deck, s.bay_depth, self._shelf(3, 3)); v.link(*out("Weapon bay"), bay.computer, "Press"); self.net += bay.bases; ready = (bay.computer, "Ready")

        key = lambda n: c.keys.computer.node(n)[0]
        pantsir = {(67, 8, -3): sw({1: "Pantsir power", 2: "Pantsir manual / auto", 3: "Missile arm", 4: "Gun arm"}), (64, 8, -3): sw({3: "select", 5: "Pantsir radar"}),
                   (65, 6, -2): sw({1: "Missile fire", 2: "Gun fire"}), (64, 7, -3): key("pantsir")}
        guillotine = {(1, -4, -1): key("gx"), (1, -4, 0): key("gy"), (1, -3, 0): sw({1: "Guillotine raise", 2: "Guillotine arm"}, ready), (-2, -4, 1): at("Guillotine fire", "Pressed")}
        def put(file, where, feed, body=0):
            cells = {p for n, p in main_parts(file) if n.startswith(("seat", "instrument", "monitor", "button", "speaker", "mic", "gate_bool_constant")) and not n.startswith("micro")}
            parts = place(v, file, where, 0, share=(cells, feed.get), body=body); self.net += [p for p in parts if p.name.startswith("battery")][:1]
            for p in parts[:len(main_parts(file)) - len(cells)]:
                over = [q for q in p.cells() if body and not (s.bay[0][0] < q[0] < s.bay[1][0] - 1 and s.bay[0][1] <= q[2] < s.bay[1][1])]; assert not over, f"{p.name} at {p.pos} is too near the edge of the platform (hinges rub against the deck beside it)"
                self._posts(p, deck, body)
            return v.placed
        P = put("pantsir.xml", s.pantsir_at, pantsir); G = put("guillotine.xml", s.guillotine_at, guillotine, bay.body); left4 = getattr(self, f"_{s.fourth.lower()}")(put, key, sw, out, ready)

        spare = v.add(micro("Pantsir spares", {"count": "number", "launched": "bool"}, {"away": "number", **{f"R{i + 1}": "bool" for i in range(len(PANTSIR_SPARES))}}, SPARES, self._shelf(4, 4)))
        v.links += [(1, P((71, 7, -8)), spare.node("count")[0]), (0, P((71, 7, -10)), spare.node("launched")[0])] + [(0, spare.node(f"R{i + 1}")[0], P(q)) for i, q in enumerate(PANTSIR_SPARES)]
        # upper storey of the rack: the trigger passes on to its launch computer when the last round of the lower one is away
        m = v.add(micro("Next rack", {"trigger": "bool", "rack empty": "bool"}, {"first": "bool", "next": "bool"}, NEXT, self._shelf(2, 2))); one, two = G((-1, -4, -7)), G((-1, -5, -7)); src = next(p for t, p, q in v.links if (t, q) == (0, one))
        v.links = [q for q in v.links if not (q[0] == 0 and q[2] in (one, two))] + [(0, src, m.node("trigger")[0]), (0, G((2, -4, -9)), m.node("rack empty")[0]), (0, m.node("first")[0], one), (0, m.node("next")[0], two)]
        left = v.add(micro("Rounds left", {}, {"rack 1": "number", "rack 2": "number"}, "function onTick() output.setNumber(1,input.getNumber(1)) output.setNumber(2,input.getNumber(2)) end", self._shelf(2, 2), taps={"A": [4], "B": [4]}))
        for y, n in ((-4, "A"), (-5, "B")): v.links.append((5, G((-2, y, -8)), left.node(n)[0]))
        self.weapons = dict(numbers={"pantsir away": P((71, 7, -8)), "pantsir spare away": (spare, "away"), "rack 1 left": (left, "rack 1"), "rack 2 left": (left, "rack 2"), "fourth left": left4},
            flags={"bay up": ready, "bay shut": (bay.computer, "Shut"), "power": out("Pantsir power"), "radar": out("Pantsir radar"), "missiles": out("Missile arm"), "guns": out("Gun arm"), "auto": P(s.pantsir_auto),
                   "raise": out("Guillotine raise"), "guillotine": out("Guillotine arm"), "fourth": out(f"{s.fourth} arm")}, pictures=[c.radar(P((70, 8, -11)), (self.compass, "Compass Reading"), (self.motion, "Composite Output")), c.chart(P((70, 8, -11)), (self.compass, "Compass Reading"), (self.motion, "Composite Output")), P((65, 5, -22))], contacts=P((70, 8, -11)))

        # a second helm: both seats are added up, so either one steers
        seat = v.add("seat_helm", (x0 + 3, y0 + 3, z1 - 7), IDENTITY, attrs=dict(custom_name="Helm below", hat_mesh=0)); v.add("seat_compact", ((x0 + x1) // 2, y0, z1 - 5), IDENTITY, attrs=dict(custom_name="Weapons seat", hat_mesh=0)); m = v.add(two_helms(self._shelf(5, 4)))
        for node, to in (("Axis 1", "Turn"), ("Axis 2", "Lever"), *((f"Hotkey {k}", str(k)) for k in range(1, 5))):
            old = self.seat.node(node)[0]; v.links = [(t, m.node(to)[0], b) if a == old and b in self.helm_inputs else (t, a, b) for t, a, b in v.links]; v.link(self.seat, node, m, f"A {to}"); v.link(seat, node, m, f"B {to}")
        # light of its own (always on: nobody should have to look for a switch in the dark) and the alarm of the radar warning, which is not heard down here from the bridge
        on = v.add("gate_bool_constant", self._shelf(1, 1), IDENTITY); self.net += lights(v, on, "On", [(x, y1, z) for x in (x0 + 3, x1 - 3) for z in (z0 + 4, z1 - 5)], DOWN)
        self.room_horn = v.add("buzzer", (x0, y1, z1), IDENTITY); self.net.append(self.room_horn)
        self.net += c.electric

    def _iskander(self, put, key, sw, out, ready):
        s, v = self.spec, self.ship
        fire = v.add(micro("Iskander trigger", {"fire": "bool"}, {"seat": "composite"}, "function onTick() output.setBool(31,input.getBool(1)) end", self._shelf(2, 1))); v.link(*out("Iskander fire"), fire, "fire")
        iskander = {(4, 6, 18): key("ix"), (3, 6, 18): key("iy"), (4, 5, 18): key("iz"), (5, 5, 18): sw({3: "Iskander arm"}, ready), (4, 4, 16): fire.node("seat")[0]}

        on = v.add("gate_bool_constant", self._shelf(1, 1), IDENTITY); iskander[1, 10, 18] = on.node("On")[0]        # stood far ahead of the launcher
        I = put("iskander.xml", s.iskander_at, iskander, self.bay.body)
        n = v.add(micro("Iskander left", {"1 away": "bool", "2 away": "bool"}, {"left": "number"}, "function onTick() output.setNumber(1,2-(input.getBool(1) and 1 or 0)-(input.getBool(2) and 1 or 0)) end", self._shelf(2, 2)))
        v.links += [(0, I((0, 8, -9)), n.node("1 away")[0]), (0, I((0, 7, -9)), n.node("2 away")[0])]; return n, "left"

    def _mk41(self, put, key, sw, out, ready):
        """Eight cells, their lids level with the flight deck, the silo reaches down to the hangar floor. The author's launch computer gets the coordinates and the trigger of his seat."""
        s, v, h = self.spec, self.ship, self.hull; x, y, z = s.mk41_at; deck = self.y1 - 1; a, b, c, d = x - 7, x + 14, z - 27, z - 7
        h.cut((x - 2, deck, z - 21), (x + 10, deck + 1, z - 11))                               # the lids lie here
        for w in (a, b): h.wall("+x", (w, s.hangar_floor, c), (w + 1, deck, d + 1))              # a box of its own, as for the weapon bay
        for w in (c, d): h.wall("+z", (a, s.hangar_floor, w), (b + 1, deck, w + 1))
        self.sky = ((x - 3, deck + 2, z - 22), (x + 11, deck + 90, z - 10))                      # nothing may ever stand here
        M = put("mk41.xml", s.mk41_at, {}); n = v.add(micro("MK41 trigger", {"fire": "bool", "arm": "bool", **{f"cell {i + 1}": "number" for i in range(8)}}, {"seat": "composite", "left": "number"}, MK41, self._shelf(4, 3)))
        on = v.add("gate_bool_constant", self._shelf(1, 1), IDENTITY); v.link(*out("MK41 fire"), n, "fire"); v.link(*out("MK41 arm"), n, "arm")
        v.links += [(0, on.node("On")[0], M((-4, -10, -26))), (1, key("ix"), M((-3, -10, -26))), (1, key("iy"), M((-2, -10, -26))), (5, n.node("seat")[0], M((-2, -10, -22)))]
        v.links += [(1, M((i, -6, k)), n.node(f"cell {j + 1}")[0]) for j, (i, k) in enumerate([(i, -15) for i in (-1, 2, 5, 8)] + [(i, -17) for i in (0, 3, 6, 9)])]; return n, "left"

    def _hornet(self, put, key, sw, out, ready):
        """Three launch units in a row, their own hatches level with the flight deck. A press on the red button gives the number of the next round to their own unit controller."""
        s, v, h = self.spec, self.ship, self.hull; x, y, z = s.hornet_at; deck = self.y1 - 1
        h.cut((x - 7, deck, z - 5), (x + 8, deck + 1, z))                                      # the hatches lie here
        h.wall("+y", (x - 9, y - 10, z - 10), (x + 10, y - 9, z + 2))                          # a box of its own, as for the weapon bay
        for a in (x - 9, x + 9): h.wall("+x", (a, y - 10, z - 10), (a + 1, deck, z + 2))
        for c in (z - 10, z + 1): h.wall("+z", (x - 9, y - 10, c), (x + 10, deck, c + 1))
        n = v.add(micro("Hornet trigger", {"fire": "bool", "arm": "bool"}, {"round": "number", "left": "number", "distance": "number", "height": "number"}, HORNET + "\noutput.setNumber(3,{}) output.setNumber(4,{}) end".format(*s.hornet_setting), self._shelf(2, 2), taps={"A": [8]})); on = v.add("gate_bool_constant", self._shelf(1, 1), IDENTITY)
        v.link(*out("Hornet fire"), n, "fire"); v.link(*out("Hornet arm"), n, "arm")
        H = put("hornet.xml", s.hornet_at, {(-4, -5, -8): key("ix"), (-5, -5, -8): key("iy"), (-7, -5, -8): n.node("round")[0], (-1, -4, -8): on.node("On")[0], (0, -4, -8): n.node("distance")[0], (-1, -5, -8): n.node("height")[0]})
        v.links += [(5, H((-5, -8, -8)), H((-4, 3, -1))), (5, H((5, 3, -1)), n.node("A")[0])]; return n, "left"

    def _display(self):
        """The one big screen, wired last because it shows something of everything."""
        if self.spec.launcher != "trio": return
        v, c, h, g, w = self.ship, self.console, self.helm, self.guard, self.weapons; x, top, o = self.spec.island[0], self.spec.island[1][-1][0], self.spec.island[3]
        # four cameras: three at the edges of the bridge roof, one on the back of the lamp board; four screens on the walls, each where that side of the ship really is
        free = lambda *q: q not in v.taken; roof = lambda a, z: (a, top - 1, z) in v.taken and free(a, top, z)
        fore = max(z for z in range(o, o + 60) if roof(x - 1, z)); side = lambda s: next((a, top, z) for a in range(x + 9 * s, x, -s) for z in range(o + 18, o + 8, -1) if roof(a, z) and free(a + s, top, z)); aft = next((x, top + 3, z) for z in range(o - 30, o + 20) if (x, top + 3, z + 1) in v.taken)
        (x0, y0, z0), (x1, y1, z1) = self.spec.room; m, k = (x0 + x1) // 2, z1 - 7; press = c.made; master = c.button("Outside view", "toggle", -6, 3)
        self.around = s = Surround(v, {"AHEAD": ((x - 1, top, fore), (m, y0 + 9, z1 + 1), (m + 3, y0 + 9, z1 + 1), FACE_AFT), "STARBOARD": (side(1), (x1 + 1, y0 + 7, k), (x1 + 1, y0 + 5, k), rot(x="-z", y="-x")),
                                       "PORT": (side(-1), (x0 - 1, y0 + 7, k), (x0 - 1, y0 + 5, k), rot(x="+z", y="+x")), "ASTERN": (aft, (m, y0 + 7, z0 - 1), (m, y0 + 5, z0 - 1), FACE_FORE)},
                                   self._shelf, w["contacts"], (self.compass, "Compass Reading"), (self.motion, "Composite Output"), (c.keys.computer, "pantsir"), (press["Mark friend"], "Pressed"), master, (top - self.motion.pos[1]) / 4); self.net += s.electric
        v.link(self.tower.computer, "Flight operations", self.bay.computer, "Flight operations")
        v.link(g.computer, "Alarm", self.room_horn, "Buzzer")
        for i, n in enumerate(("Missile fire", "Guillotine fire", f"{self.spec.fourth} fire")): v.link(c.made[n], "Pressed", g.computer, f"Own shot {i + 1}")
        c.display([*w["pictures"], s.camera, (self.status.computer, "Video")],
            {"speed": (h, "Speed kn"), "lever": (h, "Lever %"), "fuel": (h, "Fuel %"), "sea": (h, "Sea state"), "wind": (h, "True wind"), "wind bearing": (h, "Wind bearing"), "compass": (self.compass, "Compass Reading"), "water": (self.bilge.computer, "Water L"), "chaff": (g.computer, "Chaff left"), **w["numbers"]},
            {**w["flags"], "alarm": (g.computer, "Warning lamp"), "evade": (g.computer, "Armed lamp"), "engines": (h, "Run")})
        self.net.append(c.electric[-1])

    def _posts(self, p, floor, body=0):
        """Posts down to the deck, so that nothing hangs in the air."""
        low = {}
        for x, y, z in p.cells(): low[x, z] = min(y, low.get((x, z), 99))
        for (x, z), y in low.items():
            while (y := y - 1) > floor and (x, y, z) not in self.ship.taken: self.ship.add("01_block", (x, y, z), IDENTITY, body=body)

    def _shelf(self, w, l):
        """A free place for a microcontroller in the after starboard corner of the control room."""
        (x0, y0, z0), (x1, y1, z1) = self.spec.room; return next((x, y, z) for y in range(y0, y1 + 1) for z in range(z0, z0 + 8) for x in range(x1 - 8, x1 + 1) if x + w - 1 <= x1 and z + l <= z0 + 8 and not any((x + i, y, z + k) in self.ship.taken for i in range(w) for k in range(l)))

    def _counterweight(self):
        """Without the station the ship floats higher and out of balance, and landings under way get worse (measured). Weights of the same
        mass, hidden under the flight deck at the same distance from the middle, put it back. Set `counterweight` to None if something as heavy stands there."""
        s, v = self.spec, self.ship
        if not s.counterweight: return
        mass, cx, cz = s.counterweight; n = round(mass / part("01_block_weight").mass); wide, deep = 8, 4; long = math.ceil(n / wide / deep); cells = []
        for k in range(long):
            for j in range(deep):
                for i in range(wide): cells.append((round(cx) - wide // 2 + i, self.y1 - 4 - j, round(cz) - long // 2 + k))
        for c in cells[:n]: v.add("01_block_weight", c, IDENTITY)

    # -- ways through the ship: sealing hatch and ladder from the island to the hangar, door to the upper engine room -------
    def _access(self):
        s, v, L = self.spec, self.ship, self.ship.link; deck, z = self.y1 - 1, -39
        hatch = v.add("hatch", (30, deck, z - 1), rot(x="+y", z="+z")); y = deck - 4
        while y > s.hangar_floor and all((x, y + k, z + 2) not in v.taken and self.inside((x, y + k, z + 2)) for x in (29, 30, 31) for k in range(4)): v.add("ladder_small", (30, y, z + 2), IDENTITY); y -= 4
        c = v.add(micro("Hatch switch", {"Above": "bool", "Below": "bool", "Bridge": "bool"}, {"Open": "bool"}, "o,k=false,false\nfunction onTick() local b=input.getBool(1) or input.getBool(2) or input.getBool(3) if b and not k then o=not o end k=b output.setBool(1,o) end", (30, deck + 1, z + 5), width=2)); L(c, "Open", hatch, "Hatch Open/Close")
        for n, at, r in (("Above", (27, deck + 1, z), IDENTITY), ("Below", (27, deck - 1, z), DOWN), ("Bridge", (36, s.bridge_floor + 3, -10), FACE_AFT)): b = v.add("button_push", at, r, attrs=dict(custom_name="Hangar hatch " + n.lower())); L(b, "Pressed", c, n); self.net.append(b)
        self.net.append(hatch); v.add("door_manual", (-16, s.hangar_floor + 4, s.engine_z + 6), rot(x="+z", y="+y"))

    def inside(self, c): return self.hull.fill[tuple(a - b for a, b in zip(c, self.hull.lo))] == 2

    # -- landing lamps on the island, compartment sensors, overhead screen ----------------------------------------------------
    def _damage_control(self):
        s, v = self.spec, self.ship; x, f, o = s.island[0], s.bridge_floor, s.island[3]; low = self.y1 + 1
        self.approach = a = ApproachAid(v, (x - 3, s.island[1][-1][0], o - 14), sum(s.wire_span) / 2, s.touchdown, (x - 4, low, o + 20)); self.net += a.electric
        edges = [*s.bulkheads, self.z1]; tanks = sorted(s.bulkheads.index(z) for room in s.fuel_holds for z in room)
        c = self.helm; feeds = [(self.bilge.computer, "Water L"), (c, "Fuel %"), (c, "Speed kn"), (c, "Sea state"), (a.computer, "Range"), (a.computer, "Height error"), (a.computer, "Side error"), (c, "True wind"), (c, "Wind bearing")]
        self.status = Status(v, list(zip(edges, edges[1:])), (min(s.keel_walls) - 3, 0, max(s.keel_walls) + 4), self.y0 + 1, tanks, [(x - 9 + 5 * i, low, o + 12) for i in range(3)], [None if s.launcher == "trio" else (x, f + 9, o + 20), (x + 6, low, o + 12), (x - 3, f + 9, o + 20)], feeds, self.inside); self.net += self.status.electric

    # -- radio masts and computer for aircraft that launch and land by themselves ----------------------------------------------
    def _air_operations(self):
        s, v, L = self.spec, self.ship, self.ship.link; x, o = s.island[0], s.island[3]; top = s.island[1][-1][0]
        self.tower = t = Tower(v, [(x - 1, top, o + 8), (x + 1, top, o + 4)], (x + 1, self.y1 + 1, o + 20), self.motion, self.helm); self.net += t.electric
        for a, b in (("Release A", "Auto A"), ("Release B", "Auto B"), ("Reset wires", "Auto wires")): L(t.computer, a, self.deck, b)
        L(t.computer, "Flight operations", self.helm, "Flight operations")

    # -- alarm, chaff and automatic hard turns when a foreign radar looks at the ship -----------------------------------------------
    def _self_protection(self):
        s, v, L = self.spec, self.ship, self.ship.link; x, f, o = s.island[0], s.bridge_floor, s.island[3]; top = s.island[1][-1][0]
        roof = [(x - 3 + 5 * i, top, o + 10 + 2 * k) for k in range(6) for i in range(2)] + [(x - 2 + 3 * i, top, o + 10 + 2 * k) for k in range(6) for i in range(2)]
        panel = [(x - 3, f + 3, o + 20), (x + 3, f + 3, o + 20), (x - 2, f + 3, o + 20), (x - 4, f + 3, o + 20), (x + 2, f + 6, o + 20), FACE_DIAL]
        self.guard = g = Guard(v, [(20, -20, 0), (-20, -20, 0)], (x - 9, self.y1 + 1, o + 6), roof, (x + 4, f + 3, o + 20), panel, (self.tower.computer, "Flight operations"), FACE_AFT); self.net += g.electric
        L(g.computer, "Weave", self.helm, "Weave"); L(g.computer, "Evade", self.helm, "Evade")

    # -- painted lines -------------------------------------------------------------------------------------------------------
    def _markings(self):
        s, h = self.spec, self.hull; deck, white, yellow = self.y1 - 1, "D8DCE0", "E0B010"; a, b = s.wire_span; mid = (a + b) // 2
        line = lambda x0, x1, z0, z1, c=white: h.mark((x0, deck, z0), (x1, deck + 1, z1), c)
        for x in (a, b) if "edges" in s.lines else (): line(x, x + 1, self.z0 + 2, 10)              # runway edges
        for z in range(self.z0 + 4, 0, 16): line(mid, mid + 2, z, z + 8)                            # centre line
        for z in s.wires if "wires" in s.lines else (): line(a + 1, b, z, z + 1, yellow)
        for x, z in s.launch.values():                                                              # hook boxes and take-off lines
            for x0, x1, z0, z1 in ((x - 5, x + 6, z - 1, z), (x - 5, x + 6, z + 3, z + 4), (x - 5, x - 4, z, z + 3), (x + 5, x + 6, z, z + 3)): line(x0, x1, z0, z1, yellow)
            for q in range(s.lift[1][1] + 4, self.z1 - 20, 16) if "take-off" in s.lines else (): line(x, x + 1, q, q + 8)
        (x0, z0), (x1, z1) = s.lift
        for z in (z0 - 1, z1) if "lift" in s.lines else (): line(x0, x1, z, z + 1, yellow)
