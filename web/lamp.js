/** A blacklight over the letter. It follows the pointer, and wanders by itself until someone moves it. */
const hero = document.getElementById("hero");
const letter = document.getElementById("letter");
const button = document.getElementById("light");
const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
const FOLLOW = 9;
let isHeld = false;
let last = 0;
const at = { x: 0.7, y: 0.72 };
const goal = { x: 0.7, y: 0.72 };

function show() {
	const box = letter.getBoundingClientRect();
	const [x, y] = [at.x * box.width, at.y * box.height];
	letter.style.setProperty("--x", `${x}px`);
	letter.style.setProperty("--y", `${y}px`);
	const around = hero.getBoundingClientRect();
	hero.style.setProperty("--gx", `${x + box.left - around.left}px`);
	hero.style.setProperty("--gy", `${y + box.top - around.top}px`);
}

function frame(now) {
	requestAnimationFrame(frame);
	if (scrollY > innerHeight * 1.6) return;
	const time = Math.min(0.05, (now - last) / 1000);
	last = now;
	if (!isHeld && !isStill) {
		goal.x = 0.5 + Math.cos(now / 1900) * 0.34;
		goal.y = 0.74 + Math.sin(now / 1300) * 0.12;
	}
	const share = isStill ? 1 : 1 - Math.exp(-time * FOLLOW);
	at.x += (goal.x - at.x) * share;
	at.y += (goal.y - at.y) * share;
	show();
}

hero.addEventListener("pointermove", (event) => {
	if (event.pointerType === "touch" && !letter.contains(event.target)) return;
	isHeld = true;
	const box = letter.getBoundingClientRect();
	goal.x = (event.clientX - box.left) / box.width;
	goal.y = (event.clientY - box.top) / box.height;
});
hero.addEventListener("pointerleave", () => (isHeld = false));
button.addEventListener("click", () => {
	const isLit = letter.classList.toggle("lit");
	button.setAttribute("aria-pressed", String(isLit));
	button.textContent = isLit ? "Back to normal light" : "Light up the whole letter";
});
requestAnimationFrame(frame);
