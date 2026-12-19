// The gang, drawn from the same shapes as the showcase cast (units: 100 = 1 m, feet on y = 0).
// Every shape is drawn twice: a fill, then an ink line slightly off register, like a print.
type Part = [tag: string, attrs: string, fill: string];
export type Who = 'pap' | 'ninong' | 'peekaboo' | 'nerd' | 'newt' | 'chef' | 'trailblazer' | 'scrapey';
export type Spec = { name: string; box: [number, number, number, number]; parts: Part[]; shade: string; over?: string; eyes: [number, number, number][]; iris?: number; voice: number };

const INK = '#1b1b1f';
const gill = (x: number, y: number, a: number): Part => ['rect', `x="${x - 17}" y="${y - 6}" width="34" height="12" rx="6" transform="rotate(${a} ${x} ${y})"`, '#ffd3e0'];

export const CHARS: Record<Who, Spec> = {
  pap: {
    name: 'Pap', box: [-50, -92, 100, 96], voice: 0,
    parts: [['circle', 'cx="0" cy="-43" r="42"', '#fbfaf6']],
    shade: 'M40-56A42 42 0 0 1-32-16 48 48 0 0 0 40-56Z',
    over: `<ellipse cx="-25" cy="-31" rx="7" ry="4" fill="#ff8fa3"/><ellipse cx="25" cy="-31" rx="7" ry="4" fill="#ff8fa3"/><path d="M-6-30Q0-24 6-30" fill="none" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>`,
    eyes: [[-15, -47, 12], [15, -47, 12]],
  },
  ninong: {
    name: 'Ninong', box: [-56, -132, 112, 136], voice: 1,
    parts: [
      ['rect', 'x="-30" y="-10" width="24" height="11" rx="5"', INK], ['rect', 'x="6" y="-10" width="24" height="11" rx="5"', INK],
      ['ellipse', 'cx="0" cy="-60" rx="46" ry="54"', '#2a6f97'],
      ['rect', 'x="-23" y="-122" width="46" height="16" rx="4"', '#e63946'], ['path', 'd="M-32-106H32L26-100H-26Z"', '#e63946'],
    ],
    shade: 'M43-78A46 54 0 0 1-30-18 52 60 0 0 0 43-78Z',
    over: `<path d="M0-66C-8-74-24-70-30-58-20-60-8-56 0-62 8-56 20-60 30-58 24-70 8-74 0-66Z" fill="#2b2118" stroke="${INK}" stroke-width="2"/>`,
    eyes: [[-13, -84, 11], [13, -84, 11]],
  },
  peekaboo: {
    name: 'Peekaboo', box: [-40, -172, 80, 176], voice: 2,
    parts: [
      ['rect', 'x="-25" y="-8" width="16" height="9"', '#5c6578'], ['rect', 'x="9" y="-8" width="16" height="9"', '#5c6578'],
      ['rect', 'x="-28" y="-158" width="56" height="152"', '#8d99ae'], ['rect', 'x="-32" y="-165" width="64" height="9"', '#6c7689'],
    ],
    shade: 'M10-156H28V-6H-8Z', over: `<path d="M-15-144Q0-152 15-144" fill="none" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>`,
    eyes: [[0, -120, 20]],
  },
  nerd: {
    name: 'Nerd', box: [-60, -92, 124, 96], voice: 3,
    parts: [
      ['rect', 'x="-50" y="-60" width="14" height="56"', '#e63946'],
      ['path', 'd="M-37-74L-27-84H47L37-74Z"', '#b9e2f5'], ['path', 'd="M37-74L47-84V-10L37 0Z"', '#78b4d6'],
      ['rect', 'x="-37" y="-74" width="74" height="74"', '#9ad0ec'],
      ['path', 'd="M34-64L56-71 58-66 36-59Z"', '#f6c445'], ['rect', 'x="11" y="-21" width="18" height="15"', '#ffffff'],
    ],
    shade: 'M37-40V0H-22Z',
    over: `<path d="M15-27v7" stroke="#e63946" stroke-width="3"/><path d="M20-28v8" stroke="#1d3557" stroke-width="3"/><path d="M25-27v7" stroke="#2a9d8f" stroke-width="3"/><circle cx="-16" cy="-45" r="16" fill="none" stroke="${INK}" stroke-width="4.5"/><circle cx="17" cy="-45" r="16" fill="none" stroke="${INK}" stroke-width="4.5"/><path d="M-32-48H-37M33-48H37" stroke="${INK}" stroke-width="3"/>`,
    eyes: [[-16, -45, 14], [17, -45, 14]],
  },
  newt: {
    name: 'Newt', box: [-72, -88, 144, 92], voice: 4,
    parts: [
      gill(-50, -24, -20), gill(-54, -44, 8), gill(-46, -64, 38), gill(50, -24, 20), gill(54, -44, -8), gill(46, -64, -38),
      ['circle', 'cx="0" cy="-40" r="39"', '#ffe9f0'],
    ],
    shade: 'M37-52A39 39 0 0 1-30-15 45 45 0 0 0 37-52Z',
    over: `<path d="M-7-28Q0-21 7-28" fill="none" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="-24" cy="-29" rx="6" ry="3.4" fill="#ff8fb1"/><ellipse cx="24" cy="-29" rx="6" ry="3.4" fill="#ff8fb1"/>`,
    eyes: [[-14, -43, 9.5], [14, -43, 9.5]],
  },
  chef: {
    name: 'Chef', box: [-48, -112, 116, 116], voice: 5,
    parts: [
      ['path', 'd="M38-26L52-58 56-56 43-20Z"', '#8a5a3a'], ['rect', 'x="47" y="-78" width="15" height="20" transform="rotate(16 54 -68)"', '#c9ccd6'],
      ['circle', 'cx="-14" cy="-86" r="17"', '#fff'], ['circle', 'cx="14" cy="-86" r="17"', '#fff'], ['circle', 'cx="0" cy="-92" r="17"', '#fff'],
      ['path', 'd="M-22-82H22L20-56H-20Z"', '#fff'],
      ['rect', 'x="-38" y="-57" width="76" height="57" rx="7"', '#fff3e0'],
      ['rect', 'x="-41" y="-54" width="82" height="7" rx="3.5"', '#e76f51'], ['rect', 'x="-41" y="-13" width="82" height="7" rx="3.5"', '#e76f51'],
    ],
    shade: 'M38-46V0H-14Z', eyes: [[-14, -31, 11.5], [14, -31, 11.5]],
    over: `<path d="M-4-18Q0-15 4-18" fill="none" stroke="${INK}" stroke-width="2.2" stroke-linecap="round"/>`,
  },
  trailblazer: {
    name: 'Trailblazer', box: [-52, -104, 122, 108], voice: 6,
    parts: [
      ['path', 'd="M50-32V-40A8 8 0 0 1 64-40V-32" fill-opacity="0"', 'none'], ['rect', 'x="43" y="-32" width="25" height="32"', '#90be6d'],
      ['path', 'd="M-46-5Q-46 0-40 0H40Q46 0 46-5L22-74Q0-90-22-74Z"', '#ffc43d'],
      ['path', 'd="M-18-78A18 14 0 0 1 18-78Z"', '#1d3557'], ['path', 'd="M-12-78H30L26-73H-12Z"', '#1d3557'],
      ['rect', 'x="13" y="-21" width="12" height="15"', '#fff'],
    ],
    shade: 'M30-50L46-5Q46 0 40 0H-10Z', eyes: [[-13, -42, 12], [14, -42, 12]],
  },
  scrapey: {
    name: 'Scrapey', box: [-50, -132, 132, 136], voice: 7,
    parts: [
      ['path', 'd="M42-28L62-92 66-90 46-24Z"', '#8a5a3a'], ['circle', 'cx="68" cy="-102" r="13" fill-opacity="0.25"', '#fff'],
      ['circle', 'cx="-22" cy="-6" r="7"', INK], ['circle', 'cx="22" cy="-6" r="7"', INK],
      ['rect', 'x="-1.5" y="-114" width="3" height="32"', '#c9ccd6'], ['circle', 'cx="0" cy="-118" r="6.5"', '#ff4a1c'],
      ['rect', 'x="-42" y="-80" width="84" height="70"', '#4361ee'], ['rect', 'x="-45" y="-87" width="90" height="9"', '#3046c9'],
      ['circle', 'cx="0" cy="-27" r="12"', '#dff3ff'],
    ],
    shade: 'M22-78H42V-10H2Z', eyes: [[-14, -58, 12], [14, -58, 12]],
  },
};

// SVG markup for a character's body (the eyes are separate, so they can look around).
export function body(s: Spec) {
  const part = (p: Part, line: boolean) => `<${p[0]} ${p[1]} ${line ? 'fill="none"' : `fill="${p[2]}"`}/>`;
  // Each part gets its own fill then line, so nearer parts cover the lines behind them.
  return s.parts.map((p) => `<g class="fill">${part(p, false)}</g><g class="line">${part(p, true)}</g>`).join('') + `<path class="shade" d="${s.shade}"/>${s.over ?? ''}`;
}
