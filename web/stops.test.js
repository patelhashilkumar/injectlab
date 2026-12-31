import assert from "node:assert/strict";
import { test } from "node:test";
import { stopAt } from "./stops.js";

test("the belt starts at the first parcel and ends at the last", () => {
	assert.equal(stopAt(0, 5), 0);
	assert.equal(stopAt(1, 5), 4);
});

test("it stands still at each parcel", () => {
	for (const parcel of [1, 2, 3]) {
		for (const near of [-0.06, 0, 0.06]) assert.equal(stopAt((parcel + near) / 4, 5), parcel);
	}
});

test("it never moves backwards", () => {
	let last = 0;
	for (let i = 0; i <= 400; i += 1) {
		const now = stopAt(i / 400, 5);
		assert.ok(now >= last);
		last = now;
	}
});
