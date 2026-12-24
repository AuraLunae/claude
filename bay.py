"""Weapon bay: launchers stand on a platform under the flight deck. One press opens two lids and brings them up; the next press folds the racks, takes them down and shuts the lids."""
from .deckgear import Lift
from .micro import micro, sheet
from .vehicle import IDENTITY

# compact rail running to port / to starboard, slider on its after side (flip=2: on its forward side)
TO_PORT, TO_STARBOARD = ((0, 1, 0), (0, 0, -1), (-1, 0, 0)), ((0, -1, 0), (0, 0, -1), (1, 0, 0))

LUA = """
-- in: 1 press, 2 flight operations (keeps the bay shut); number 1 height of the platform in metres, 0 up, -DOWN down. out: lid speed, up, down, ready, shut
-- L counts how far the lids have opened (LIDS ticks). Before going down the racks get FOLD ticks to lie down. Everything else goes by the measured height, also after a save is loaded
want,held,fold,L,n=false,true,0,0,0
function onTick()
 local h=input.getNumber(1) n=n+1
 if n<30 then return end
 if n==30 and h>-0.1 then L,fold=LIDS,FOLD end
 local b,fly=input.getBool(1),input.getBool(2)
 if want and fly or b and not held and (want or not fly) then want=not want if not want and h>-0.5 then fold=FOLD end end held=b
 if want then fold=0 elseif fold>0 then fold=fold-1 end
 local open=want or fold>0 or h>0.1-DOWN
 L=open and math.min(L+1,LIDS) or math.max(L-1,0)
 local up=(want or fold>0) and L>=LIDS
 output.setNumber(1,open and SPEED or -SPEED) output.setBool(1,up) output.setBool(2,not up) output.setBool(3,want and up and h>-0.05) output.setBool(4,not open and L==0)
end"""


class Bay:
    def __init__(self, hull, lo, hi, deck, depth, computer, lids=140, fold=400, speed=1.0):
        """lo, hi: (x, z) of the platform, hi not included; depth: cells it goes down."""
        # inset: no rail beside the hinges of the racks, a hinge next to a rail's foot catches on it
        ship = hull.ship; (x0, z0), (x1, z1) = lo, hi; self.lift = Lift(hull, lo, hi, deck, deck - depth - 1, rails=4, inset=12); self.body = self.lift.body; self.bases = list(self.lift.bases)
        floor = deck - depth - 3                                            # a box of its own: what falls in stays out of the hangar
        hull.wall("+y", (x0 - 3, floor, z0 - 1), (60, floor + 1, z1 + 1))     # the ship's side closes it to starboard
        hull.wall("+x", (x0 - 3, floor, z0 - 1), (x0 - 2, deck, z1 + 1))
        for z in (z0 - 1, z1): hull.wall("+z", (x0 - 3, floor, z), (60, deck, z + 1))
        mid = (x0 + x1) // 2; self.lids = []; c = self.computer = ship.add(micro("Weapon bay", {"Height": "number", "Press": "bool", "Flight operations": "bool"}, {"Lid speed": "number", "Up": "bool", "Down": "bool", "Ready": "bool", "Shut": "bool"},
            "\n".join(l for l in LUA.strip().split("\n") if not l.startswith("--")).replace("LIDS", str(lids)).replace("DOWN", str(depth / 4)).replace("FOLD", str(fold)).replace("SPEED", str(speed)), computer))
        for a, b, way, step in ((x0 - 1, mid, TO_STARBOARD, 1), (mid, x1 + 1, TO_PORT, -1)):
            body = ship.body(); y = deck + 1; self.lids.append(body); run = b - a; a, b = a - step * run, b - step * run; start = a + 1 if step > 0 else b - 2      # drawn open
            for z, f in ((z1 + 2, 0), (z0 - 3, 2)):
                self.bases.append(ship.add("linear_compact_base", (start, y, z), way, flip=f, attrs=dict(max_force_scalar=1, gear_ratio=2, input_velocity=1))); ship.link(c, "Lid speed", self.bases[-1], "Slider Speed")
                for k in range(1, run + 1): ship.add("linear_compact_module", (start + step * k, y, z), way, flip=f)
                ship.add("linear_compact_head", (start, y, z + (-1 if f == 0 else 1)), way, flip=f, attrs=dict(gear_ratio=2, input_velocity=1), body=body)
            for z in (z0 - 2, z1 + 1):
                for x in range(a, b):
                    if (x, y, z) not in ship.taken: ship.add("01_block", (x, y, z), body=body, color=hull._color((x, deck, z)))
            for z in range(z0 - 1, z1 + 1, 16): ship.add(sheet((a, y, z), "+x", "+z", min(16, run), min(16, z1 + 1 - z), hull._color((a, deck, z))), body=body)
        ship.link(self.lift.bases[0], "Slider Position", c, "Height")
        for b in self.lift.bases: ship.link(c, "Up", b, "Up"); ship.link(c, "Down", b, "Down")
