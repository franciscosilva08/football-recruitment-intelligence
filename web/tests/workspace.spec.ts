import { expect, test } from "@playwright/test";

const screenshot = "../dashboards/screenshots/v1.2/";
test("manual recruitment, comparison, weighting, simulation and reports", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Candidate rankings" }),
  ).toBeVisible();
  await expect(page.locator(".summary-grid")).toContainText("27");
  await expect(page.locator("tbody tr").first()).toContainText("Fabián");
  await expect(page.locator("tbody tr").first()).toContainText("69.61");
  await page.screenshot({
    path: screenshot + "01-recruitment.png",
    fullPage: true,
  });

  await page.getByRole("button", { name: "Compare ↗" }).first().click();
  await expect(
    page
      .getByRole("heading", { name: "Player comparison", exact: true })
      .first(),
  ).toBeVisible();
  await expect(page.locator(".comparison-banner")).toContainText("69.61");
  await page.getByRole("button", { name: "Search players" }).nth(1).click();
  await page.getByLabel("Comparison player search").fill("Fornals");
  await page.getByRole("button", { name: /Pablo Fornals/ }).click();
  await expect(page.locator(".comparison-banner")).toContainText("63.04");
  await page.screenshot({
    path: screenshot + "02-comparison.png",
    fullPage: true,
  });

  await page.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page.getByLabel("Candidate minimum minutes").fill("1500");
  await page.getByRole("button", { name: "Apply criteria" }).click();
  await expect(page.locator(".summary-grid")).toContainText("1,500");
  await page.getByLabel("Interception tags /90 weight").fill("40");
  await page.getByRole("button", { name: "Apply weights" }).click();
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await page.getByRole("button", { name: "Strategy simulation" }).click();
  await expect(
    page.getByRole("heading", { name: "Scenario comparison" }),
  ).toBeVisible();
  await expect(page.locator(".simulation")).toContainText("Entered shortlist");
  await expect(page.locator(".simulation")).toContainText(
    "Largest distance change",
  );
  await page.screenshot({
    path: screenshot + "03-simulation.png",
    fullPage: true,
  });

  await page.getByRole("button", { name: "Scouting reports" }).click();
  await expect(page.locator(".report-preview")).toContainText("Custom");
  const pdf = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download PDF" }).click();
  expect((await pdf).suggestedFilename()).toBe("scouting-report.pdf");
  const csv = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download CSV" }).click();
  expect((await csv).suggestedFilename()).toBe("scouting-report.csv");
  await page.screenshot({
    path: screenshot + "04-reports.png",
    fullPage: true,
  });
});

test("provider configuration, scripted turn and provider failure preserve manual mode", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByLabel("Operating mode").selectOption("mock");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Scripted mock demonstration",
  );
  await page.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page.getByRole("button", { name: /Find midfielders under 23/ }).click();
  await expect(page.locator(".assistant-thread")).toContainText("Fabián");
  await expect(page.locator(".proposal")).toBeVisible();
  await expect(page.locator(".summary-grid")).toContainText("16–23");
  await page.getByRole("button", { name: "Apply proposal" }).click();
  await expect(page.locator(".summary-grid")).toContainText("16–22");
  await page
    .getByRole("button", { name: /Double defensive contribution/ })
    .click();
  await expect(page.locator(".assistant-thread")).toContainText(
    "Normalized weights",
  );
  await expect(page.locator(".proposal")).toContainText("Ranking comparison");
  await page.getByRole("button", { name: "Expand", exact: true }).click();
  await page.screenshot({
    path: screenshot + "08-proposal-preview.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Reject proposal" }).click();
  await expect(page.locator(".proposal")).toHaveCount(0);
  await expect(page.locator(".assistant-thread")).toContainText(
    "Proposal rejected",
  );
  await page.screenshot({
    path: screenshot + "09-proposal-rejected.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Collapse", exact: true }).click();
  await page
    .getByRole("button", { name: /Double defensive contribution/ })
    .click();
  await page.getByRole("button", { name: "Apply proposal" }).click();
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await page.screenshot({
    path: screenshot + "10-proposal-applied.png",
    fullPage: true,
  });
  await page.screenshot({
    path: screenshot + "05-assistant-mock.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByLabel("Operating mode").selectOption("ollama");
  await page.getByLabel("Model identifier").fill("nonexistent-fixture-model");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText("Unavailable");
  await page.getByLabel("Assistant message").fill("Increase minutes");
  await page.getByRole("button", { name: "Send request ↑" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await page.getByLabel("Operating mode").selectOption("standard");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Deterministic analytics available",
  );
  await page.screenshot({
    path: screenshot + "06-settings.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page.getByLabel("Candidate minimum minutes").fill("1600");
  await page.getByRole("button", { name: "Apply criteria" }).click();
  await expect(page.locator(".summary-grid")).toContainText("1,600");
  await page.getByRole("button", { name: "↶ Undo" }).click();
  await expect(page.locator(".summary-grid")).toContainText("900");
});
