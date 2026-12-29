import { expect, test } from "@playwright/test";

test("real local model capability and analytical weighting", async ({
  page,
}) => {
  test.skip(
    process.env.FRI_TEST_OLLAMA !== "true",
    "Optional real local model acceptance; no paid API usage",
  );
  test.setTimeout(180000);
  await page.goto("/");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByLabel("Operating mode").selectOption("ollama");
  await page.getByLabel("Model identifier").fill("qwen3:4b-instruct");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Tool capability advertised",
  );
  await page.getByRole("button", { name: "Run local capability test" }).click();
  await expect(page.locator(".settings")).toContainText(
    "structured output capability check passed",
    { timeout: 120000 },
  );
  await page.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page
    .getByRole("button", { name: /Double defensive contribution/ })
    .click();
  await expect(page.locator(".proposal")).toBeVisible({ timeout: 120000 });
  await expect(page.locator(".proposal")).toContainText("23.1%");
  await page.getByRole("button", { name: "Apply proposal" }).click();
  await expect(page.locator(".summary-grid")).toContainText("Custom", {
    timeout: 120000,
  });
  await expect(page.locator(".assistant-thread")).toContainText("23.1%");
  await expect(page.locator(".evidence")).toContainText(
    "simulate_recruitment_strategy",
  );
  await page.screenshot({
    path: "../dashboards/screenshots/v1.2/07-assistant-ollama.png",
    fullPage: true,
  });
});
