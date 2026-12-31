/* 파크골프링크 (ParkGolfLink) — Phase 1 전역 뒤로가기 도우미
   - sessionStorage 기반의 단순 뒤로가기 스택
   - history.scrollRestoration = 'manual' 로 브라우저 스크롤 복원을 끄고 직접 복원
   - 스택이 비어 있으면 버튼의 data-parent(부모/홈 경로)로 이동 */
(function () {
  'use strict';

  var STACK_KEY = 'pg_back_stack_v1';
  var RESTORE_KEY = 'pg_back_restore_v1';
  var MAX_STACK = 40;

  if ('scrollRestoration' in history) {
    history.scrollRestoration = 'manual';
  }

  function normalize(url) {
    return String(url || '').split('#')[0];
  }

  function here() {
    return location.pathname + location.search;
  }

  function readStack() {
    try {
      var raw = sessionStorage.getItem(STACK_KEY);
      var parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch (err) {
      return [];
    }
  }

  function writeStack(stack) {
    try {
      sessionStorage.setItem(STACK_KEY, JSON.stringify(stack.slice(-MAX_STACK)));
    } catch (err) {
      /* 저장소를 쓸 수 없으면 뒤로가기 스택 없이 동작한다 */
    }
  }

  function readRestore() {
    try {
      var raw = sessionStorage.getItem(RESTORE_KEY);
      sessionStorage.removeItem(RESTORE_KEY);
      var parsed = raw ? JSON.parse(raw) : null;
      return parsed && typeof parsed === 'object' ? parsed : null;
    } catch (err) {
      return null;
    }
  }

  function saveRestore(entry) {
    try {
      sessionStorage.setItem(RESTORE_KEY, JSON.stringify(entry));
    } catch (err) {
      /* noop */
    }
  }

  var current = here();
  var stack = readStack();
  var restore = readRestore();

  if (restore && normalize(restore.url) === normalize(current)) {
    /* 뒤로가기 버튼으로 돌아온 경우: 직접 스크롤 위치 복원 */
    window.addEventListener('load', function () {
      window.scrollTo(0, Number(restore.y) || 0);
    });
  } else {
    /* 새로 들어온 페이지: 같은 URL이 스택 맨 위에 있으면 교체, 아니면 추가 */
    while (stack.length && normalize(stack[stack.length - 1].url) === normalize(current)) {
      stack.pop();
    }
    stack.push({ url: current, y: 0, title: document.title });
    writeStack(stack);
  }

  /* 현재 페이지 스크롤 위치를 스택 맨 위 항목에 기록 */
  var scrollTimer = null;
  window.addEventListener('scroll', function () {
    if (scrollTimer) return;
    scrollTimer = window.setTimeout(function () {
      scrollTimer = null;
      var s = readStack();
      if (s.length && normalize(s[s.length - 1].url) === normalize(current)) {
        s[s.length - 1].y = window.scrollY || window.pageYOffset || 0;
        writeStack(s);
      }
    }, 120);
  }, { passive: true });

  document.addEventListener('click', function (ev) {
    var target = ev.target;
    if (!target || !target.closest) return;
    var btn = target.closest('[data-back]');
    if (!btn) return;

    ev.preventDefault();
    var s = readStack();
    if (s.length && normalize(s[s.length - 1].url) === normalize(current)) {
      s.pop();
    }
    if (s.length) {
      var prev = s.pop();
      writeStack(s);
      saveRestore(prev);
      location.href = prev.url;
    } else {
      location.href = btn.getAttribute('data-parent') || '/';
    }
  });
})();
