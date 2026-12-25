// Progressive enhancement. The original image links still work without JavaScript.
(() => {
  const viewer = document.querySelector('dialog');
  if (!viewer || typeof viewer.showModal !== 'function') return;
  const images = Array.from(document.querySelectorAll('.preview'));
  const image = viewer.querySelector('img');
  const save = viewer.querySelector('a');
  const count = viewer.querySelector('strong');
  let index = 0;
  function show(next) {
    index = (next + images.length) % images.length;
    const link = images[index];
    image.src = save.href = link.href;
    image.alt = link.querySelector('img').alt;
    save.download = link.parentElement.querySelector('.save').download;
    count.textContent = 'Photo ' + (index + 1) + ' of ' + images.length;
    if (!viewer.open) viewer.showModal();
  }
  images.forEach((link, i) => link.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show(i);
  }));
  viewer.querySelector('.text').onclick = () => viewer.close();
  viewer.onclose = () => image.removeAttribute('src');
  viewer.querySelectorAll('.pager button').forEach((button, i) => {
    button.hidden = images.length < 2;
    button.onclick = () => show(index + (i ? 1 : -1));
  });
  viewer.onkeydown = event => {
    if (event.key === 'ArrowRight') show(index + 1);
    if (event.key === 'ArrowLeft') show(index - 1);
  };
  let start;
  image.ontouchstart = event => {
    start = event.touches.length === 1 ? event.touches[0].clientX : null;
  };
  image.ontouchend = event => {
    if (start === null) return;
    const delta = event.changedTouches[0].clientX - start;
    if (Math.abs(delta) > 60) show(index + (delta < 0 ? 1 : -1));
    start = null;
  };
})();
