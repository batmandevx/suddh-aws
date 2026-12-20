/* Shuddh public map: reads GET /v1/hotspots (no key needed) and draws it on an Amazon Location map. */
"use strict";

var REFRESH_MS = 60000;

function pinSize(unsafe) {
  return Math.round(Math.min(44, 14 + 6 * Math.sqrt(Math.max(1, unsafe))));
}

function isTestData(h) {
  return /\(test data\)/i.test(h.district);
}

function titleCase(s) {
  return s.replace(/\b\w/g, function (c) { return c.toUpperCase(); });
}

function describe(h) {
  return h.unsafe + " of " + h.total + " " + h.product + " tests unsafe";
}

function summary(rows) {
  var alerts = rows.filter(function (h) { return h.status === "ALERT"; }).length;
  if (!rows.length) return "No unsafe clusters reported in the last 3 days.";
  if (!alerts) return rows.length + (rows.length === 1 ? " area to watch" : " areas to watch") + ", none on alert.";
  return "<strong>" + alerts + (alerts === 1 ? " area" : " areas") + " on alert</strong>, " +
    (rows.length - alerts) + " more to watch.";
}

function since(ts) {
  return new Date(ts).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

if (typeof module !== "undefined") {
  module.exports = { pinSize: pinSize, isTestData: isTestData, describe: describe, summary: summary, titleCase: titleCase };
} else {
  (function () {
    var cfg = window.SHUDDH || {};
    var listEl = document.getElementById("list");
    var productEl = document.getElementById("product");
    var rows = [];
    var markers = [];
    var map = null;

    if (cfg.mapKey && window.maplibregl) {
      map = new maplibregl.Map({
        container: "map",
        style: "https://maps.geo." + cfg.region + ".amazonaws.com/v2/styles/Monochrome/descriptor?key=" +
          encodeURIComponent(cfg.mapKey) + "&color-scheme=Light",
        center: [80.0, 21.5],
        zoom: 4.2,
        attributionControl: { compact: true }
      });
      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    } else {
      var note = document.createElement("p");
      note.className = "nomap";
      note.textContent = "The map is not configured, so hotspots are shown as a list only.";
      document.body.appendChild(note);
    }

    function el(tag, cls, text) {
      var e = document.createElement(tag);
      if (cls) e.className = cls;
      if (text !== undefined) e.textContent = text;
      return e;
    }

    function popupHtml(h) {
      var d = el("div");
      d.appendChild(el("strong", null, "Pincode " + h.pincode + ", " + titleCase(h.district)));
      d.appendChild(el("div", null, describe(h) + " since " + since(h.since)));
      d.appendChild(el("div", null, h.status === "ALERT" ? "Alert: well above this area's usual rate" : "Watch: unusual, not yet confirmed"));
      if (isTestData(h)) d.appendChild(el("div", null, "Test data"));
      return d;
    }

    function focus(h) {
      if (map && h.lat !== undefined) map.flyTo({ center: [h.lon, h.lat], zoom: 11 });
    }

    function render() {
      var p = productEl.value;
      var shown = rows.filter(function (h) { return !p || h.product === p; });
      document.getElementById("summary").innerHTML = summary(shown);

      listEl.textContent = "";
      if (!shown.length) {
        listEl.appendChild(el("li", "empty", "Nothing to show. When three or more people's tests fail in the same pincode, it appears here."));
      }
      shown.forEach(function (h) {
        var b = el("button");
        b.type = "button";
        b.appendChild(el("span", "dot " + h.status));
        var place = el("span", "place", "Pincode " + h.pincode + ", " + titleCase(h.district.replace(/\s*\(test data\)/i, "")));
        b.appendChild(place);
        b.appendChild(el("span", "status " + h.status, h.status === "ALERT" ? "Alert" : "Watch"));
        var detail = el("span", "detail", describe(h) + " since " + since(h.since));
        if (isTestData(h)) detail.appendChild(el("span", "tag", "Test data"));
        b.appendChild(detail);
        b.addEventListener("click", function () { focus(h); });
        var li = el("li");
        li.appendChild(b);
        listEl.appendChild(li);
      });

      markers.forEach(function (m) { m.remove(); });
      markers = [];
      if (!map) return;
      shown.filter(function (h) { return h.lat !== undefined; }).forEach(function (h) {
        var pin = el("button", "pin " + h.status);
        var s = pinSize(h.unsafe) + "px";
        pin.style.width = s;
        pin.style.height = s;
        pin.setAttribute("aria-label", (h.status === "ALERT" ? "Alert: " : "Watch: ") + describe(h) + ", pincode " + h.pincode);
        markers.push(new maplibregl.Marker({ element: pin })
          .setLngLat([h.lon, h.lat])
          .setPopup(new maplibregl.Popup({ offset: 14 }).setDOMContent(popupHtml(h)))
          .addTo(map));
      });
    }

    function load() {
      fetch(cfg.apiUrl + "/v1/hotspots")
        .then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.json();
        })
        .then(function (data) {
          rows = data;
          render();
          document.getElementById("updated").textContent = "Updated " + new Date().toLocaleTimeString("en-IN") + ". Refreshes every minute.";
        })
        .catch(function () {
          document.getElementById("summary").textContent = "Couldn't reach the report service. Retrying in a minute.";
        });
    }

    productEl.addEventListener("change", render);
    load();
    setInterval(load, REFRESH_MS);
  })();
}
