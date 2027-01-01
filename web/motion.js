/** The movement of the page. Small and quick: nothing waits for it, and nothing is hidden when it cannot load. */
import { animate, inView, Lenis, stagger } from "./vendor/motion.js";

const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
const OUT = [0.22, 1, 0.36, 1];

export const lenis = isStill ? undefined : new Lenis({ autoRaf: true, anchors: true, allowNestedScroll: true, lerp: 0.17 });

/** The steps of a run come one after another, as they did in the test. */
export const playSteps = (box, gap = 0.28) => !isStill && animate([...box.children], { opacity: [0, 1], y: [14, 0] }, { duration: 0.4, ease: OUT, delay: stagger(gap) });

/** A row of squares fills from left to right when it is seen. */
export function fillRow(row) {
	if (isStill) return;
	const squares = [...row.querySelectorAll(".hit")];
	if (!squares.length) return;
	animate(squares, { scale: 0 }, { duration: 0 });
	inView(row, () => void animate(squares, { scale: 1 }, { type: "spring", bounce: 0.4, duration: 0.5, delay: stagger(0.012) }), { amount: 0.6 });
}

if (!isStill) {
	for (const block of document.querySelectorAll("[data-rise]")) {
		if (block.getBoundingClientRect().top < innerHeight) continue;
		const parts = [...block.children];
		animate(parts, { opacity: 0 }, { duration: 0 });
		inView(block, () => void animate(parts, { opacity: [0, 1], y: [22, 0] }, { duration: 0.7, ease: OUT, delay: stagger(0.07) }), { margin: "0px 0px -12% 0px" });
	}
}
