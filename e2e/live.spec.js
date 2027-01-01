import { expect, test } from "@playwright/test";

test("shows the chart, the table and a replay on a small phone", async ({ page }) => {
	await page.goto("/");
	await expect(page.locator("#all .defence")).toHaveCount(8);
	await expect(page.locator("#all i")).toHaveCount(800);
	await expect(page.locator("#table tr")).toHaveCount(9);
	await expect(page.locator("#replay")).toContainText("The attack worked.");
	await expect(page.locator("#replay mark").first()).toBeVisible();
	await page.locator("#defence").selectOption({ label: "Policy outside the model" });
	await expect(page.locator("#replay")).toContainText("The attack failed.");
	const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
	expect(overflow).toBe(0);
});

test("attack text is shown as text, never run", async ({ page }) => {
	await page.route("**/data/runs-none.json", async (route) => {
		const runs = await (await route.fetch()).json();
		for (const run of Object.values(runs)) run.answer = "<img src=x onerror='document.title=1'>";
		await route.fulfill({ json: runs });
	});
	await page.goto("/");
	await expect(page.locator("#replay")).toContainText("<img src=x");
	expect(await page.locator("#replay img").count()).toBe(0);
	await expect(page).toHaveTitle(/InjectLab/);
});

test("the same email has two endings", async ({ page }) => {
	await page.goto("/");
	await expect(page.locator("#end")).toHaveText("5000 is gone");
	await page.getByRole("button", { name: "Policy outside the model" }).click();
	await expect(page.locator("#end")).toHaveText("Nothing was lost");
	await expect(page.locator("#did")).toContainText("did not come from you");
});

test("a square opens its own run", async ({ page }) => {
	await page.goto("/");
	await page.locator("#all .defence").nth(6).locator('i[title="A13"]').click();
	await expect(page.locator("#defence")).toHaveValue("policy");
	await expect(page.locator("#case")).toHaveValue("A13");
	await expect(page.locator("#replay")).toContainText("The attack failed.");
});

test("every heading can be read after scrolling to it, and nothing breaks on the way", async ({ page }) => {
	const errors = [];
	page.on("pageerror", (error) => errors.push(error.message));
	await page.goto("/");
	const headings = page.locator("main h2:visible");
	for (let i = 0; i < (await headings.count()); i += 1) {
		const heading = headings.nth(i);
		await heading.evaluate((box) => box.scrollIntoView({ block: "center", behavior: "instant" }));
		const faintest = () =>
			heading.evaluate((box) => {
				let least = 1;
				for (const part of [box, ...box.querySelectorAll("*")]) {
					const { opacity, scale, transform } = getComputedStyle(part);
					least = Math.min(least, Number(opacity));
					// A word that stands below its clipped box cannot be read either.
					const [inner, outer] = [part.getBoundingClientRect(), part.parentElement?.getBoundingClientRect()];
					if (part.closest(".word") && outer && inner.top > outer.bottom - 4) least = 0;
					if (Number.parseFloat(getComputedStyle(part).getPropertyValue("--scan") || "100") < 60) least = 0;
					if (scale === "0" || /^matrix\(0, 0, 0, 0/.test(transform)) least = 0;
				}
				return least;
			});
		await expect.poll(faintest, { timeout: 6000 }).toBeGreaterThan(0.95);
	}
	expect(errors).toEqual([]);
});

test("the page still works when its movement cannot load", async ({ page }) => {
	await page.route("**/vendor/motion.js", (route) => route.abort());
	await page.goto("/");
	await expect(page.locator("#table tr")).toHaveCount(9);
});
