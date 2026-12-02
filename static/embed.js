(function () {
  var s = document.currentScript;
  var origin = new URL(s.src).origin;
  var f = document.createElement('iframe');
  f.src = origin + '/';
  f.title = 'Mercy AI chat assistant';
  f.allow = 'clipboard-write';
  var base = 'position:fixed;right:10px;bottom:10px;border:0;z-index:999999;background:transparent;color-scheme:normal;';
  var closed = base + 'width:260px;height:130px;';
  var opened = base + 'width:min(390px,100vw - 20px);height:min(700px,100vh - 20px);';
  f.style.cssText = closed;
  window.addEventListener('message', function (e) {
    if (e.origin !== origin || !e.data || e.data.type !== 'calvary-chat') return;
    f.style.cssText = e.data.open ? opened : closed;
  });
  function add(){document.body.appendChild(f)}
  if (document.body) add(); else document.addEventListener('DOMContentLoaded', add);
})();
