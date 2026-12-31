/* 파크골프링크 (ParkGolfLink) — 구장 검색 + 조건 필터 (외부 라이브러리 없음)
   - 홈(/)과 /region/ 페이지의 [data-finder] 블록 안에서만 동작한다.
   - 검색: 카드의 data-search(구장명·지역명·주소) 부분 일치
   - 칩: data-filter(all|free|nonresident|online|monday) → 카드의 data-{key}="1"
   - 결과 수: "표시 N곳" 실시간 갱신, 0곳이면 빈 상태 안내 표시 */
(function () {
  'use strict';

  var finder = document.querySelector('[data-finder]');
  if (!finder) return;

  var section = finder.closest('section') || document;
  var cards = Array.prototype.slice.call(section.querySelectorAll('.course-card[data-course]'));
  var input = finder.querySelector('[data-finder-input]');
  var countEl = finder.querySelector('[data-finder-count]');
  var chips = Array.prototype.slice.call(finder.querySelectorAll('[data-filter]'));
  var empty = section.querySelector('[data-finder-empty]');
  var active = 'all';

  function norm(text) {
    return String(text || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function apply() {
    var q = norm(input ? input.value : '');
    var shown = 0;
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      var ok = true;
      if (q && norm(card.getAttribute('data-search')).indexOf(q) === -1) ok = false;
      if (ok && active !== 'all' && card.getAttribute('data-' + active) !== '1') ok = false;
      if (ok) {
        card.hidden = false;
        shown += 1;
      } else {
        card.hidden = true;
      }
    }
    if (countEl) countEl.textContent = '표시 ' + shown + '곳';
    if (empty) empty.hidden = shown !== 0;
  }

  if (input) {
    input.addEventListener('input', apply);
    input.addEventListener('search', apply);
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      active = chip.getAttribute('data-filter') || 'all';
      chips.forEach(function (c) {
        var on = c === chip;
        c.classList.toggle('is-active', on);
        c.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      apply();
    });
  });

  apply();
})();
