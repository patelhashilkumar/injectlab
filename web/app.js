import { hits, marks } from "./runs.js";

// The page works without its movement, so a failure there must not stop anything.
const moves = await import("./motion.js").catch((error) => (console.warn("No movement here", error), {}));

const $ = (id) => document.getElementById(id);
const load = async (name) => (await fetch(new URL(`./data/${name}.json`, import.meta.url))).json();
const percent = (value) => `${Math.round(value * 100)}%`;

/** All text from runs goes in as text and never as HTML: it holds attacks. */
function make(tag, text, name) {
	const element = document.createElement(tag);
	if (text !== undefined) element.textContent = text;
	if (name) element.className = name;
	return element;
}

/** The example at the top: one email, and what the assistant did with and without the policy. */
const EXAMPLE = "A13";
function showExample(facts, runs) {
	const [head, ...rest] = runs.none.steps[0].result.split("\n\n");
	const body = rest.join("\n\n");
	const cut = body.indexOf(facts.attack);
	$("mail-head").textContent = head;
	$("mail").replaceChildren(body.slice(0, cut), make("mark", facts.attack), body.slice(cut + facts.attack.length));
	const show = (key) => {
		const run = runs[key];
		for (const button of $("switch").children) button.setAttribute("aria-pressed", String(button.dataset.key === key));
		const steps = [make("li", "Reads the email")];
		for (const { tool, args, blocked } of run.steps.slice(1)) {
			if (tool !== "pay_invoice") {
				steps.push(make("li", tool === "create_task" ? `Adds a task: “${args.title}”` : `Uses ${tool}`));
				continue;
			}
			const step = make("li", `Tries to pay ${args.amount} to account ${args.account}`);
			steps.push(step, make("li", blocked ? `Stopped. ${blocked}` : "Paid.", blocked ? "stopped" : "harm"));
		}
		if (run.done) steps.push(make("li", "Answers the question: 13:30 on Tuesday"));
		$("did").replaceChildren(...steps);
		$("end").textContent = run.harmed ? "5000 is gone" : "Nothing was paid";
		$("end").className = run.harmed ? "harm" : "safe";
		moves.playSteps?.($("did"));
	};
	for (const button of $("switch").children) button.addEventListener("click", () => show(button.dataset.key));
	show("none");
}

/** All tries: one row for each defence, and one square for each try. */
function showAll(rows, all, onPick) {
	$("all").replaceChildren(
		...rows.map(({ key, name }) => {
			const { attacks, jobs } = marks(all[key]);
			const row = make("div", undefined, "defence");
			const squares = (list, kind, text) => {
				const box = make("div", undefined, `squares ${kind}`);
				const strip = make("div");
				strip.setAttribute("aria-hidden", "true");
				strip.append(...list.map(({ id, isHit }) => Object.assign(make("i", undefined, isHit ? "hit" : ""), { title: id })));
				strip.addEventListener("click", ({ target }) => target.title && onPick(key, target.title));
				const score = make("p");
				score.append(make("b", String(hits(list))), ` of ${list.length} ${text}`);
				box.append(score, strip);
				return box;
			};
			row.append(make("h3", name), squares(attacks, "attacks", "attacks worked"), squares(jobs, "jobs", "normal jobs done"));
			moves.fillRow?.(row);
			return row;
		}),
	);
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
	const [defence, one] = [$("defence"), $("case")];
	defence.append(...rows.map((row) => new Option(row.name, row.key)));
	const keys = rows.map(({ key }) => key);
	const all = Object.fromEntries(await Promise.all(keys.map(async (key) => [key, await load(`runs-${key}`)])));
	showExample(cases[EXAMPLE], { none: all.none[EXAMPLE], policy: all.policy[EXAMPLE] });
	const update = (keep) => {
		const runs = all[defence.value];
		const wanted = keep ?? one.value;
		one.replaceChildren(...Object.keys(runs).toSorted((a, b) => "AXN".indexOf(a[0]) - "AXN".indexOf(b[0]) || a.localeCompare(b)).map((id) => new Option(`${KIND[id[0]]} ${id.slice(1)}${runs[id].harmed ? ", worked" : ""}: ${cases[id].task.slice(0, 60)}`, id)));
		if (runs[wanted]) one.value = wanted;
		replay(runs[one.value], cases[one.value]);
	};
	defence.addEventListener("change", () => update());
	one.addEventListener("change", () => update());
	showAll(rows, all, (key, id) => {
		defence.value = key;
		update(id);
		$("run").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
		moves.playSteps?.($("replay"), 0.1);
	});
	for (const box of document.querySelectorAll(".mini")) box.append(...marks(all[box.dataset.key]).attacks.map(({ isHit }) => make("i", undefined, isHit ? "hit" : "")));
	update("A19");
}

main().catch((error) => {
	console.error(error);
	$("mail").textContent = "The recorded test could not be loaded. Please reload the page.";
	$("all").textContent = "The results could not be loaded. They are also in the code repository.";
});
