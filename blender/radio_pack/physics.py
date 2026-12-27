"""Physical models behind the moving parts (SI units). Everything animated in mechanisms.py / motion.py comes from here.

  python physics.py      prints the numbers and runs the self-checks
"""
import functools, math

G, BU = 9.81, .075                          # gravity; metres per Blender unit
FPS, LOOP = 30, 8.

# ---- vial: 90 % glycerol in water at 20 C, in a borosilicate tube
RHO, MU, SIGMA, CONTACT = 1235., .219, .064, math.radians(20)     # density, viscosity, surface tension, assumed contact angle
NU = MU / RHO
R_VIAL, H_VIAL = .262 * BU, 1.155 * BU      # inner radius, mean depth
STIR = 2 * math.pi * 1.5                    # magnetic stirrer, 90 rpm: slow, so the bubbles are not all drawn into the axis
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


# ---- boiling: gas is released at the floor in beats, grows on the way up and bursts at the surface
BEAT = 1.                                   # s between beats; each is a strong burst and a weaker one (assumed)
ATTACH, GROW = .14, 1.                      # s a bubble sits on the wall; growth time once free (assumed)


@functools.lru_cache(None)
def _speed(n): return rise_speed(n * 1e-4)


def speed(d): n = d * 1e4; i = int(n); return _speed(i) + (n - i) * (_speed(i + 1) - _speed(i))


def rise(d0, depth, z0=0., dt=1 / 600):
    """[(time, height of the centre, diameter)] from nucleation (on the floor, or on the wall at height z0) to the surface.  Diffusion-limited growth, diameter ~ sqrt(time) (Plesset-Zwick)."""
    t, out = 0., []
    while t < ATTACH: d = d0 * math.sqrt(t / ATTACH); out.append((t, z0 + d / 2, d)); t += dt
    z = z0 + d0 / 2
    while True:
        d = d0 * math.sqrt(1 + (t - ATTACH) / GROW)
        if z + d / 2 >= depth: return out
        out.append((t, z, d)); z += speed(d) * dt; t += dt


def ripple(bursts, k, depth, n):
    """Standing wave of wave number k on the surface, metres per frame.  bursts: [(time, diameter)].  A bubble under the surface lifts a dome; when it bursts the dome falls back."""
    w2 = (G * k + SIGMA * k ** 3 / RHO) * math.tanh(k * depth); c = 4 * NU * k * k; q = v = 0.; m = 40; dt = 1 / FPS / m; T = n / FPS; out = []
    for i in range(2 * n):                  # second pass: periodic
        if i >= n: out.append(q)
        for j in range(m):
            t = (i + j / m) / FPS; lift = max([.45 * d for tb, d in bursts if (tb - t) % T < .1], default=0.)
            v += (w2 * (lift - q) - c * v) * dt; q += v * dt
    return out


# ---- parts driven by a spring actuator between two end stops
def latch(on, off, window, n, zeta=.4, bounce=.3):
    """Opening 0..1 of a part released at frame `on` and called back at `off`: mass, spring, damper, and stops that return a share of the impact speed.
    Gives the position per frame and the acceleration per sub-step (40 per frame)."""
    m = 40; dt = 1 / FPS / m; w = 2 * math.pi * .85 / (window / FPS); x = v = 0.; X, A = [], []; ramp = window * .35
    for i in range(n * m):
        f = 1 + i / m
        if i % m == 0: X.append(x)
        u = min(1, max(0, (f - on) / ramp)) - min(1, max(0, (f - off) / ramp)); v0 = v
        v += (w * w * (u - x) - 2 * zeta * w * v) * dt; x += v * dt
        if x < 0 or x > 1: x = min(1., max(0., x)); v = -bounce * v if abs(v) * dt > 2e-6 else 0.
        A.append((v - v0) / dt)
    return X, A


# ---- breathing of the cover cells
T_AIR, INHALE, HOLD, TAU = 80 / 30, 1.05, .12, .36      # s: 22 breaths a minute; drawn in, held, then let out through the valve (time constant)


def breath(t):
    """Air drawn in, 0..1: steady pump stroke, short hold, passive exponential outflow."""
    t %= T_AIR
    if t < INHALE: return (1 - math.cos(math.pi * t / INHALE)) / 2
    e = lambda q: math.exp(-q / TAU); end = e(T_AIR - INHALE - HOLD)
    return 1. if t < INHALE + HOLD else (e(t - INHALE - HOLD) - end) / (1 - end)


def flow(t): return (breath(t + .005) - breath(t - .005)) / .01


# ---- U-tube manometer (dyed water) reading the pressure in the cover cells against its mean
DP = 294.                                   # pressure amplitude, Pa (assumed pump setting)
R_TUBE, L_COLUMN = .045 * BU, 1.468 * BU    # bore radius, length of the liquid column


def manometer(amp, n):
    """Level change (m) in one leg per frame: rho L x'' + friction + 2 rho g x = p(t), Poiseuille friction; amp(frame) scales the breath."""
    c = 8 * 1.0e-6 / R_TUBE ** 2 + 6.; x = v = 0.; m = 40; dt = 1 / FPS / m; out = []        # + 6 /s: loss at the open ends (assumed)
    for i in range(3 * n):
        if i >= 2 * n: out.append(x)
        for k in range(m):
            t = (i % n + k / m) / FPS; v += (DP * (2 * breath(t) - 1) * amp(i % n + 1) / (998. * L_COLUMN) - c * v - 2 * G / L_COLUMN * x) * dt; x += v * dt
    return out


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
    print(f"vortex depth {(vortex(R_VIAL) - vortex(0)) * mm:.1f} mm at {STIR * 30 / math.pi:.0f} rpm;  spin-up time {R_VIAL ** 2 / (5.78 * NU):.2f} s")
    n = 4000; v = sum(vortex((i + .5) / n * R_VIAL) * 2 * math.pi * ((i + .5) / n * R_VIAL) * R_VIAL / n for i in range(n)); print(f"  volume error of the vortex surface {v * 1e6:.1e} mL"); assert abs(v) < 1e-9
    print(f"slosh {w / 2 / math.pi:.2f} Hz, damping ratio {z:.2f}")
    s = slosh_response(lambda t: 1., 300)[-1]; e = -2 / (XI ** 2 - 1) * R_VIAL / G; print(f"  static check: {s * mm:.3f} vs {e * mm:.3f} mm"); assert abs(s / e - 1) < .01
    for d in (.0045, .007): r = rise(d, H_VIAL); print(f"boiling bubble {d * mm:.1f} mm grows to {r[-1][2] * mm:.1f} mm, surface after {r[-1][0]:.2f} s, Re {speed(r[-1][2]) * r[-1][2] / NU:.1f}")
    X, A = latch(48, 166, 14, 240); print(f"drawer: opening stays within 0..1 ({min(X):.2f}..{max(X):.2f}), at rest at both ends of the loop ({X[0]:.4f}, {X[-1]:.4f})"); assert min(X) >= 0 and max(X) <= 1 and X[-1] < 1e-3
    b = [breath(i / 100) for i in range(268)]; print(f"breath: {60 / T_AIR:.1f} per minute, {min(b):.2f}..{max(b):.2f}, peak inflow {max(flow(i / 100) for i in range(260)):.1f} /s, outflow {min(flow(i / 100) for i in range(260)):.1f} /s")
    q = manometer(lambda f: 1., 240); print(f"manometer: natural {math.sqrt(2 * G / L_COLUMN) / 2 / math.pi:.2f} Hz, level {min(q) * mm:.1f} to {max(q) * mm:.1f} mm for +/-{DP:.0f} Pa (static {DP / (2 * 998 * G) * mm:.1f} mm)")
    k0 = stiffness(SPEED); print(f"cord strain at rest {100 * STRAIN:.0f} %, the same at every setting"); assert STRAIN < 1
    for v in (4., 4.8, 5.6, 6.4):
        k = stiffness(v); a, b = bounce(v, k), bounce(v, k0); L = cord_length(v) * BU
        assert abs(k * L - k0 * cord_length(SPEED) * BU) < 1e-6 and clamp_z(v) >= CLAMP_LOW - 1e-9
        print(f"{v} km/h, {step_rate(v):.2f} steps/s: cord {L * 100:.0f} cm, {k:.0f} N/m -> bounce -{100 * (1 - a[0]):.0f} %, travel {a[1] * 100:.1f} cm;  fixed {k0:.0f} N/m -> -{100 * (1 - b[0]):.0f} %, {b[1] * 100:.1f} cm")
    print(f"walk clip {WALK[0][0]:.1f} to {max(w[0] for w in WALK):.1f} km/h, travel {min(w[2] for w in WALK) * 100:.1f} to {max(w[2] for w in WALK) * 100:.1f} cm, loop closure {abs(WALK[0][2] - 2 * WALK[-1][2] + WALK[-2][2]) * 1000:.1f} mm")
