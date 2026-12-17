// Full-quality frames, exactly as the final render draws them.
// usage: node editor/still.ts [project] <seconds>...   -> .cache/stills/t<seconds>.png
import path from 'node:path';
import { load, stills } from './engine.ts';

const args = process.argv.slice(2);
const p = await load(args[0] && isNaN(+args[0]) ? args.shift() : undefined);
if (!args.length || args.some((t) => isNaN(+t))) throw new Error('usage: node editor/still.ts [project] <seconds>...');
for (const f of await stills(p, args.map(Number))) console.log(path.relative(p.dir, f));
