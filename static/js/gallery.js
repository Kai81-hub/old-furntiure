document.addEventListener('DOMContentLoaded', () => {
  const main = document.getElementById('galleryMain');
  document.querySelectorAll('.gallery-thumb').forEach(t => {
    t.addEventListener('click', () => { if (main) main.src = t.dataset.src || t.src; });
  });
});
