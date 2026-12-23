"""Timing of the explode loop, shared by explode.py and check.py"""
N, FPS, TURNS = 216, 24, 2
def ss(x): x = min(max(x, 0), 1); return x*x*x*(x*(6*x-15)+10)
def amount(f, k):
    """k = 0..1, how far out the part travels: far parts leave first and return last"""
    t = f/N; d = .07*(1-k); return ss((t-.08-d)/.26)*(1-ss((t-.62-(.07-d))/.26))
def win(f, a, b, c, d): t = f/N; return ss((t-a)/(b-a))*(1-ss((t-c)/(d-c)))
def gate_angle(f): return -22*win(f, .04, .135, .875, .97)      # degrees about Z
def offset(f, v, far, hinge, gate=False):
    """hinge order: gate swings open, pin and spring come out, gate slides off the lug, then lifts; reversed on the way back"""
    if gate: z, s = win(f, .31, .4, .6, .69), win(f, .235, .315, .685, .765)
    elif hinge: z, s = win(f, .13, .24, .77, .88), win(f, .235, .315, .685, .765)
    else: z, s = amount(f, min(1, abs(v[2])/far)), win(f, .12, .36, .64, .87)
    return (v[0]*s, v[1]*s, v[2]*z)
