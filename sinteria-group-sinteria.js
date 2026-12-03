(() => {
  'use strict';

  const root = document.documentElement;
  const previousSections = new Map([
    ['#servicios', '/servicios.html'],
    ['#paginas-web', '/pagina-web-personalizada.html'],
    ['#inventarios', '/sistemas-de-inventario.html'],
    ['#sistemas-a-medida', '/sistema-personalizado.html'],
    ['#contacto', '/contacto.html'],
  ]);
  const newLocation = previousSections.get(window.location.hash);
  const isCatalogue = window.location.pathname === '/servicios.html';
  const isOldServiceLink = isCatalogue && Boolean(newLocation) && newLocation !== '/servicios.html' && newLocation !== '/contacto.html';
  if (newLocation && (document.body.classList.contains('page-inicio') || isOldServiceLink)) {
    window.location.replace(newLocation);
    return;
  }

  root.classList.add('enhanced');
  const motionControls = document.querySelectorAll('.motion-control');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

  try {
    root.classList.toggle('motion-off', sessionStorage.getItem('sinteria.motion-paused') === 'true');
  } catch {
    // The animation control also works when the browser blocks session storage.
  }

  const syncMotion = () => {
    const paused = root.classList.contains('motion-off');
    for (const control of motionControls) {
      control.hidden = reducedMotion.matches;
      control.setAttribute('aria-pressed', String(paused));
      control.textContent = paused
        ? control.dataset.resumeLabel || 'Activar animaciones'
        : control.dataset.pauseLabel || 'Pausar animaciones';
    }
  };
  for (const control of motionControls) {
    control.addEventListener('click', () => {
      const paused = root.classList.toggle('motion-off');
      try {
        sessionStorage.setItem('sinteria.motion-paused', String(paused));
      } catch {
        // The preference remains active on the current page.
      }
      syncMotion();
    });
  }
  reducedMotion.addEventListener('change', syncMotion);
  syncMotion();

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    }, { threshold: .08 });
    root.classList.add('motion-ready');
    document.querySelectorAll('.reveal').forEach((element) => observer.observe(element));

    const deviceStage = document.querySelector('.device-stage');
    if (deviceStage) {
      const stageVisibility = new IntersectionObserver(([entry]) => {
        deviceStage.classList.toggle('is-offscreen', !entry.isIntersecting);
      });
      stageVisibility.observe(deviceStage);
    }
  }

  const quoteForm = document.querySelector('[data-system-quote], [data-web-quote]');
  if (quoteForm) {
    const webQuote = quoteForm.hasAttribute('data-web-quote');
    const details = quoteForm.elements.detalle;
    const typeField = quoteForm.elements.tipo;
    quoteForm.hidden = false;
    if (!webQuote) {
      for (const entry of document.querySelectorAll('[data-system-type]')) {
        entry.addEventListener('click', () => {
          typeField.value = entry.dataset.systemType;
        });
      }
    }
    details.addEventListener('input', () => details.setCustomValidity(''));
    quoteForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const description = details.value.trim();
      if (!description) {
        details.setCustomValidity(webQuote ? 'Describe cómo te gustaría que fuera tu página.' : 'Escribe qué te gustaría hacer con tu sistema.');
        details.reportValidity();
        return;
      }
      const type = typeField.value.trim();
      const lines = [webQuote
        ? 'Hola, Sinteria Group. Quisiera cotizar mi página web ideal.'
        : 'Hola, Sinteria Group. Quisiera cotizar un sistema personalizado.'];
      if (type) lines.push(webQuote ? `Negocio o rubro: ${type}` : `Tipo de sistema: ${type}`);
      lines.push('', description);
      const link = new URL('https://wa.me/51932280554');
      link.searchParams.set('text', lines.join('\n'));
      window.location.assign(link.href);
    });
  }

  const dialog = document.querySelector('.policy-dialog');
  const policyTitle = dialog.querySelector('#policy-title');
  const policyText = dialog.querySelector('.policy-text');
  if (typeof dialog.showModal === 'function') {
    for (const link of document.querySelectorAll('[data-policy]')) {
      link.addEventListener('click', (event) => {
        const template = document.getElementById('politica-' + link.dataset.policy);
        event.preventDefault();
        policyTitle.textContent = template.dataset.title;
        policyText.replaceChildren(template.content.cloneNode(true));
        dialog.showModal();
      });
    }
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) dialog.close();
    });
  }
})();
