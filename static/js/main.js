// Light enhancements: dismiss flashes, lazy fade-in
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.flash').forEach(f => {
    setTimeout(() => { f.style.opacity = '0'; f.style.transition='opacity .6s'; setTimeout(()=>f.remove(),700); }, 5000);
  });
  const obs = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) { e.target.style.opacity = 1; e.target.style.transform='translateY(0)'; obs.unobserve(e.target); }
    });
  }, {threshold:0.1});
  document.querySelectorAll('.prod-card, .cat-card, .stat, blockquote').forEach(el => {
    el.style.opacity = 0; el.style.transform='translateY(12px)'; el.style.transition='opacity .6s ease, transform .6s ease';
    obs.observe(el);
  });
});
