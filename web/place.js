/** Finds a place for each name near its dot, so that names do not cover each other or other dots. */
const LINE = 16;

export function place(dots, edge) {
	const taken = dots.map(({ x, y }) => ({ left: x - 9, right: x + 9, top: y - 9, bottom: y + 9 }));
	const hits = (a) => taken.some((b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom);
	return dots.map(({ x, y, size }) => {
		const tries = [];
		const sides = y < edge.top + 90 ? [-1, 1] : [1, -1]; // dots at the top put their names above
		for (let away = 0; away < 14; away += 1) {
			for (const side of sides) {
				const down = side * away * LINE - 6;
				tries.push({ x: x + 13, y: y + down, isFar: away > 1 }, { x: x - 13 - size, y: y + down, isFar: away > 1 });
				// On a narrow screen a long name fits on neither side, so it slides inward, above or below its dot.
				if (away > 0) tries.push({ x: Math.max(edge.left, Math.min(x - size / 2, edge.right - size)), y: y + down, isFar: away > 1 });
			}
		}
		const fit = tries.find((spot) => {
			const box = { left: spot.x, right: spot.x + size, top: spot.y - 12, bottom: spot.y + 4 };
			return box.left >= edge.left && box.right <= edge.right && box.top >= edge.top && box.bottom <= edge.bottom && !hits(box);
		});
		const spot = fit ?? tries[0];
		taken.push({ left: spot.x, right: spot.x + size, top: spot.y - 12, bottom: spot.y + 4 });
		return spot;
	});
}
