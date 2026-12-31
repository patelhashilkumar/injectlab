import assert from "node:assert/strict";
import { test } from "node:test";
import { place } from "./place.js";

test("names never cover each other, even for dots in the same place", () => {
	const dots = Array.from({ length: 7 }, (_, i) => ({ x: 200 + (i % 2), y: 60, size: 90 }));
	const boxes = place(dots, { left: 40, right: 340, top: 20, bottom: 400 }).map(({ x, y }) => ({ left: x, right: x + 90, top: y - 12, bottom: y + 4 }));
	for (const [i, a] of boxes.entries()) {
		assert.ok(a.left >= 40 && a.right <= 340);
		for (const b of boxes.slice(i + 1)) {
			assert.ok(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
		}
	}
});

test("long names fit on a phone", () => {
	const dots = [[242, 80], [251, 80], [259, 80], [202, 101], [284, 112]].map(([x, y]) => ({ x, y, size: 217 }));
	for (const { x } of place(dots, { left: 46, right: 320, top: 20, bottom: 370 })) {
		assert.ok(x >= 46 && x + 217 <= 320);
	}
});
