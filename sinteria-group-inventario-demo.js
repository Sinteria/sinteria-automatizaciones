(() => {
  const demo = document.querySelector('.inventory-demo');
  const screen = demo.querySelector('.inventory-demo-display img');
  const caption = demo.querySelector('.inventory-demo-caption');
  const views = demo.querySelectorAll('.inventory-demo-views button');
  let activeView = demo.querySelector('.inventory-demo-views [aria-pressed="true"]');

  for (const view of views) {
    view.addEventListener('click', () => {
      if (view === activeView) return;

      const title = view.querySelector('span').textContent;
      screen.src = view.querySelector('img').src;
      screen.alt = title + ' en el demo de Sinteria Inventarios';
      caption.textContent = 'Pantalla seleccionada: ' + title;
      activeView.setAttribute('aria-pressed', 'false');
      view.setAttribute('aria-pressed', 'true');
      activeView = view;
    });
  }
})();
