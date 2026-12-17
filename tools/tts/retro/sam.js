// usage: node sam.js in.txt out.wav [pitch] [speed]  -- SAM chokes on long input, so speak sentence by sentence
const fs = require('fs'); const SamJs = require('sam-js');
const [,, inp, out, pitch = 80, speed = 72] = process.argv;
const sam = new SamJs({ pitch: +pitch, speed: +speed, mouth: 128, throat: 128 });
const text = fs.readFileSync(inp, 'utf8').replace(/[‘’]/g, "'").replace(/[“”]/g, '"');
const parts = text.split(/(?<=[.!?:;,])\s+/).map(s => s.trim()).filter(Boolean);
const chunks = [];
for (const p of parts) {
  const words = p.split(/\s+/); let cur = '';
  for (const w of words) { if ((cur + ' ' + w).length > 100) { chunks.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w; }
  if (cur) chunks.push(cur);
}
const bufs = [];
for (const c of chunks) {
  const b = sam.buf8(c.replace(/\d+/g, n => n)); if (b) bufs.push(Buffer.from(b));
  bufs.push(Buffer.alloc(/[.!?:]$/.test(c) ? 22050 * 0.35 : 22050 * 0.12, 128));
}
const data = Buffer.concat(bufs); const h = Buffer.alloc(44);
h.write('RIFF', 0); h.writeUInt32LE(36 + data.length, 4); h.write('WAVE', 8); h.write('fmt ', 12);
h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(22050, 24);
h.writeUInt32LE(22050, 28); h.writeUInt16LE(1, 32); h.writeUInt16LE(8, 34); h.write('data', 36); h.writeUInt32LE(data.length, 40);
fs.writeFileSync(out, Buffer.concat([h, data]));
