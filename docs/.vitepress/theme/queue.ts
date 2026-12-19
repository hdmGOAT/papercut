// Fetches clips quietly, one after another in page order, once the page itself has loaded, so they're ready
// before you reach them. Near the screen they still load at once.
type Job = { still: () => void; clip: () => Promise<void> };
let jobs: Job[] = [], timer = 0, busy = false;
async function work() {
  if (busy) return;
  busy = true;
  jobs.forEach((j) => j.still());      // the still pictures first: they're tiny
  for (let j; (j = jobs.shift()); ) await j.clip();
  busy = false;
}
export function enqueue(job: Job) {
  jobs.push(job);
  const start = () => { clearTimeout(timer); timer = window.setTimeout(work, 300); };
  if (document.readyState === 'complete') start(); else addEventListener('load', start, { once: true });
  return () => { jobs = jobs.filter((j) => j !== job); };
}
