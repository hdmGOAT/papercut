// Install papercut, or check what's ready. Run from the repo:
//
//   npm run setup                    everything for editing, 2D, 3D, characters, sound effects
//   npm run setup narration cutout   optional AI tools, by name (npm run doctor lists them)
//   npm run doctor                   what works, what's missing, how to fix it
//
// Safe to run again: it keeps what's there and finishes what isn't, and downloads resume.
// Nothing is installed outside this folder, except the download caches of uv, npm and Hugging Face.
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const at = (p: string) => path.join(ROOT, p);
const CORE = '.venv', ENHANCE = 'tools/audio/.venv-enhance', MOSS = 'tools/audio/.venv-moss', TTS = 'tools/tts/.venv';
const CORE_PYTHON = '>=3.12,<3.15';

type File = { to: string; url: string; size: number; sha256: string };
type Addon = {
  does: string; size: string; nvidia?: boolean;
  venv: string; modules: string[]; files?: File[]; needs?: string[]; install: () => void; after?: () => void;
};

// ---------- what to download (exact revisions, checked by hash) ----------
const hf = (repo: string, rev: string, dir: string, files: [string, number, string][]): File[] =>
  files.map(([f, size, sha256]) => ({ to: `${dir}/${f}`, url: `https://huggingface.co/${repo}/resolve/${rev}/${f}`, size, sha256 }));
const github = (release: string, dir: string, files: [string, number, string][]): File[] =>
  files.map(([f, size, sha256]) => ({ to: `${dir}/${f}`, url: `https://github.com/${release}/${f}`, size, sha256 }));

const RESEMBLE = hf('ResembleAI/resemble-enhance', '4e3510ce4a8391159f665903544c5150bee7b2cb', 'tools/audio/models/resemble-enhance', [
  ['enhancer_stage2/hparams.yaml', 717, '80c3f15bc5a5b2cacf2c698699a0f6599d62911c0d53e1d6dee895c0d7cbaeac'],
  ['enhancer_stage2/ds/G/latest', 7, '37a8eec1ce19687d132fe29051dca629d164e2c4958ba141d5f4133a33f0688f'],
  ['enhancer_stage2/ds/G/default/mp_rank_00_model_states.pt', 713176232, 'f9d035f318de3e6d919bc70cf7ad7d32b4fe92ec5cbe0b30029a27f5db07d9d6'],
]);
const MATTING = github('PeterL1n/RobustVideoMatting/releases/download/v1.0.0', 'tools/video/models', [
  ['rvm_mobilenetv3_fp32.torchscript', 15501891, 'f01e0c9338b9a6a31b881ea6d4360d70c1e549701b3792e14c9ed88d6196c5a1'],
  ['rvm_resnet50_fp32.torchscript', 108063684, '072adec3c75a1af773ec35d8b595612f8e3472b7a4b8a210684432b493376852'],
]);
const VOICES = [
  ...hf('ResembleAI/chatterbox', '5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18', 'tools/tts/models/chatterbox', [
    ['tokenizer.json', 25470, 'd71e3a44eabb1784df9a68e9f95b251ecbf1a7af6a9f50835856b2ca9d8c14a5'],
    ['conds.pt', 107374, '6552d70568833628ba019c6b03459e77fe71ca197d5c560cef9411bee9d87f4e'],
    ['ve.safetensors', 5695784, 'f0921cab452fa278bc25cd23ffd59d36f816d7dc5181dd1bef9751a7fb61f63c'],
    ['s3gen.safetensors', 1056484620, '2b78103c654207393955e4900aac14a12de8ef25f4b09424f1ef91941f161d4e'],
    ['t3_cfg.safetensors', 2129653744, '914cb1696f47527fe8852ca8f1fe1fa63cb34f76f9c715e84e067b744dd0da81'],
  ]),
  ...github('thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0', 'tools/tts/models/kokoro', [
    ['voices-v1.0.bin', 28214398, 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'],
    ['kokoro-v1.0.onnx', 325532387, '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'],
  ]),
];
const REFERENCE_VOICES = ['af_heart', 'am_onyx', 'bf_emma', 'bm_george'];

// ---------- the optional tools ----------
// resemble-enhance imports DeepSpeed, a large package that only its training code uses: a stand-in is enough.
const DEEPSPEED = {
  '__init__.py': '"""Stand-in made by tools/setup.ts: resemble-enhance imports DeepSpeed, but only training uses it."""\nclass DeepSpeedConfig: pass\ndef init_distributed(*a, **k): pass\n',
  'accelerator/__init__.py': 'def get_accelerator(): raise RuntimeError("DeepSpeed stand-in: training is not supported")\n',
  'runtime/__init__.py': '',
  'runtime/engine.py': 'class DeepSpeedEngine: pass\n',
  'runtime/utils.py': 'def clip_grad_norm_(*a, **k): raise RuntimeError("DeepSpeed stand-in: training is not supported")\n',
};
const enhance = () => {
  venv(ENHANCE, '3.11');
  pip(ENHANCE, '--no-deps', '-r', 'requirements/enhance.txt');
  for (const [f, text] of Object.entries(DEEPSPEED)) {
    const to = at(`${ENHANCE}/lib/python3.11/site-packages/deepspeed/${f}`);
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.writeFileSync(to, text);
  }
};
const ADDONS: Record<string, Addon> = {
  narration: {
    does: 'narrate a script (Chatterbox)', size: '9 GB', venv: TTS, modules: ['chatterbox', 'kokoro_onnx', 'torch'], files: VOICES,
    needs: REFERENCE_VOICES.map((v) => `tools/tts/voices/${v}.wav`),
    install: () => { venv(TTS, '3.11'); pip(TTS, '--no-deps', '-r', 'requirements/narration.txt'); },
    after: () => {
      const missing = REFERENCE_VOICES.filter((v) => !fs.existsSync(at(`tools/tts/voices/${v}.wav`)));
      fs.mkdirSync(at('tools/tts/voices'), { recursive: true });
      if (missing.length) run(py(TTS), ['make_voice_bank.py', ...missing], at('tools/tts'));
    },
  },
  'voice-cleanup': { does: 'clean up a recorded voice (Resemble Enhance)', size: '7 GB', venv: ENHANCE, modules: ['resemble_enhance', 'deepspeed', 'torch'], files: RESEMBLE, install: enhance },
  cutout: { does: 'cut a person out of footage (Robust Video Matting)', size: '6 GB', venv: ENHANCE, modules: ['torch'], files: MATTING, install: enhance },
  'sound-ai': {
    does: 'sound effects from a text prompt (MOSS-SoundEffect)', size: '19 GB', nvidia: true, venv: MOSS, modules: ['moss_soundeffect_v2', 'torch'],
    install: () => {
      const repo = 'tools/audio/models/MOSS-TTS';
      clone('https://github.com/OpenMOSS/MOSS-TTS.git', '6d24d68d3cb785c9ce8b627e18e1ae83c162c7f0', repo);
      venv(MOSS, '3.12');
      pip(MOSS, '--extra-index-url', 'https://download.pytorch.org/whl/cu128', '--index-strategy', 'unsafe-best-match',
        '-c', 'requirements/sound-ai.txt', '-e', `${repo}/moss_soundeffect_v2[torch-cu128]`);
      note('The model itself (~11 GB) downloads the first time you make a sound.');
    },
  },
};

// ---------- helpers ----------
const tty = process.stdout.isTTY;
const paint = (code: number, s: string) => (tty ? `\x1b[${code}m${s}\x1b[0m` : s);
const ok = (s: string) => console.log(`  ${paint(32, 'ok')}       ${s}`);
const bad = (s: string, fix: string) => console.log(`  ${paint(31, 'missing')}  ${s}\n           ${fix}`);
const warn = (s: string) => console.log(`  ${paint(33, 'note')}     ${s}`);
const note = (s: string) => console.log(s);
const step = (s: string) => console.log(`\n${paint(1, s)}`);
class Stop extends Error {}

const py = (v: string) => at(`${v}/bin/python`);
function out(cmd: string, args: string[]) {
  const r = spawnSync(cmd, args, { encoding: 'utf8' });
  return r.status === 0 ? r.stdout : null;
}
function run(cmd: string, args: string[], cwd = ROOT) {
  // A shell's active environment must not leak into the ones made here.
  const { VIRTUAL_ENV: _, ...env } = process.env;
  // Some packages are 600 MB+: on a slow line, uv's own 30 s limit gives up too early.
  // Dozens of downloads at once would starve each other there too.
  env.UV_HTTP_TIMEOUT ??= '300';
  env.UV_CONCURRENT_DOWNLOADS ??= '4';
  let r, began, tries = 0;
  do {
    if (tries) note(`\nThat stopped partway, most likely the connection. Trying again (${tries} of 3); finished downloads are kept.`);
    began = Date.now();
    r = spawnSync(cmd, args, { cwd, env, stdio: 'inherit' });
    // A mistake fails at once; a dropped download fails late, and is worth another go.
  } while (r.status && !r.signal && cmd === uvPath && Date.now() - began > 60_000 && ++tries <= 3);
  if (r.error || r.status !== 0) throw new Stop(`this step failed: ${path.basename(cmd)} ${args.join(' ')}`);
}
const has = (v: string, modules: string[]) =>
  fs.existsSync(py(v)) && out(py(v), ['-I', '-c', 'import importlib.util as u, sys; sys.exit(not all(u.find_spec(m) for m in sys.argv[1:]))', ...modules]) !== null;

// uv installs the Python packages (and Python itself when it has to). Yours if you have it, else our own copy.
let uvPath = '';
function uv() {
  if (uvPath) return uvPath;
  if (out('uv', ['--version'])) return (uvPath = 'uv');
  const own = at('.cache/uv/bin/uv');
  if (!fs.existsSync(own)) {
    const python = ['python3', 'python3.14', 'python3.13', 'python3.12'].find((p) => out(p, ['-c', 'import venv, ensurepip']) !== null);
    if (!python) throw new Stop('needs uv (https://docs.astral.sh/uv/getting-started/installation) or Python 3 with venv');
    run(python, ['-m', 'venv', at('.cache/uv')]);
    run(at('.cache/uv/bin/python'), ['-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'uv']);
  }
  return (uvPath = own);
}
function venv(dir: string, python: string) {
  if (out(py(dir), ['-c', '']) === null) run(uv(), ['venv', '-q', '--clear', '--python', python, at(dir)]);
}
const pip = (dir: string, ...args: string[]) => run(uv(), ['pip', 'install', '--python', py(dir), ...args]);

function clone(url: string, rev: string, dir: string) {
  if (out('git', ['-C', at(dir), 'rev-parse', '--verify', '-q', 'HEAD']) !== null && fs.existsSync(at(`${dir}/.git`))) return;
  fs.mkdirSync(at(dir), { recursive: true });
  run('git', ['init', '-q'], at(dir));
  run('git', ['fetch', '-q', '--depth', '1', url, rev], at(dir));
  run('git', ['-c', 'advice.detachedHead=false', 'checkout', '-q', 'FETCH_HEAD'], at(dir));
}

const present = (f: File) => fs.statSync(at(f.to), { throwIfNoEntry: false })?.size === f.size;
async function download(f: File) {
  if (present(f)) return;
  const to = at(f.to), part = `${to}.part`, name = path.basename(f.to);
  fs.mkdirSync(path.dirname(to), { recursive: true });
  for (let tries = 1; ; tries++) {
    let have = fs.statSync(part, { throwIfNoEntry: false })?.size ?? 0;
    if (have > f.size) { fs.rmSync(part); have = 0; }
    if (have === f.size) break;
    try {
      const res = await fetch(f.url, { headers: have ? { range: `bytes=${have}-` } : {}, signal: AbortSignal.timeout(6 * 3600e3) });
      if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);
      if (res.status !== 206) have = 0;
      const file = fs.openSync(part, have ? 'a' : 'w');
      let shown = 0;
      try {
        for await (const chunk of res.body) {
          fs.writeSync(file, chunk);
          have += chunk.length;
          if (tty && Date.now() - shown > 200) { shown = Date.now(); process.stdout.write(`\r  ${name}  ${Math.floor((have / f.size) * 100)}% of ${Math.ceil(f.size / 1e6)} MB `); }
        }
      } finally { fs.closeSync(file); }
    } catch (e) {
      if (tries >= 5) throw new Stop(`could not download ${f.url} (${(e as Error).message}). Run the same command again to resume.`);
      await new Promise((r) => setTimeout(r, 2000 * tries));
    }
  }
  const sum = crypto.createHash('sha256');
  for await (const chunk of fs.createReadStream(part)) sum.update(chunk);
  if (sum.digest('hex') !== f.sha256) { fs.rmSync(part); throw new Stop(`${name} arrived damaged and was deleted. Run the same command again.`); }
  fs.renameSync(part, to);
  console.log(`${tty ? '\r' : ''}  ${name}  ${(f.size / 1e6).toFixed(f.size < 1e6 ? 2 : 0)} MB, checked        `);
}

// ---------- programs you install yourself ----------
const MAC = process.platform === 'darwin';
function ffmpegReady() {
  const list = out('ffmpeg', ['-hide_banner', '-encoders']);
  if (!list || !out('ffprobe', ['-version'])) { bad('FFmpeg', MAC ? 'brew install ffmpeg' : 'install the "ffmpeg" package (Debian, Ubuntu: sudo apt install ffmpeg)'); return false; }
  if (!list.includes('libx264')) { bad('FFmpeg with the x264 encoder', 'this FFmpeg was built without libx264; install the full build'); return false; }
  ok('FFmpeg');
  return true;
}
function blenderReady() {
  const exe = [process.env.BLENDER, 'blender', '/Applications/Blender.app/Contents/MacOS/Blender'].find((b) => b && out(b, ['--version']));
  const version = exe && out(exe, ['--version'])!.match(/Blender (\d+)\.(\d+)/);
  if (!version) return bad('Blender (only for 3D scenes; everything else works without it)', MAC ? 'brew install --cask blender' : 'https://www.blender.org/download, then put it on your PATH or set BLENDER=/path/to/blender');
  ok(`Blender ${version[1]}.${version[2]}`);
  if (+version[1] < 5) warn('papercut is tested on Blender 5.2; older versions may not render the same');
}

const CORE_MODULES = ['numpy', 'scipy', 'PIL', 'soundfile', 'cv2', 'faster_whisper', 'av', 'librosa'];
const addonReady = (a: Addon) => has(a.venv, a.modules) && (a.files ?? []).every(present) && (a.needs ?? []).every((f) => fs.existsSync(at(f)));

function doctor() {
  step('Core');
  ok(`Node ${process.versions.node}`);
  let good = ffmpegReady();
  if (fs.existsSync(at('node_modules/remotion/package.json'))) ok('Node packages'); else { bad('Node packages', 'npm run setup'); good = false; }
  if (has(CORE, CORE_MODULES)) ok('Python packages'); else { bad('Python packages', 'npm run setup'); good = false; }
  blenderReady();
  step('Optional AI tools');
  for (const [name, a] of Object.entries(ADDONS)) {
    if (addonReady(a)) ok(`${name.padEnd(14)} ${a.does}`);
    else console.log(`  ${paint(2, '-')}        ${name.padEnd(14)} ${a.does}. ${a.size}${a.nvidia ? ', NVIDIA only' : ''}: npm run setup ${name}`);
  }
  console.log(good ? '\nReady.' : '\nNot ready yet: see "missing" above.');
  return good;
}

async function setupCore() {
  if (!ffmpegReady()) throw new Stop('install FFmpeg first, then run this again');
  step('Node packages');
  run('npm', ['ci', '--no-audit', '--no-fund']);
  step('Python packages');
  venv(CORE, CORE_PYTHON);
  pip(CORE, '-r', 'requirements.txt');
  step('Headless browser (draws titles and 2D shots)');
  const { ensureBrowser } = await import('@remotion/renderer');
  await ensureBrowser();
  fs.mkdirSync(at('projects'), { recursive: true });
}

async function main() {
  const args = process.argv.slice(2);
  if (args[0] === '--check') return void (process.exitCode = doctor() ? 0 : 1);
  if (process.platform === 'win32') throw new Stop('papercut runs on Linux and macOS. On Windows, use it inside WSL: https://learn.microsoft.com/windows/wsl/install');
  if (MAC && process.arch !== 'arm64') throw new Stop('papercut needs a Mac with Apple silicon (M1 or later): packages it uses no longer support Intel Macs. If yours is one, install the arm64 build of Node.');
  const unknown = args.filter((a) => !Object.hasOwn(ADDONS, a));
  if (unknown.length) throw new Stop(`no such tool: ${unknown.join(', ')}. There is: ${Object.keys(ADDONS).join(', ')}`);

  if (!args.length || !has(CORE, CORE_MODULES)) await setupCore();
  for (const name of args) {
    const a = ADDONS[name];
    step(`${name}: ${a.does}`);
    if (addonReady(a)) { note('  already installed'); continue; }
    if (a.nvidia && out('nvidia-smi', ['-L']) === null) throw new Stop(`${name} needs an NVIDIA graphics card (nvidia-smi found none)`);
    a.install();
    for (const f of a.files ?? []) await download(f);
    a.after?.();
    if (!addonReady(a)) throw new Stop(`${name} installed but isn't complete; run npm run doctor`);
  }
  if (!doctor()) process.exitCode = 1;
  else if (!args.length) console.log('Make your first video: tools/new_project.sh my-video, or try the examples in the README.');
}

main().catch((e) => {
  console.error(`\n${paint(31, 'Stopped:')} ${e instanceof Stop ? e.message : e.stack}`);
  process.exit(1);
});
