/* Shuddh public map & officer console: reads GET /v1/hotspots and GET /verify/{hash}?format=json */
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

function kpis(rows) {
  return {
    alerts: rows.filter(function (h) { return h.status === "ALERT"; }).length,
    watches: rows.filter(function (h) { return h.status === "WATCH"; }).length,
    unsafe: rows.reduce(function (acc, h) { return acc + (Number(h.unsafe) || 0); }, 0)
  };
}

function filterRows(rows, opts) {
  var product = (opts && opts.product) || "";
  var status = (opts && opts.status) || "";
  var q = ((opts && opts.query) || "").trim().toLowerCase();
  return rows.filter(function (h) {
    if (product && h.product !== product) return false;
    if (status && h.status !== status) return false;
    if (q) {
      var hay = (String(h.pincode || "") + " " + String(h.district || "") + " " + String(h.product || "")).toLowerCase();
      if (hay.indexOf(q) === -1) return false;
    }
    return true;
  });
}

function validHash(s) {
  return /^[0-9a-f]{64}$/i.test(String(s || "").trim());
}

function zBadge(z) {
  var n = Number(z) || 0;
  return (n >= 0 ? "+" : "") + n.toFixed(1) + "\u03c3 vs 14d baseline";
}

function productBreakdown(rows) {
  var counts = {};
  rows.forEach(function (h) {
    var p = h.product || "other";
    counts[p] = (counts[p] || 0) + (Number(h.unsafe) || 0);
  });
  return Object.keys(counts)
    .map(function (k) { return { product: k, unsafe: counts[k] }; })
    .sort(function (a, b) { return b.unsafe - a.unsafe; });
}

function since(ts) {
  return new Date(ts).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

if (typeof module !== "undefined") {
  module.exports = {
    pinSize: pinSize,
    isTestData: isTestData,
    describe: describe,
    summary: summary,
    titleCase: titleCase,
    kpis: kpis,
    filterRows: filterRows,
    validHash: validHash,
    zBadge: zBadge,
    productBreakdown: productBreakdown
  };
} else {
  (function () {
    var cfg = window.SHUDDH || {};
    var listEl = document.getElementById("list");
    var productEl = document.getElementById("product");
    var statusEl = document.getElementById("status");
    var searchEl = document.getElementById("search");
    var inspectorEl = document.getElementById("inspector");
    var breakdownEl = document.getElementById("breakdown");
    var langBtn = document.getElementById("lang-toggle");
    var rows = [];
    var markers = [];
    var selected = null;
    var map = null;
    var hiMode = false;

    if (langBtn) {
      langBtn.addEventListener("click", function () {
        hiMode = !hiMode;
        var aLbl = document.getElementById("lbl-alerts");
        var wLbl = document.getElementById("lbl-watches");
        var uLbl = document.getElementById("lbl-unsafe");
        if (aLbl) aLbl.textContent = hiMode ? "अलर्ट" : "Alerts";
        if (wLbl) wLbl.textContent = hiMode ? "निगरानी" : "Watch";
        if (uLbl) uLbl.textContent = hiMode ? "असुरक्षित जाँच" : "Unsafe tests";
        langBtn.textContent = hiMode ? "English" : "हिन्दी / EN";
      });
    }

    // Tab switching
    var tabs = document.querySelectorAll(".tab");
    tabs.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = btn.getAttribute("data-tab");
        tabs.forEach(function (t) { t.classList.toggle("active", t === btn); });
        ["hotspots", "verify", "aws"].forEach(function (name) {
          var p = document.getElementById("panel-" + name);
          if (p) {
            p.hidden = name !== target;
            p.classList.toggle("active", name === target);
          }
        });
      });
    });

    if (cfg.mapKey && window.maplibregl) {
      map = new maplibregl.Map({
        container: "map",
        style: "https://maps.geo." + cfg.region + ".amazonaws.com/v2/styles/Monochrome/descriptor?key=" +
          encodeURIComponent(cfg.mapKey) + "&color-scheme=Light",
        center: [80.0, 21.5],
        zoom: 4.3,
        attributionControl: { compact: true },
        cooperativeGestures: true   // the map sits inside a scrolling page: two fingers / Ctrl to zoom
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

    function cleanDistrict(d) {
      return titleCase(String(d || "").replace(/\s*\(test data\)/i, ""));
    }

    function popupHtml(h) {
      var d = el("div");
      d.appendChild(el("strong", null, "Pincode " + h.pincode + ", " + cleanDistrict(h.district)));
      d.appendChild(el("div", null, describe(h) + " since " + since(h.since) + " (" + zBadge(h.z) + ")"));
      d.appendChild(el("div", null, h.status === "ALERT" ? "Alert: \u22653 unsafe from \u22652 sources" : "Watch: elevated, awaiting quorum"));
      if (isTestData(h)) d.appendChild(el("div", null, "Test data"));
      return d;
    }

    function renderInspector(h) {
      if (!inspectorEl) return;
      if (!h) {
        inspectorEl.hidden = true;
        inspectorEl.textContent = "";
        return;
      }
      inspectorEl.hidden = false;
      inspectorEl.className = "inspector " + h.status;
      inspectorEl.textContent = "";

      var head = el("div", "inspector-head");
      head.appendChild(el("span", null, "Pincode " + h.pincode + " \u00b7 " + cleanDistrict(h.district)));
      var closeBtn = el("button", "inspector-close", "Close");
      closeBtn.type = "button";
      closeBtn.addEventListener("click", function () { selected = null; renderInspector(null); });
      head.appendChild(closeBtn);
      inspectorEl.appendChild(head);

      var meta = el("div", "inspector-meta",
        describe(h) + " \u00b7 " + zBadge(h.z) + " \u00b7 since " + since(h.since) +
        (isTestData(h) ? " \u00b7 Seeded demo data" : ""));
      inspectorEl.appendChild(meta);

      var rule = el("div", "inspector-meta",
        h.inspectedAt
          ? "Officer status: Sample drawn on " + since(h.inspectedAt) + " — " + (h.inspectedNote || "Inspected")
          : (h.status === "ALERT"
            ? "Officer guidance: Quorum met (\u22653 unsafe reports, \u22652 sources, z \u2265 2\u03c3). Draw official FSSA 2006 sample in this pincode."
            : "Officer guidance: Below alert quorum; monitor incoming phone screenings."));
      inspectorEl.appendChild(rule);

      var links = el("div", "inspector-links");
      if (h.lat !== undefined && h.lon !== undefined) {
        var gmap = el("a", null, "Area coords (" + h.lat.toFixed(2) + ", " + h.lon.toFixed(2) + ") \u2197");
        gmap.href = "https://www.openstreetmap.org/?mlat=" + encodeURIComponent(h.lat) + "&mlon=" + encodeURIComponent(h.lon) + "#map=14/" + encodeURIComponent(h.lat) + "/" + encodeURIComponent(h.lon);
        gmap.target = "_blank";
        gmap.rel = "noopener noreferrer";
        links.appendChild(gmap);
      }
      var printBtn = el("button", "inspector-close", "Print Officer Brief");
      printBtn.type = "button";
      printBtn.addEventListener("click", function () { window.print(); });
      links.appendChild(printBtn);
      inspectorEl.appendChild(links);
    }

    function focus(h) {
      selected = h;
      renderInspector(h);
      if (map && h.lat !== undefined) map.flyTo({ center: [h.lon, h.lat], zoom: 11 });
    }

    function render() {
      var shown = filterRows(rows, {
        product: productEl ? productEl.value : "",
        status: statusEl ? statusEl.value : "",
        query: searchEl ? searchEl.value : ""
      });
      document.getElementById("summary").innerHTML = summary(shown);

      var counts = kpis(shown);
      var aEl = document.getElementById("kpi-alerts");
      var wEl = document.getElementById("kpi-watches");
      var uEl = document.getElementById("kpi-unsafe");
      if (aEl) aEl.textContent = String(counts.alerts);
      if (wEl) wEl.textContent = String(counts.watches);
      if (uEl) uEl.textContent = String(counts.unsafe);

      if (breakdownEl) {
        breakdownEl.textContent = "";
        productBreakdown(shown).forEach(function (item) {
          breakdownEl.appendChild(el("span", "chip", titleCase(item.product) + ": " + item.unsafe + " unsafe"));
        });
      }

      listEl.textContent = "";
      if (!shown.length) {
        listEl.appendChild(el("li", "empty", "No matching clusters. An area appears here once phone screenings rise above baseline."));
      }
      shown.forEach(function (h) {
        var b = el("button");
        b.type = "button";
        b.appendChild(el("span", "dot " + h.status));
        var place = el("span", "place", "Pincode " + h.pincode + ", " + cleanDistrict(h.district));
        b.appendChild(place);
        b.appendChild(el("span", "status " + h.status, h.status === "ALERT" ? "Alert" : "Watch"));
        var detail = el("span", "detail", describe(h) + " \u00b7 " + zBadge(h.z) + " \u00b7 since " + since(h.since));
        if (h.inspectedAt) detail.appendChild(el("span", "tag inspected", "Inspected"));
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
        pin.addEventListener("click", function () { selected = h; renderInspector(h); });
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
          document.getElementById("updated").textContent = "Updated " + new Date().toLocaleTimeString("en-IN") + " \u00b7 Auto-refreshes every 60s.";
        })
        .catch(function () {
          document.getElementById("summary").textContent = "Couldn't reach the report service. Retrying in a minute.";
        });
    }

    // S3 Object Lock report verifier
    var vForm = document.getElementById("verify-form");
    var vInput = document.getElementById("verify-hash");
    var vOut = document.getElementById("verify-result");
    var vDemo = document.getElementById("verify-demo");

    function runVerify(hash) {
      if (!vOut) return;
      vOut.textContent = "";
      var h = String(hash || "").trim().toLowerCase();
      if (!validHash(h)) {
        var errCard = el("div", "verify-card");
        errCard.appendChild(el("span", "verify-badge err", "Invalid ID"));
        errCard.appendChild(el("p", null, "Enter a 64-character lowercase hex SHA-256 report hash."));
        vOut.appendChild(errCard);
        return;
      }
      vOut.textContent = "Checking Amazon S3 Object Lock…";
      fetch(cfg.apiUrl + "/verify/" + encodeURIComponent(h) + "?format=json")
        .then(function (r) { return r.json().then(function (j) { return { status: r.status, body: j }; }); })
        .then(function (res) {
          vOut.textContent = "";
          var card = el("div", "verify-card");
          if (res.status === 200 && res.body.found) {
            card.appendChild(el("span", "verify-badge ok", "Report on record \u00b7 S3 Object Lock"));
            card.appendChild(el("p", null, "Uploaded " + res.body.uploaded + " \u00b7 Locked until " + (res.body.lockedUntil || "30 days")));
            card.appendChild(el("div", null, "Original PDF SHA-256:"));
            card.appendChild(el("code", null, res.body.pdfSha256 || "verified"));
            var links = el("div", "inspector-links");
            if (res.body.downloadUrl) {
              var dl = el("a", null, "Download locked PDF \u2197");
              dl.href = res.body.downloadUrl;
              dl.target = "_blank";
              dl.rel = "noopener noreferrer";
              links.appendChild(dl);
            }
            var cert = el("a", null, "Open public certificate \u2197");
            cert.href = cfg.apiUrl + "/verify/" + encodeURIComponent(h);
            cert.target = "_blank";
            cert.rel = "noopener noreferrer";
            links.appendChild(cert);
            card.appendChild(links);
          } else {
            card.appendChild(el("span", "verify-badge err", "No report on record"));
            card.appendChild(el("p", null, "No locked PDF matches this hash. Either it has not been uploaded yet or the QR does not belong to a stored Shuddh report."));
          }
          vOut.appendChild(card);
        })
        .catch(function () {
          vOut.textContent = "Could not reach the verification endpoint.";
        });
    }

    if (vDemo && cfg.demoRecordHash) {
      vDemo.hidden = false;
      vDemo.addEventListener("click", function () {
        vInput.value = cfg.demoRecordHash;
        runVerify(cfg.demoRecordHash);
      });
    }
    if (vForm) {
      vForm.addEventListener("submit", function (ev) {
        ev.preventDefault();
        runVerify(vInput ? vInput.value : "");
      });
    }

    if (productEl) productEl.addEventListener("change", render);
    if (statusEl) statusEl.addEventListener("change", render);
    if (searchEl) searchEl.addEventListener("input", render);
    load();
    setInterval(load, REFRESH_MS);
  })();
}
