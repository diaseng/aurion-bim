// Geometry helpers — snap, distance, projection along walls

export const snap = (v, size) => Math.round(v / size) * size;

export const snapPoint = (p, gridSize) => ({
  x: snap(p.x, gridSize),
  y: snap(p.y, gridSize),
});

export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

// Project point p onto segment a-b; returns t in [0,1] and closest point
export const projectOnSegment = (p, a, b) => {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const len2 = dx * dx + dy * dy;
  if (len2 === 0) return { t: 0, point: { ...a }, distance: dist(p, a) };
  let t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / len2;
  t = Math.max(0, Math.min(1, t));
  const point = { x: a.x + t * dx, y: a.y + t * dy };
  return { t, point, distance: dist(p, point) };
};

export const wallPointAtT = (wall, t) => ({
  x: wall.a.x + (wall.b.x - wall.a.x) * t,
  y: wall.a.y + (wall.b.y - wall.a.y) * t,
});

export const wallAngle = (wall) =>
  Math.atan2(wall.b.y - wall.a.y, wall.b.x - wall.a.x);
