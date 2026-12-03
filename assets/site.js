(function () {
  var chips = Array.prototype.slice.call(document.querySelectorAll('[data-filter]'));
  var cards = Array.prototype.slice.call(document.querySelectorAll('[data-cat]'));

  var activeFilter = 'all';
  var refreshTimer;

  function apply() {
    window.clearTimeout(refreshTimer);
    var now = Date.now();
    var next = Infinity;
    cards.forEach(function (card) {
      var dates = card.querySelectorAll('[data-event-slot]');
      var open = dates.length === 0;
      var shownDate = false;
      Array.prototype.forEach.call(dates, function (slot) {
        var time = slot.querySelector('time');
        var start = time ? Date.parse(time.getAttribute('datetime')) : NaN;
        var future = Number.isFinite(start) && start > now;
        slot.hidden = !future;
        var lineBreak = slot.querySelector('br');
        if (lineBreak) lineBreak.hidden = !shownDate;
        if (future) {
          open = shownDate = true;
          next = Math.min(next, start);
        }
      });
      var categories = (card.getAttribute('data-cat') || '').split(/\s+/);
      card.hidden = !open || (activeFilter !== 'all' && categories.indexOf(activeFilter) === -1);
    });
    if (Number.isFinite(next)) refreshTimer = window.setTimeout(apply, Math.min(next - now, 86400000));
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      chips.forEach(function (other) {
        other.setAttribute('aria-pressed', String(other === chip));
      });
      activeFilter = chip.getAttribute('data-filter');
      apply();
    });
  });
  apply();
  window.addEventListener('pageshow', apply);
  document.addEventListener('visibilitychange', apply);

  var trigger = document.getElementById('josda-trigger');
  var panel = document.getElementById('josda-panel');
  var close = document.getElementById('josda-close');

  if (trigger && panel && close) {
    function setOpen(open) {
      panel.hidden = !open;
      trigger.setAttribute('aria-expanded', String(open));
      if (open) {
        close.focus();
      } else {
        trigger.focus();
      }
    }

    trigger.addEventListener('click', function () {
      setOpen(panel.hidden);
    });

    close.addEventListener('click', function () {
      setOpen(false);
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && !panel.hidden) {
        setOpen(false);
      }
    });

    document.addEventListener('click', function (event) {
      if (!panel.hidden && !panel.contains(event.target) && !trigger.contains(event.target)) {
        panel.hidden = true;
        trigger.setAttribute('aria-expanded', 'false');
      }
    });
  }
})();
