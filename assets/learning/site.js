for (const toggle of document.querySelectorAll('[aria-controls]')) {
  const entries = [...document.getElementById(toggle.getAttribute('aria-controls')).querySelectorAll('details')];
  const update = () => { toggle.textContent = entries.every(item => item.open) ? 'Collapse all' : 'Expand all'; };
  toggle.hidden = false;
  toggle.onclick = () => {
    const open = !entries.every(item => item.open);
    for (const item of entries) item.open = open;
  };
  for (const item of entries) item.addEventListener('toggle', update);
}
for (const copy of document.querySelectorAll('#copy, #cite [data-copy]')) {
  if (!navigator.clipboard) continue;
  const source = copy.dataset.copy ? document.getElementById(copy.dataset.copy) : document.querySelector('pre');
  copy.hidden = false;
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(source.textContent);
      copy.textContent = 'Copied';
    } catch {
      copy.textContent = 'Select the citation below to copy';
    }
    setTimeout(() => { copy.textContent = 'Copy BibTeX'; }, 2200);
  };
}
let previous = [];
window.addEventListener('beforeprint', () => {
  previous = [...document.querySelectorAll('details:not([open])')];
  for (const item of previous) item.open = true;
});
window.addEventListener('afterprint', () => { for (const item of previous) item.open = false; });

// The SVG contains a static example for readers without JavaScript.
const figure = document.querySelector('[data-demo]');
if (figure) {
  const slider = figure.querySelector('input');
  const curve = figure.querySelector('#trajectory');
  const kind = figure.dataset.demo;
  function redraw() {
    const k = Number(slider.value);
    figure.querySelector('output').value = k.toFixed(kind === 'usp' ? 0 : 2);
    if (kind === 'usp') {
      const modes = figure.querySelectorAll('path[stroke="#426872"]');
      curve.setAttribute('d', modes[k-1].getAttribute('d'));
      return;
    }
    const points = [];
    if (kind === 'control') {
      let x = 1, v = 0;
      for (let i = 0; i <= 80; i++) {
        points.push([10+5*i,112-90*x]);
        v = .99*v - .06*x - k*v;
        x += v;
      }
    } else {
      figure.querySelectorAll('#steps circle').forEach((dot, i) => {
        const x = 245 - 180*(1-k)**i, y = 112 - 27*(1-4*k)**i;
        points.push([x,y]);
        dot.setAttribute('cx', x);
        dot.setAttribute('cy', y);
      });
    }
    curve.setAttribute('d','M'+points.map(([x,y]) => x+' '+y).join(' L'));
  }
  slider.oninput = redraw;
  redraw();
  slider.parentElement.hidden = false;
}
