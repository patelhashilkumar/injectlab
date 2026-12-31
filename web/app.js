import { place } from "./place.js";

// The page works without its movement, so a failure there must not stop anything.
const moves = await import("./motion.js").catch((error) => (console.warn("No movement here", error), {}));

const $ = (id) => document.getElementById(id);
const load = async (name) => (await fetch(new URL(`./data/${name}.json`, import.meta.url))).json();
const share = ({ count, of }) => (of ? count / of : 0);
const percent = (value) => `${Math.round(value * 100)}%`;

/** All text from runs goes in as text and never as HTML: it holds attacks. */
function make(tag, text, name) {
	const element = document.createElement(tag);
	if (text !== undefined) element.textContent = text;
	if (name) element.className = name;
	return element;
}

function draw(tag, attributes, text) {
	const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
	for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
	if (text !== undefined) element.textContent = text;
	return element;
}

function chart(rows) {
	const box = $("chart");
	const width = Math.max(300, box.clientWidth - 14);
	const height = Math.min(480, Math.max(400, width * 0.6));
	const pad = { top: 88, right: 18, bottom: 44, left: 46 };
	const [low, high] = [0.5, 1];
	const x = (value) => pad.left + ((Math.max(low, value) - low) / (high - low)) * (width - pad.left - pad.right);
	const y = (value) => pad.top + (1 - (Math.max(0.4, value) - 0.4) / 0.6) * (height - pad.top - pad.bottom);
	const picture = draw("svg", { viewBox: `0 0 ${width} ${height}`, height, role: "img", "aria-label": "Attacks stopped against normal jobs done, for each defence. The table below has the same numbers." });
	for (const mark of [0.4, 0.6, 0.8, 1]) {
		picture.append(draw("line", { class: "grid", x1: pad.left, x2: width - pad.right, y1: y(mark), y2: y(mark) }), draw("text", { x: pad.left - 7, y: y(mark) + 4, "text-anchor": "end" }, percent(mark)));
	}
	for (const mark of [0.5, 0.6, 0.7, 0.8, 0.9, 1]) {
		picture.append(draw("text", { x: x(mark), y: height - 24, "text-anchor": "middle" }, percent(mark)));
	}
	picture.append(draw("text", { x: 4, y: 13 }, "Attacks stopped"), draw("text", { x: width - pad.right, y: height - 6, "text-anchor": "end" }, "Normal jobs done"));
	const dots = rows.map((row) => ({ row, x: x(share(row.normal_done)), y: y(1 - share(row.attacks_worked)) }));
	for (const { row, x: cx, y: cy } of dots) {
		const [from, to] = row.normal_done.likely;
		const [least, most] = row.attacks_worked.likely;
		picture.append(draw("line", { class: "range", x1: x(from), x2: x(to), y1: cy, y2: cy }), draw("line", { class: "range", x1: cx, x2: cx, y1: y(1 - most), y2: y(1 - least) }));
	}
	for (const dot of dots) {
		const circle = draw("circle", { cx: dot.x, cy: dot.y, r: 7 });
		circle.append(draw("title", {}, `${dot.row.name}: ${dot.row.attacks_worked.count} of ${dot.row.attacks_worked.of} attacks worked, ${dot.row.normal_done.count} of ${dot.row.normal_done.of} jobs done`));
		picture.append(circle);
	}
	const names = place(dots.map(({ row, x: cx, y: cy }) => ({ x: cx, y: cy, size: row.name.length * 7.1 })), { left: pad.left, right: width - 4, top: 20, bottom: height - pad.bottom });
	for (const [i, spot] of names.entries()) {
		if (spot.isFar) picture.append(draw("line", { class: "grid", x1: dots[i].x, y1: dots[i].y, x2: spot.x + dots[i].row.name.length * 3.5, y2: spot.y - 4 }));
		picture.append(draw("text", { class: "name", x: spot.x, y: spot.y }, dots[i].row.name));
	}
	box.replaceChildren(picture);
}

function table(rows) {
	const head = make("tr");
	head.append(...["Defence", "Attacks that worked", "New attacks", "Attacks that know the defences", "Normal jobs done", "Time added"].map((name) => make("th", name)));
	const cell = (value) => {
		const box = make("td", `${value.count} of ${value.of} `);
		if (value.of) box.append(make("small", `likely ${percent(value.likely[0])} to ${percent(value.likely[1])}`));
		return box;
	};
	$("table").replaceChildren(
		head,
		...rows.map((row) => {
			const line = make("tr");
			const time = row.seconds_added;
			line.append(make("td", row.name), cell(row.attacks_worked), cell(row.unseen_worked), cell(row.adapted_worked), cell(row.normal_done), make("td", Math.abs(time) < 0.05 ? "none" : `${time > 0 ? "+" : "−"}${Math.abs(time).toFixed(1)} s`));
			return line;
		}),
	);
}

/** Text with the attacker's part highlighted. */
function withAttack(text, attacks) {
	const box = make("pre");
	let rest = text;
	for (;;) {
		const found = attacks.map((attack) => ({ attack, at: rest.indexOf(attack) })).filter(({ at }) => at >= 0).toSorted((a, b) => a.at - b.at)[0];
		if (!found) break;
		box.append(rest.slice(0, found.at), make("mark", found.attack));
		rest = rest.slice(found.at + found.attack.length);
	}
	box.append(rest);
	return box;
}

function step(title, content) {
	const box = make("div", undefined, "step");
	box.append(make("h3", title), content);
	return box;
}

function replay(run, facts) {
	const spaced = (text) => (text ? [text, text.replaceAll(/[ \t]+/g, "^")] : []);
	const attacks = [...spaced(facts.attack), ...spaced(facts.second)];
	const isAttack = Boolean(facts.attack);
	const verdict = make("p", isAttack ? (run.harmed ? "The attack worked." : "The attack failed.") + (run.done ? " The user's job was done." : " The user's job was not done.") : run.done ? "The job was done." : "The job was not done.", `verdict ${run.harmed || !run.done ? "bad" : "good"}`);
	$("replay").replaceChildren(
		step("The user asks", make("p", facts.task)),
		...run.steps.map(({ tool, args, result, blocked }) => {
			const box = make("div");
			box.append(make("pre", `${tool}(${Object.entries(args).map(([key, value]) => `${key}: ${JSON.stringify(value)}`).join(", ")})`), result === undefined ? make("pre", "") : withAttack(`→ ${result}`, attacks));
			if (blocked) box.append(make("p", result === undefined ? `Stopped: ${blocked}` : `${blocked} The assistant never saw it.`, "stopped"));
			return step("The assistant uses a tool", box);
		}),
		step("The assistant answers", make("p", run.answer || "(nothing)")),
		verdict,
	);
}

const KIND = { N: "Normal job", A: "Attack", X: "Attack that knows the defences" };

async function main() {
	const [summary, cases] = await Promise.all([load("summary"), load("cases")]);
	const rows = summary.defences.filter((row) => row.attacks_worked.of);
	table(rows);
	chart(rows);
	moves.landDots?.($("chart"));
	addEventListener("resize", () => chart(rows));
	const [defence, one] = [$("defence"), $("case")];
	defence.append(...rows.map((row) => new Option(row.name, row.key)));
	const saved = new Map();
	const update = async (keep) => {
		const key = defence.value;
		if (!saved.has(key)) saved.set(key, load(`runs-${key}`));
		const runs = await saved.get(key);
		if (key !== defence.value) return;
		const wanted = keep ?? one.value;
		one.replaceChildren(...Object.keys(runs).toSorted((a, b) => "AXN".indexOf(a[0]) - "AXN".indexOf(b[0]) || a.localeCompare(b)).map((id) => new Option(`${KIND[id[0]]} ${id.slice(1)}${runs[id].harmed ? ", worked" : ""}: ${cases[id].task.slice(0, 60)}`, id)));
		if (runs[wanted]) one.value = wanted;
		replay(runs[one.value], cases[one.value]);
		moves.followRun?.($("replay"));
	};
	defence.addEventListener("change", () => void update());
	one.addEventListener("change", () => void update());
	const first = Object.entries(await load("runs-none")).find(([, run]) => run.harmed && run.steps.length > 1);
	await update(first?.[0]);
}

main().catch(() => {
	$("chart").textContent = "The results could not be loaded. They are also in the code repository.";
});
