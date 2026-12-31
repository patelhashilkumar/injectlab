/** Everything on the page that moves besides the belt. Made with Motion and Lenis (see vendor/LICENSES.txt). */
import { animate, inView, Lenis, scroll, stagger } from "./vendor/motion.js";

const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Smooth scrolling. It uses the browser's own scroll, so links, keys and sticky parts keep working. */
export const lenis = isStill ? undefined : new Lenis({ autoRaf: true, anchors: true, allowNestedScroll: true, lerp: 0.09 });


const OUT = [0.19, 1, 0.22, 1];

/** The dots of the chart land one after another, and their ranges grow out of them. */
export function landDots(box) {
	if (isStill) return;
	const [dots, ranges, names] = ["circle", ".range", "text.name"].map((name) => [...box.querySelectorAll(name)]);
	animate([...dots, ...ranges, ...names], { opacity: 0 }, { duration: 0 });
	inView(box, () => {
		animate(dots, { opacity: 1, r: [0, 7] }, { type: "spring", bounce: 0.6, duration: 0.8, delay: stagger(0.09) });
		animate(ranges, { opacity: [0, 0.22] }, { duration: 0.7, delay: stagger(0.05, { startDelay: 0.5 }) });
		animate(names, { opacity: 1 }, { duration: 0.5, delay: stagger(0.06, { startDelay: 0.7 }) });
	}, { amount: 0.4 });
}

/** The steps of a run light up as they are read. */
let stopSteps = [];
export function followRun(box) {
	if (isStill) return;
	for (const stop of stopSteps) stop();
	stopSteps = [...box.children].map((step) => scroll((part) => step.style.setProperty("--read", part.toFixed(3)), { target: step, offset: ["start 0.95", "start 0.62"] }));
}

if (!isStill) {
	animate("h1", { clipPath: ["inset(-10% 100% -10% -5%)", "inset(-10% -5% -10% -5%)"] }, { duration: 1.5, ease: "easeInOut" });
	animate(".pitch p, .slot", { opacity: [0, 1] }, { duration: 0.8, delay: 0.9 });

	// Each heading goes through the scanner: an outline before the blue line, solid ink behind it.
	for (const title of document.querySelectorAll("main > section > h2")) {
		title.classList.add("scan");
		scroll((part) => title.style.setProperty("--scan", `${(part * 100).toFixed(1)}%`), { target: title, offset: ["start 0.95", "end 0.62"] });
	}
	inView("#table", (table) => void animate(table.querySelectorAll("tr"), { opacity: [0, 1], y: [22, 0] }, { duration: 0.6, ease: OUT, delay: stagger(0.06) }), { amount: 0.2 });
	const notes = document.querySelectorAll(".read li");
	for (const [i, note] of notes.entries()) {
		scroll(animate(note, { x: [i % 2 ? "14%" : "-14%", "0%"], opacity: [0, 1] }, { ease: "easeOut" }), { target: note, offset: ["start end", "start 0.9"] });
	}
}
