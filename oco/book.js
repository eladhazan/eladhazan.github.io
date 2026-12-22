(() => {
  const cover = document.getElementById('jacket');
  function backup() { cover.hidden = true; }
  cover.addEventListener('error', backup);
  if (cover.complete && !cover.naturalWidth) backup();

  const contents = document.getElementById('contents');
  const chapters = Array.from(contents.querySelectorAll('details'));
  const expand = document.getElementById('expand');
  const everyOpen = () => chapters.every(c => c.open);
  function announce() {
    expand.textContent = everyOpen() ? 'Collapse all' : 'Expand all';
  }
  chapters.forEach(chapter => chapter.addEventListener('toggle', announce));
  expand.addEventListener('click', () => {
    const open = !everyOpen();
    chapters.forEach(c => { c.open = open; });
    announce();
  });
  expand.hidden = false;
  function openLinkedChapter() {
    const target = chapters.find(c => '#' + c.id === location.hash);
    if (!target) return;
    target.open = true;
    target.scrollIntoView({ block: 'start' });
  }
  window.addEventListener('hashchange', openLinkedChapter);
  openLinkedChapter();
  announce();

  const figures = Array.from(document.querySelectorAll('#gallery figure'));
  const count = document.getElementById('position');
  let current = 0;
  function show(index) {
    current = (index + figures.length) % figures.length;
    figures.forEach((fig, i) => { fig.hidden = current !== i; });
    count.textContent = (current + 1) + ' / ' + figures.length;
  }
  show(0);
  document.querySelector('.controls').hidden = false;
  document.getElementById('next').onclick = () => show(current + 1);
  document.getElementById('previous').onclick = () => show(current - 1);
  for (const a of document.querySelectorAll('#gallery a')) {
    a.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      if (a.hash === location.hash) openLinkedChapter();
    });
  }

  for (const block of document.querySelectorAll('#cite .citation')) {
    const copy = block.querySelector('button');
    const message = block.querySelector('[role="status"]');
    const citation = block.querySelector('code');
    if (navigator.clipboard) copy.hidden = false;
    let reset;
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(citation.textContent);
        copy.textContent = 'Copied ✓';
        message.textContent = 'BibTeX copied';
      } catch {
        const range = document.createRange();
        range.selectNodeContents(citation);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        copy.textContent = 'Selected · copy manually';
        message.textContent = 'The citation is selected. Use the copy command.';
      }
      clearTimeout(reset);
      reset = setTimeout(() => { copy.textContent = 'Copy BibTeX'; message.textContent = ''; }, 3000);
    });
  }
})();
