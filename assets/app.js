// 카테고리 필터 — 외부 라이브러리 없이 몇 줄로 동작합니다.
(function () {
  var grid = document.getElementById('grid');
  if (!grid) return;
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  var cards = Array.prototype.slice.call(grid.querySelectorAll('.card'));
  var empty = document.getElementById('empty');

  function apply(filter) {
    var shown = 0;
    cards.forEach(function (card) {
      var hit = filter === 'all' || card.getAttribute('data-category') === filter;
      card.hidden = !hit;
      if (hit) shown++;
    });
    if (empty) empty.hidden = shown !== 0;
    chips.forEach(function (c) {
      var on = c.getAttribute('data-filter') === filter;
      c.classList.toggle('on', on);
      c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    try {
      var url = new URL(window.location.href);
      if (filter === 'all') url.searchParams.delete('c');
      else url.searchParams.set('c', filter);
      history.replaceState(null, '', url.toString());
    } catch (e) {}
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      apply(chip.getAttribute('data-filter'));
    });
  });

  // ?c=coin 처럼 주소로 들어오면 그 카테고리로 시작
  try {
    var preset = new URL(window.location.href).searchParams.get('c');
    if (preset && chips.some(function (c) { return c.getAttribute('data-filter') === preset; })) {
      apply(preset);
    }
  } catch (e) {}
})();
