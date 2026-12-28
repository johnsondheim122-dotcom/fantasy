A = [(0.5, 0.0208), (0.72, 0.0225), (0.8, 0.031), (0.9, 0.0305), (0.97, 0.014), (1, 0)]

def am(p):
    p = min(max(p, 0.0005), 0.9995)
    return round(-100 * p / (1 - p)) if p >= 0.5 else round(100 * (1 - p) / p)

def pair(pa):
    q = max(pa, 1 - pa)
    i = next((i for i in range(5) if q <= A[i + 1][0] or i == 4))
    (a, u), (b, v) = (A[i], A[i + 1])
    f = q + u + (v - u) * (q - a) / (b - a)
    t = max(0.0416, min(0.0476, 0.0476 - (f - 0.535) * 0.3))
    x, y = (am(f), am(min(1 + t - f, 1 - q + 0.0118 if q > 0.9 else 1)))
    if x >= -111:
        return (-110, -110)
    return (x, y) if pa >= 0.5 else (y, x)
if __name__ == '__main__':
    for p in (0.5, 0.52, 0.55, 0.6, 0.64, 0.68, 0.72, 0.76, 0.8, 0.85, 0.9, 0.95, 0.98):
        print(p, pair(p))
