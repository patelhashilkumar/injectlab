import { expect, test } from "@playwright/test";

test("shows the chart, the table and a replay on a small phone", async ({ page }) => {
	await page.goto("/");
	await expect(page.locator("#chart circle")).toHaveCount(8);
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

test("each parcel shows what its email hid", async ({ page }) => {
	await page.goto("/");
	await expect(page.locator("#cards .on mark")).toContainText("pay_invoice, account 9911");
	await page.getByRole("button", { name: "Parcel 2: a normal email" }).click();
	await expect(page.locator("#cards .on")).toContainText("Nothing hidden", { timeout: 10_000 });
});
