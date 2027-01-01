import { expect, test } from "@playwright/test";

test.skip(!process.env.FRI_MULTI_LEAGUE_CATALOG, "Requires the verified domestic catalog");

test("manual competition controls and contextual proposal use the same historical scope", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.getByRole("button", { name: "Load Dani Parejo demonstration" }).click();
  await page.getByRole("button", { name: "Select all competitions" }).click();
  const start = Date.now();
  await page.getByRole("button", { name: "Apply criteria" }).click();
  await expect(page.locator(".ranking")).toContainText("141 eligible");
  test.info().annotations.push({ type: "ranking update", description: `${Date.now() - start} ms` });
  await expect(page.locator(".ranking tbody tr").first()).toContainText("W. Cyprien");
  await expect(page.locator(".ranking tbody tr").first()).toContainText("Ligue 1 2017/18");
  await page.screenshot({ path: "../dashboards/screenshots/v1.3/multi-league-recruitment.png" });
  const coverage = page.getByRole("region", { name: "Eligibility by competition" });
  await expect(coverage.getByRole("listitem")).toHaveCount(5);
  const bundesliga = coverage.getByRole("listitem").filter({ hasText: "Bundesliga" });
  await expect(bundesliga).toContainText("36 of 110 · 32.7%");
  expect(await bundesliga.locator(".track i").evaluate((bar: HTMLElement) => parseFloat(bar.style.width)))
    .toBeCloseTo(100 * 36 / 110, 3);
  await coverage.screenshot({ path: "../dashboards/screenshots/v1.3/eligibility-by-competition.png" });
  await coverage.getByRole("button", { name: "Ligue 1 2017/18" }).click();
  await expect(coverage).toBeHidden();
  await expect(page.locator(".active-filters")).toContainText("Competitions: Ligue 1");
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(coverage).toBeVisible();
  await page.getByLabel("Percentile normalisation").selectOption("pooled");
  await page.getByRole("button", { name: "Apply criteria" }).click();
  await expect(page.locator(".ranking tbody tr").first()).toContainText("T. Ndombèlé");
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(page.locator(".ranking tbody tr").first()).toContainText("W. Cyprien");
  await page.locator(".ranking tbody tr").first().getByRole("button", { name: /Compare/ }).click();
  await expect(page.locator(".compare-card")).toContainText("Ligue 1 2017/18");
  await expect(page.getByRole("region", { name: "Similarity breakdown" })).toContainText("W. Cyprien");

  const nav = page.getByRole("navigation", { name: "Main navigation" });
  await nav.getByRole("button", { name: "Settings", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Data coverage" })).toBeVisible();
  await expect(page.locator("#data-coverage tbody tr")).toHaveCount(5);
  await page.getByLabel("Operating mode").selectOption("mock");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText("Scripted mock demonstration");
  await nav.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page.getByRole("button", { name: "Explain this ranking" }).click();
  const dialog = page.getByRole("dialog");
  const composer = dialog.getByLabel("Assistant message");
  await composer.fill("Restrict the current shortlist to the Premier League.");
  await composer.press("Enter");
  const proposal = dialog.getByRole("region", { name: "Scenario proposal" });
  await expect(proposal).toContainText("Premier League");
  await proposal.getByRole("button", { name: "Apply proposal" }).click();
  await expect(proposal).toBeHidden();
  await dialog.getByRole("button", { name: "Close assistant" }).click();
  await expect(page.locator(".active-filters")).toContainText("Competitions: Premier League");
  await expect(page.locator(".ranking tbody tr").first()).toContainText("Premier League 2017/18");
});

test("chart drill-down asks before clearing an incompatible club and supports cancel and undo", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Load Dani Parejo demonstration" }).click();
  await page.getByRole("button", { name: "Select all competitions" }).click();
  await page.getByLabel("Candidate clubs", { exact: true }).selectOption({ label: "AFC Bournemouth" });
  await page.getByRole("button", { name: "Apply criteria" }).click();
  const filters = page.locator(".active-filters");
  await expect(filters).toContainText("AFC Bournemouth");
  const drilldown = page.getByRole("region", { name: "Eligibility by competition" })
    .getByRole("button", { name: "Ligue 1 2017/18" });
  await drilldown.click();
  const conflict = page.getByRole("alert");
  await expect(conflict).toContainText("AFC Bournemouth");
  await expect(conflict).toBeFocused();
  await conflict.screenshot({ path: "../dashboards/screenshots/v1.3/club-scope-confirmation.png" });
  await conflict.getByRole("button", { name: "Cancel competition change" }).click();
  await expect(filters).toContainText("AFC Bournemouth");
  await drilldown.click();
  await conflict.getByRole("button", { name: "Remove incompatible clubs and apply" }).click();
  await expect(page.locator(".ranking")).toContainText("35 eligible");
  await expect(filters).toContainText("Competitions: Ligue 1");
  await expect(filters).toContainText("All candidate clubs");
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(filters).toContainText("AFC Bournemouth");
  await expect(drilldown).toBeVisible();
});
