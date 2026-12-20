// Run: node web/app.test.js
const assert = require("assert");
const app = require("./app.js");

assert.strictEqual(app.pinSize(1), 20);
assert.ok(app.pinSize(1000) <= 44, "pins are capped");
assert.ok(app.isTestData({ district: "Demo District (test data)" }));
assert.ok(!app.isTestData({ district: "east godavari" }));
assert.strictEqual(app.describe({ unsafe: 3, total: 4, product: "milk" }), "3 of 4 milk tests unsafe");
assert.strictEqual(app.summary([]), "No unsafe clusters reported in the last 3 days.");
assert.strictEqual(app.summary([{ status: "WATCH" }]), "1 area to watch, none on alert.");
assert.ok(app.summary([{ status: "ALERT" }, { status: "WATCH" }]).includes("1 area on alert"));
assert.strictEqual(app.titleCase("east godavari"), "East Godavari");
console.log("web: all tests passed");
