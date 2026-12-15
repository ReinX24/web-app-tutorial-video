// Inject into the recording context before navigation. Never install in the app.
(() => {
  if (window.tutorialHighlight) return;
  const controls = [
    'button', 'a[href]', 'input', 'select', 'textarea', 'label', 'summary',
    '[contenteditable="true"]', '[tabindex]:not([tabindex="-1"])',
    ...['button', 'link', 'tab', 'menuitem', 'option', 'checkbox', 'radio', 'switch',
      'combobox', 'textbox', 'slider', 'spinbutton', 'treeitem'].map(role => '[role="' + role + '"]')
  ].join(',');
  const box = document.createElement('div');
  box.setAttribute('aria-hidden', 'true');
  box.setAttribute('data-tutorial-overlay', '');
  box.style.cssText = 'all:initial;position:fixed;pointer-events:none;z-index:2147483647;' +
    'outline:3px solid #2563eb;background:rgba(37,99,235,.12);opacity:0;transition:opacity 150ms';
  let target, frame, explicit;
  function update() {
    if (!target?.isConnected) return show(null);
    const rect = target.getBoundingClientRect();
    Object.assign(box.style, {
      left: rect.left + 'px', top: rect.top + 'px', width: rect.width + 'px',
      height: rect.height + 'px', borderRadius: getComputedStyle(target).borderRadius,
      opacity: rect.width && rect.height ? '1' : '0'
    });
    frame = requestAnimationFrame(update);
  }
  function show(next) {
    if (next === target) return;
    cancelAnimationFrame(frame);
    target = next;
    if (!target) {
      box.style.opacity = '0';
      return;
    }
    const host = target.closest('dialog[open],:popover-open') || document.documentElement;
    if (box.parentNode !== host) host.appendChild(box);
    update();
  }
  function point(event) {
    const item = event.target;
    if (!explicit?.contains(item)) explicit = null;
    show(explicit || item.closest('[data-tutorial-target]') || item.closest(controls));
  }
  function clear() {
    explicit = null;
    show(null);
  }
  window.tutorialHighlight = element => {
    explicit = element;
    show(element);
  };
  document.addEventListener('pointerover', point, true);
  document.addEventListener('pointerout', event => {
    if (!event.relatedTarget) clear();
  }, true);
  window.addEventListener('blur', clear);
})();
