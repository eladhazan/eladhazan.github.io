'use strict';
const select = s => document.querySelector(s);
const all = s => Array.from(document.querySelectorAll(s));

// Each completed epoch halves the gap bound. Centers are illustrative.
const epochs = select('#epoch');
const balls = all('[data-epoch]');
const centers = balls.map(g => {
  const c = g.querySelector('.center');
  return [c.getAttribute('cx'), c.getAttribute('cy')].join(',');
});
function draw() {
  const n = Number(epochs.value);
  balls.forEach((g,i) => g.setAttribute('class', i < n ? 'past' : i === n ? 'current' : 'future'));
  select('#path').setAttribute('points', centers.slice(0,n+1).join(' '));
  const gap = n ? 'H / ' + 2 ** n : 'H';
  const radius = ['D₁','D₁ / √2','D₁ / 2','D₁ / √8','D₁ / 4','D₁ / √32','D₁ / 8'][n];
  select('#gap').textContent = gap;
  select('#radius').textContent = radius;
  select('.slider output').value = n;
  epochs.setAttribute('aria-valuetext', n + ' completed. Gap bound ' + gap + ', radius ' + radius);
}
select('.slider').hidden = false;
epochs.addEventListener('input',draw);
draw();

const chapters = all('#contents details');
const query = select('#query');
const statusText = select('#status');
const toggle = select('#toggle');
const reset = select('#reset');
const visible = () => chapters.filter(c => !c.hidden);
const norm = s => s.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[‐‑–—_-]/g,' ').replace(/\s+/g,' ').trim();
const names = new Map();
for (const [i,c] of chapters.entries()) {
  const chapter = 'chapter ' + (i+1) + ' ' + c.querySelector('summary span:nth-child(2)').textContent;
  for (const li of c.querySelectorAll('li')) {
    names.set(li,norm([li.textContent,li.dataset.keywords,chapter].join(' ')));
  }
}
let beforeSearch;
function updateToggle() {
  toggle.textContent = visible().every(c => c.open) ? 'Collapse all' : 'Expand all';
}
function filter() {
  const q = norm(query.value);
  const terms = q.split(' ');
  if (q && !beforeSearch) beforeSearch = chapters.map(c => c.open);
  let count = 0;
  chapters.forEach((c,i) => {
    let shown = 0;
    for (const li of c.querySelectorAll('li')) {
      const name = names.get(li);
      li.hidden = !terms.every(term => {
        if (/^\d+(?:\.\d+)?$/.test(term))
          return terms.includes('chapter') ? String(i+1) === term :
            terms.includes('algorithm') ? li.id === 'a'+term :
            li.id.slice(1) === term || String(i+1) === term;
        return name.includes(term);
      });
      if (!li.hidden) shown++;
    }
    c.querySelector('.total').textContent = shown;
    c.hidden = !shown;
    if (q) c.open = !!shown;
    else if (beforeSearch) c.open = beforeSearch[i];
    count += shown;
  });
  if (!q) beforeSearch = null;
  select('#empty').hidden = !!count;
  reset.hidden = !query.value;
  toggle.hidden = !count;
  statusText.textContent = count + (count === 1 ? ' entry' : ' entries') + (q ? ' found' : '');
  updateToggle();
}
select('#tools').hidden = false;
chapters.forEach(c => c.addEventListener('toggle',updateToggle));
toggle.addEventListener('click', () => {
  const open = visible().some(c => !c.open);
  visible().forEach(c => {c.open = open;});
  updateToggle();
});
query.addEventListener('input',filter);
reset.addEventListener('click', () => {query.value = ''; filter(); query.focus();});
filter();

const features = all('.features article');
const options = all('.options a');
function choose(i) {
  features.forEach((a,j) => {
    a.hidden = j !== i;
    if (j === i) options[j].setAttribute('aria-current','true');
    else options[j].removeAttribute('aria-current');
  });
}
function navigate() {
  const target = document.getElementById(location.hash.slice(1));
  if (!target) return;
  if (features.includes(target)) {
    choose(features.indexOf(target));
    select('#highlights').scrollIntoView();
  } else if (target.closest('#contents')) {
    const c = target.closest('details');
    if (c) {
      query.value = '';
      filter();
      c.open = true;
    }
    target.scrollIntoView();
  } else target.scrollIntoView();
}
options.forEach((link,i) => link.addEventListener('click',e => {
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  choose(i);
  if (location.hash !== link.hash) history.pushState(null,'',link.hash);
}));
choose(0);
window.addEventListener('hashchange',navigate);
window.addEventListener('load',navigate);
select('a[href="#epochs"]').addEventListener('click', () => {
  if (location.hash === '#epochs') navigate();
});
const copyButton = select('#copy');
if (navigator.clipboard) {
  copyButton.hidden = false;
  copyButton.addEventListener('click',async () => {
    const code = select('pre code');
    try {
      await navigator.clipboard.writeText(code.textContent);
      copyButton.textContent = 'Copied';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      copyButton.textContent = 'Selected for copying';
    }
    setTimeout(() => {copyButton.textContent = 'Copy commands';},2000);
  });
}
