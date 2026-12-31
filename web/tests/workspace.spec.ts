import { expect, test } from "@playwright/test";

test("manual custom weights, strategy comparison, reports and undo", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Load Dani Parejo demonstration" })
    .click();
  await page.getByLabel("Candidate minimum minutes").fill("1500");
  await page.getByRole("button", { name: "Apply criteria" }).click();
  await expect(page.locator(".summary-grid")).toContainText("1,500");
  await page.getByLabel("Interception-tagged actions weight").fill("40");
  await page.getByRole("button", { name: "Preview priorities" }).click();
  await expect(
    page.getByRole("region", { name: "Priority preview" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Apply weights" }).click();
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await page
    .getByRole("button", { name: "Strategy simulation", exact: true })
    .click();
  await expect(page.locator(".simulation")).toContainText(
    "Largest distance change",
  );
  await page
    .getByRole("button", { name: "Scouting reports", exact: true })
    .click();
  await expect(page.locator(".report-preview")).toContainText("Custom");
  const csv = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download CSV" }).click();
  expect((await csv).suggestedFilename()).toBe("scouting-report.csv");
  await page.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(page.locator(".summary-grid")).toContainText("Original V1.0");
});
