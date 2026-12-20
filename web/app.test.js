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

// Officer console & verifier pure tests
const sample = [
  { district: "east godavari", pincode: "533101", product: "milk", status: "ALERT", unsafe: 4, total: 5, z: 3.8 },
  { district: "pune", pincode: "411001", product: "honey", status: "WATCH", unsafe: 2, total: 4, z: 1.9 },
];
assert.deepStrictEqual(app.kpis(sample), { alerts: 1, watches: 1, unsafe: 6 });
assert.strictEqual(app.filterRows(sample, { product: "milk" }).length, 1);
assert.strictEqual(app.filterRows(sample, { status: "WATCH" }).length, 1);
assert.strictEqual(app.filterRows(sample, { query: "5331" })[0].pincode, "533101");
assert.ok(app.validHash("a".repeat(64)));
assert.ok(!app.validHash("not-a-hash"));
assert.ok(app.zBadge(3.84).includes("+3.8"));
assert.deepStrictEqual(app.productBreakdown(sample), [{ product: "milk", unsafe: 4 }, { product: "honey", unsafe: 2 }]);

console.log("web: all tests passed");
