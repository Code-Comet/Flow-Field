# curl_flow_move.py
import math, random, time, pygame

# ===== Settings (tuned for obvious motion) =====
W, H = 1280, 720
TARGET_FPS = 120

N_PARTICLES = 100
SPEED = 300000.0          # ↑ doubled
TRAIL_DECAY = 18       # lower -> longer trails
DOT_SIZE = 2

# Stronger, faster field
K1, K2, K3 = 0.0035, 0.0042, 0.0030   # ↑ higher spatial frequencies
P1, P2, P3 = 0.8, 0.55, 0.45          # ↑ faster time evolution
WARP = 0.0016                          # ↑ more warp

BG = (5, 6, 10)
PALETTE = [(180,255,220), (80,210,180), (30,160,140)]
# ===============================================

random.seed(7)

MARGIN_X = 80   # pixels from left/right
MARGIN_Y = 60   # pixels from top/bottom

XMIN, XMAX = MARGIN_X, W - MARGIN_X
YMIN, YMAX = MARGIN_Y, H - MARGIN_Y

def wrap(x, y):
    if x < XMIN: x = XMAX - (XMIN - x) % (XMAX - XMIN)
    if x >= XMAX: x = XMIN + (x - XMAX) % (XMAX - XMIN)
    if y < YMIN: y = YMAX - (YMIN - y) % (YMAX - YMIN)
    if y >= YMAX: y = YMIN + (y - YMAX) % (YMAX - YMIN)
    return x, y

def field(x, y, t):
    # Time-warped coordinates add complexity
    wx = x + math.sin(y * WARP + t * 0.9) * 160.0
    wy = y + math.sin(x * WARP + t * 0.7) * 160.0

    # Potential φ; velocity = (∂φ/∂y, -∂φ/∂x)
    dphidx = K1*math.cos(K1*wx + P1*t) + K3*math.cos(K3*(wx+wy) + P3*t)
    dphidy = K2*math.cos(K2*wy + P2*t) + K3*math.cos(K3*(wx+wy) + P3*t)
    return dphidy, -dphidx

class Particles:
    __slots__ = ("x","y","lane")
    def __init__(self, n):
        self.x = [random.random()*W for _ in range(n)]
        self.y = [random.random()*H for _ in range(n)]
        self.lane = [random.randrange(3) for _ in range(n)]
    def resize(self, n):
        cur = len(self.x)
        if n > cur:
            add = n-cur
            self.x += [random.random()*W for _ in range(add)]
            self.y += [random.random()*H for _ in range(add)]
            self.lane += [random.randrange(3) for _ in range(add)]
        elif n < cur:
            self.x = self.x[:n]; self.y = self.y[:n]; self.lane = self.lane[:n]
    def shuffle(self):
        for i in range(len(self.x)):
            self.x[i] = random.random()*W
            self.y[i] = random.random()*H
            self.lane[i] = random.randrange(3)

def make_dot(color):
    s = pygame.Surface((DOT_SIZE*2+1, DOT_SIZE*2+1), pygame.SRCALPHA)
    pygame.draw.circle(s, color + (210,), (DOT_SIZE, DOT_SIZE), DOT_SIZE)
    return s.convert_alpha()

def main():
    pygame.init()
    pygame.display.set_caption("Curl Flow — it moves now (pygame)")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()

    trail = pygame.Surface((W, H), pygame.SRCALPHA).convert_alpha()
    fade  = pygame.Surface((W, H), pygame.SRCALPHA).convert_alpha()
    fade.fill((0, 0, 0, TRAIL_DECAY))

    parts = Particles(N_PARTICLES)
    dots = [make_dot(c) for c in PALETTE]

    paused = False
    t = 0.0                        # explicit simulation time
    speed_scale = 1.0
    screenshot_id = 1
    n_target = N_PARTICLES

    running = True
    while running:
        # fixed-ish dt for consistent motion; clamp to avoid huge jumps
        dt_ms = clock.tick(TARGET_FPS)
        dt = max(0.0, min(dt_ms / 1000.0, 1/30))
        if not paused:
            t += dt * speed_scale

        for e in pygame.event.get():
            if e.type == pygame.QUIT: running = False
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_q): running = False
                elif e.key == pygame.K_SPACE: paused = not paused
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS): speed_scale *= 1.15
                elif e.key == pygame.K_MINUS: speed_scale /= 1.15
                elif e.key == pygame.K_r: parts.shuffle()
                elif e.key == pygame.K_s:
                    pygame.image.save(screen, f"curl_flow_{screenshot_id:03d}.png"); screenshot_id += 1
                elif e.key == pygame.K_LEFTBRACKET:
                    n_target = max(1000, n_target - 1000); parts.resize(n_target)
                elif e.key == pygame.K_RIGHTBRACKET:
                    n_target = min(16000, n_target + 1000); parts.resize(n_target)

        # fade trails
        trail.blit(fade, (0, 0))

        # advect particles
        step = SPEED * dt * speed_scale
        for i in range(len(parts.x)):
            x = parts.x[i]; y = parts.y[i]
            vx, vy = field(x, y, t)
            x += vx * step
            y += vy * step
            x, y = wrap(x, y)
            parts.x[i] = x; parts.y[i] = y
            trail.blit(dots[parts.lane[i]], (int(x)-DOT_SIZE, int(y)-DOT_SIZE))

        screen.fill(BG)
        screen.blit(trail, (0, 0))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
