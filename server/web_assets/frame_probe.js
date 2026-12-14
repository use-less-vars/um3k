/* frame_probe.js - client-side frame timing for the server-rendered 3D view.
 *
 * Every pushed frame arrives in the browser as a fresh blob: URL assigned to
 * the background <img> behind the vtk canvas (trame-vtk, vtkCanvasView
 * setBackgroundImage). A src attribute change on such an <img> is therefore
 * exactly one delivered frame, and performance.now() at that moment is when
 * the frame ARRIVED. This probe measures arrival-to-arrival gaps, which is the
 * half of the pipeline the server-side timing log cannot see: it says when the
 * server pushed, not when the picture changed.
 *
 * It observes nothing but img src attributes, sends nothing anywhere and keeps
 * no state outside window.__emfitFrames. Read it in the browser console:
 *     __emfitFrames.summary()
 */
(function () {
  "use strict";
  try {
    if (window.__emfitFrames) return;
    var gaps = [];
    var last = 0;
    var count = 0;
    var started = 0;
    var REPORT_EVERY = 200;

    function pct(sorted, p) {
      if (!sorted.length) return 0;
      var i = Math.min(sorted.length - 1, Math.floor(sorted.length * p));
      return sorted[i];
    }

    function summary() {
      var s = gaps.slice().sort(function (a, b) { return a - b; });
      var n = s.length;
      if (!n) return "frames=" + count + " gaps=0";
      var sum = 0;
      for (var i = 0; i < n; i++) sum += s[i];
      var stalled = 0;
      for (var j = 0; j < n; j++) if (s[j] > 200) stalled++;
      return "frames=" + count +
        " gaps=" + n +
        " mean=" + (sum / n).toFixed(1) +
        " median=" + pct(s, 0.5).toFixed(1) +
        " p95=" + pct(s, 0.95).toFixed(1) +
        " min=" + s[0].toFixed(1) +
        " max=" + s[n - 1].toFixed(1) +
        " over200ms=" + stalled +
        " elapsed_s=" + ((performance.now() - started) / 1000).toFixed(1);
    }

    window.__emfitFrames = {
      summary: summary,
      dump: function () { return gaps.slice(); },
      reset: function () { gaps = []; count = 0; last = 0; started = performance.now(); }
    };

    function onFrame() {
      var t = performance.now();
      if (!last) { started = t; last = t; count = 1; return; }
      gaps.push(t - last);
      last = t;
      count++;
      if (count % REPORT_EVERY === 0) console.log("[frame probe] " + summary());
    }

    var obs = new MutationObserver(function (records) {
      for (var i = 0; i < records.length; i++) {
        var r = records[i];
        if (r.type !== "attributes" || r.attributeName !== "src") continue;
        var el = r.target;
        if (!el || el.tagName !== "IMG") continue;
        if ((el.getAttribute("src") || "").indexOf("blob:") !== 0) continue;
        onFrame();
      }
    });
    obs.observe(document.documentElement, {
      attributes: true, attributeFilter: ["src"], subtree: true
    });
    console.log("[frame probe] armed; in the console type __emfitFrames.summary()");
  } catch (e) {
    console.warn("[frame probe] not armed: " + e);
  }
})();
