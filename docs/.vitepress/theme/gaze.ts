// Everyone looks at the pointer. One listener for the page, one update per frame, only for those on screen.
const seen = new Map<Element, boolean>();
let io: IntersectionObserver | undefined, queued = false, px = 0, py = 0;
function update() {
  queued = false;
  const aims = [...seen].filter(([, on]) => on).map(([el]) => {
    const b = el.getBoundingClientRect(), dx = px - (b.left + b.width / 2), dy = py - (b.top + b.height * 0.35), d = Math.hypot(dx, dy) || 1, k = Math.min(1, d / 90) / d;
    return [el as HTMLElement, dx * k, dy * k] as const;
  });
  for (const [el, x, y] of aims) { el.style.setProperty('--ex', x.toFixed(2)); el.style.setProperty('--ey', y.toFixed(2)); }
}
const move = (e: PointerEvent) => { px = e.clientX; py = e.clientY; if (!queued) { queued = true; requestAnimationFrame(update); } };
export function watchPointer(el: Element) {
  if (!io) {
    io = new IntersectionObserver((es) => es.forEach((e) => seen.has(e.target) && seen.set(e.target, e.isIntersecting)));
    addEventListener('pointermove', move, { passive: true });
    addEventListener('pointerdown', move, { passive: true });
  }
  seen.set(el, false); io.observe(el);
  return () => { seen.delete(el); io!.unobserve(el); };
}
