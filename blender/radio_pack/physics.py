"""Physical models behind the moving parts (SI units). Everything animated in mechanisms.py / motion.py comes from here.

  python physics.py      prints the numbers and runs the self-checks
"""
import math

G, BU = 9.81, .075                          # gravity; metres per Blender unit
FPS, LOOP = 30, 8.

# ---- vial: 90 % glycerol in water at 20 C, in a borosilicate tube
RHO, MU, SIGMA, CONTACT = 1235., .219, .064, math.radians(20)     # density, viscosity, surface tension, assumed contact angle
NU = MU / RHO
R_VIAL, H_VIAL = .262 * BU, 1.155 * BU      # inner radius, mean depth
STIR = 2 * math.pi * 3                      # magnetic stirrer, 180 rpm
XI = 1.8412                                 # first root of J1'


def j1(x): return sum((-1) ** k / (math.factorial(k) * math.factorial(k + 1)) * (x / 2) ** (2 * k + 1) for k in range(12))


def vortex(r):
    """Free surface of liquid in solid-body rotation, relative to the mean level."""
    return STIR ** 2 / (2 * G) * (r * r - R_VIAL ** 2 / 2)


CAP = math.sqrt(SIGMA / (RHO * G))          # capillary length
RISE = CAP * math.sqrt(2 * (1 - math.sin(CONTACT)))


def meniscus(r): return RISE * math.exp(-(R_VIAL - r) / CAP)


def sloshing():
    """First lateral mode in an upright cylinder: angular frequency and damping ratio."""
    w = math.sqrt(G * XI / R_VIAL * math.tanh(XI * H_VIAL / R_VIAL))
    delta = 4.98 * math.sqrt(NU) * R_VIAL ** -.75 * G ** -.25     # log decrement, laminar wall friction (NASA SP-106)
    return w, delta / (2 * math.pi)


def slosh_response(acc, n):
    """Wall elevation (m) per frame for container acceleration acc(t) (m/s2)."""
    w, z = sloshing(); q = v = 0.; out = []; m = 40; dt = 1 / FPS / m
    for i in range(n):
        out.append(q)
        for k in range(m):
            a = -2 * z * w * v - w * w * (q + 2 / (XI ** 2 - 1) * R_VIAL * acc((i + k / m) / FPS) / G)
            v += a * dt; q += v * dt        # semi-implicit Euler
    return out


def slosh_steady(amp, f, t):
    """Steady response to acc = amp sin(2 pi f t)."""
    w, z = sloshing(); p = 2 * math.pi * f; a, b = w * w - p * p, 2 * z * w * p; k = -2 / (XI ** 2 - 1) * R_VIAL * amp / G * w * w / math.hypot(a, b)
    return k * math.sin(p * t - math.atan2(b, a))


def rise_speed(d):
    """Terminal speed of a bubble acting as a rigid sphere (Schiller-Naumann drag)."""
    v = G * d * d / (18 * NU)
    for _ in range(200):
        re = v * d / NU; v = .5 * v + .5 * G * d * d / (18 * NU) / (1 + .15 * re ** .687)
    return v


def bubble_for(height, T):
    """Diameter of the bubble that climbs `height` in T seconds."""
    a, b = 1e-5, 2e-2
    for _ in range(60):
        m = (a + b) / 2
        if rise_speed(m) * T < height: a = m
        else: b = m
    return a


def drift(d):
    """Rate (1/s) at which the rotating liquid centrifuges a bubble towards the axis."""
    return rise_speed(d) * STIR ** 2 / G


# ---- U-tube manometer (dyed water) reading the pressure difference between the upper and lower cover cells
F_AIR = 30 / 80                             # the air circuit's cycle, Hz
DP = 294.                                   # pressure amplitude, Pa (assumed pump setting)
R_TUBE, L_COLUMN = .045 * BU, 1.468 * BU    # bore radius, length of the liquid column


def manometer(t):
    """Level change (m) in one leg: rho L x'' + friction + 2 rho g x = dP, steady state, Poiseuille friction."""
    w = 2 * math.pi * F_AIR; w0 = math.sqrt(2 * G / L_COLUMN); c = 8 * 1.0e-6 / R_TUBE ** 2; a, b = w0 ** 2 - w * w, c * w
    return DP / (998. * L_COLUMN) / math.hypot(a, b) * math.sin(w * t - math.atan2(b, a))


# ---- bob on a coil spring, kept going by a small drive coil
F_BOB, A_BOB, M_BOB = 2.5, .1 * BU, .030
K_BOB = M_BOB * (2 * math.pi * F_BOB) ** 2
SAG = M_BOB * G / K_BOB                     # static stretch, sets how long the loaded spring must be


def bob(t): return A_BOB * math.sin(2 * math.pi * F_BOB * t)


# ---- sprung load
F_STEP, F_NAT, Z_SUSP, HIP = 1.875, 1.875 / 1.89, .06, .03
ACC_WALK = 1.5                              # assumed fore-aft pack acceleration while walking, m/s2


# speed-adaptive stiffness: the cord runs from the load over a pulley and back down; a clamp on the return leg sets how much
# of it can stretch.  Tension is the same along the cord, so moving the clamp changes the stiffness but not the ride height.
M_LOAD, SPEED = 9.8, 5.6                    # sprung mass kg (ergo_check.py); reference speed km/h for F_STEP
PULLEY_Z, PULLEY_R, LOAD_Z, TAIL_Z, CLAMP_LOW = 9.0, .24, 3.52, 2.72, 3.15       # model heights, Blender units
FREE = PULLEY_Z - LOAD_Z + math.pi * PULLEY_R + PULLEY_Z
V_MIN, V_SLOW, V_FAST = 4., 5., 6.          # slowest speed the clamp reaches; the two speeds of the Walk clip
RAMP = 1.5                                  # s, change of pace; the clamp is open while it moves


def step_rate(v): return F_STEP * math.sqrt(v / SPEED)              # assumed: step length and rate share a speed change equally
def stiffness(v): return M_LOAD * (2 * math.pi * step_rate(v) * F_NAT / F_STEP) ** 2
def cord_length(v): return (FREE - CLAMP_LOW) * V_MIN / v           # k ~ 1/length and k ~ rate^2 ~ v
def clamp_z(v): return FREE - cord_length(v)
def bounce(v, k): r2 = (2 * math.pi * step_rate(v)) ** 2 * M_LOAD / k; return 1 / abs(r2 - 1), HIP * r2 / abs(r2 - 1)        # undamped: transmitted motion, travel


STRETCH = M_LOAD * G / stiffness(V_MIN) / (cord_length(V_MIN) * BU)              # static stretch as a share of the stretched length
STRAIN = STRETCH / (1 - STRETCH)


def pace(t):
    """0 = slow, 1 = fast: hold, speed up, hold, slow down."""
    t %= LOOP; hold = LOOP / 2 - RAMP; s = lambda u: u * u * (3 - 2 * u)
    return 0. if t < hold else s((t - hold) / RAMP) if t < LOOP / 2 else 1. if t < LOOP / 2 + hold else 1 - s((t - LOOP / 2 - hold) / RAMP)


def walk():
    """Integrate the walk with its change of pace until it repeats. Per frame: speed, step phase, payload travel (m), clamp height."""
    m, dt = 40, 1 / FPS / 40; n = int(LOOP * FPS); rate = lambda t: step_rate(V_SLOW + (V_FAST - V_SLOW) * pace(t))
    q = [rate(i * dt) for i in range(n * m)]; c = round(sum(q) * dt) / (sum(q) * dt)              # whole number of steps per loop
    y = v = ph = 0.
    for loop in range(12):
        out = []
        for i in range(n * m):
            t = i * dt; p = pace(t); f = q[i] * c; sp = SPEED * (f / F_STEP) ** 2
            if i % m == 0: out.append((sp, ph, y - HIP * math.sin(ph), clamp_z(sp)))
            k = stiffness(sp) if p in (0., 1.) else stiffness(V_MIN) * cord_length(V_MIN) / (FREE - TAIL_Z)       # open: the whole cord works
            w = math.sqrt(k / M_LOAD); hip, hv = HIP * math.sin(ph), HIP * math.cos(ph) * 2 * math.pi * f
            v += (-2 * Z_SUSP * w * (v - hv) - k / M_LOAD * (y - hip)) * dt; y += v * dt; ph += 2 * math.pi * f * dt
        ph = 0.
    return out


WALK = walk()


if __name__ == "__main__":
    w, z = sloshing(); mm = 1000
    print(f"liquid {math.pi * R_VIAL ** 2 * H_VIAL * 1e6:.0f} mL, kinematic viscosity {NU:.2e} m2/s, capillary length {CAP * mm:.1f} mm, wall rise {RISE * mm:.1f} mm")
    print(f"vortex depth {(vortex(R_VIAL) - vortex(0)) * mm:.1f} mm at 180 rpm;  spin-up time {R_VIAL ** 2 / (5.78 * NU):.2f} s")
    n = 4000; v = sum(vortex((i + .5) / n * R_VIAL) * 2 * math.pi * ((i + .5) / n * R_VIAL) * R_VIAL / n for i in range(n)); print(f"  volume error of the vortex surface {v * 1e6:.1e} mL"); assert abs(v) < 1e-9
    print(f"slosh {w / 2 / math.pi:.2f} Hz, damping ratio {z:.2f}")
    s = slosh_response(lambda t: 1., 300)[-1]; e = -2 / (XI ** 2 - 1) * R_VIAL / G; print(f"  static check: {s * mm:.3f} vs {e * mm:.3f} mm"); assert abs(s / e - 1) < .01
    for T in (2, 8 / 3, 4): d = bubble_for(H_VIAL, T); print(f"bubble {d * mm:.2f} mm: {rise_speed(d) * 100:.1f} cm/s, Re {rise_speed(d) * d / NU:.2f}")
    print(f"manometer: natural {math.sqrt(2 * G / L_COLUMN) / 2 / math.pi:.2f} Hz, level +/-{max(manometer(i / 100) for i in range(300)) * mm:.1f} mm for +/-{DP:.0f} Pa (static {DP / (2 * 998 * G) * mm:.1f} mm)")
    print(f"spring bob: {F_BOB} Hz, {K_BOB:.1f} N/m, static stretch {SAG * mm:.0f} mm"); assert abs(K_BOB * SAG - M_BOB * G) < 1e-12
    k0 = stiffness(SPEED); print(f"cord strain at rest {100 * STRAIN:.0f} %, the same at every setting"); assert STRAIN < 1
    for v in (4., 4.8, 5.6, 6.4):
        k = stiffness(v); a, b = bounce(v, k), bounce(v, k0); L = cord_length(v) * BU
        assert abs(k * L - k0 * cord_length(SPEED) * BU) < 1e-6 and clamp_z(v) >= CLAMP_LOW - 1e-9
        print(f"{v} km/h, {step_rate(v):.2f} steps/s: cord {L * 100:.0f} cm, {k:.0f} N/m -> bounce -{100 * (1 - a[0]):.0f} %, travel {a[1] * 100:.1f} cm;  fixed {k0:.0f} N/m -> -{100 * (1 - b[0]):.0f} %, {b[1] * 100:.1f} cm")
    print(f"walk clip {WALK[0][0]:.1f} to {max(w[0] for w in WALK):.1f} km/h, travel {min(w[2] for w in WALK) * 100:.1f} to {max(w[2] for w in WALK) * 100:.1f} cm, loop closure {abs(WALK[0][2] - 2 * WALK[-1][2] + WALK[-2][2]) * 1000:.1f} mm")
