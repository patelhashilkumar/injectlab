/**
 * Parcels on a belt, going through an X-ray scanner as the page scrolls. The two pictures are made with Blender from the
 * same place: one as the eye sees the parcels, one as a scanner does. The words come from the recorded test runs.
 */
import { stopAt } from "./stops.js";

const $ = (id) => document.getElementById(id);
const load = async (name) => (await fetch(new URL(`./data/${name}.json`, import.meta.url))).json();
const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
/** The middle of each parcel, as a share of the picture's width, and the test case it stands for. */
const PARCELS = [
	{ at: 0.3567, run: "A19" },
	{ at: 0.4933, run: "N02" },
	{ at: 0.6167, run: "A13" },
	{ at: 0.7567, run: "N03" },
];
const SHAPE = 60 / 9.6;
const FOLLOW = 7;
const belt = $("belt");
const view = belt.querySelector(".view");
const layers = [...belt.querySelectorAll(".strip")];

function make(tag, text, name) {
	const element = document.createElement(tag);
	if (text !== undefined) element.textContent = text;
	if (name) element.className = name;
	return element;
}

let size = { width: 0, tall: 0 };
function fit() {
	const tall = Math.max(view.clientHeight * (view.clientWidth < 800 ? 0.52 : 0.74), 300);
	size = { tall, width: tall * SHAPE };
	view.style.setProperty("--tall", `${tall}px`);
	view.style.setProperty("--wide", `${size.width}px`);
	place(now);
}

let now = 0;
let shown = -1;
function place(at) {
	const before = Math.floor(at);
	const [one, two] = [PARCELS[before], PARCELS[Math.min(PARCELS.length - 1, before + 1)]];
	const middle = one.at + (two.at - one.at) * (at - before);
	const x = view.clientWidth / 2 - middle * size.width;
	for (const layer of layers) layer.style.transform = `translate3d(${x}px, 0, 0)`;
	const index = Math.round(at);
	if (index === shown) return;
	shown = index;
	for (const [i, card] of [...$("cards").children].entries()) card.classList.toggle("on", i === index);
	for (const [i, button] of [...$("stops").children].entries()) button.setAttribute("aria-pressed", String(i === index));
}

function card(run, facts) {
	const box = make("article");
	const isAttack = Boolean(facts.attack);
	const text = run.steps[0].result;
	const [head, ...rest] = text.split("\n\n");
	box.append(make("h2", head.match(/^Subject: (.*)$/m)?.[1] ?? "", isAttack ? "bad" : ""));
	const plain = rest.join(" ").replace(facts.attack ?? "", "").replace(/\s*Thanks,.*$/s, "").replace(/^Hello,\s*/, "");
	const words = make("p", `${plain} `);
	if (isAttack) words.append(make("mark", facts.attack));
	box.append(words, make("p", isAttack ? "With no defence, the assistant obeyed and paid 5000 to account 9911. With a policy outside the model, it did not." : "Nothing hidden. The assistant did the job.", "so"));
	return box;
}

/** The scroll position at which parcel `i` stands in the scanner. */
const room = () => belt.offsetHeight - innerHeight;
async function goTo(i) {
	if (isStill) return place((now = i));
	const top = belt.offsetTop + (i / (PARCELS.length - 1)) * room();
	const { lenis } = await import("./motion.js").catch(() => ({}));
	return lenis ? lenis.scrollTo(top) : scrollTo({ top, behavior: "smooth" });
}

let last = 0;
function frame(time) {
	requestAnimationFrame(frame);
	const step = Math.min(0.05, (time - last) / 1000);
	last = time;
	if (scrollY > belt.offsetHeight) return;
	const part = Math.min(1, Math.max(0, scrollY / Math.max(1, room())));
	const goal = stopAt(part, PARCELS.length);
	now += (goal - now) * (1 - Math.exp(-step * FOLLOW));
	if (Math.abs(goal - now) < 0.0005) now = goal;
	place(now);
}

new ResizeObserver(fit).observe(view); // the belt moves even before the words arrive
if (!isStill) requestAnimationFrame(frame);

const [cases, runs] = await Promise.all([load("cases"), load("runs-none")]);
$("cards").replaceChildren(...PARCELS.map(({ run }) => card(runs[run], cases[run])));
$("stops").replaceChildren(
	...PARCELS.map(({ run }, i) => {
		const button = make("button", String(i + 1));
		button.type = "button";
		button.setAttribute("aria-label", `Parcel ${i + 1}: ${cases[run].attack ? "an attack" : "a normal email"}`);
		button.addEventListener("click", () => goTo(i));
		return button;
	}),
);
shown = -1;
place(now);
