import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";
import type { Comparison, State } from "../src/types";

const captures = "test-results/contextual-captures/";
const navigation = (page: Page) =>
  page.getByRole("navigation", { name: "Main navigation" });
const navigate = (page: Page, name: string) =>
  navigation(page).getByRole("button", { name, exact: true }).click();

async function selectProvider(page: Page, provider: "mock" | "openai") {
  await navigate(page, "Settings");
  await page.getByLabel("Operating mode").selectOption(provider);
  if (provider === "openai")
    await page.getByLabel("Model identifier").fill("test-model-id");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    provider === "mock"
      ? "Scripted mock demonstration"
      : "OpenAI calls are disabled",
  );
}

test("manual search opens contextual AI, and both assistant views share the same scenario and conversation", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  const messages: { message: string; view: string }[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname === "/api/assistant")
      messages.push(request.postDataJSON());
  });
  await page.goto("/");
  await selectProvider(page, "mock");
  await navigate(page, "Home");
  await page.getByRole("button", { name: "Search players" }).click();
  await page.getByLabel("Reference player search").fill("Dani Parejo");
  await page.getByRole("button", { name: /Dani Parejo.*Valencia/ }).click();
  await expect(page.locator(".summary-grid")).toContainText("27");
  await page.getByRole("button", { name: "Explain this ranking" }).click();
  let panel = page.getByRole("dialog", {
    name: "Contextual recruitment assistant",
  });
  await expect(panel.getByLabel("Assistant message")).toHaveValue(
    /highest-ranked candidate/,
  );
  await expect(panel.locator(".conversation-context")).toContainText(
    "Dani Parejo",
  );
  await expect(panel.locator(".conversation-header")).toContainText(
    "Scripted demonstration",
  );
  await expect(panel.locator(".conversation-header")).not.toContainText(
    "OpenAI",
  );
  expect(messages).toEqual([]);
  await panel.getByRole("button", { name: "Send request" }).click();
  await expect(
    panel.getByRole("heading", { name: "Dani Parejo vs Fabián" }),
  ).toBeVisible();
  await panel
    .getByRole("heading", { name: "Dani Parejo vs Fabián" })
    .scrollIntoViewIfNeeded();
  expect(messages).toHaveLength(1);
  expect(messages[0]).toMatchObject({
    view: "recruitment",
    message: expect.stringMatching(/highest-ranked candidate/),
  });
  await expect(
    panel.getByRole("button", { name: "Send request" }),
  ).toBeInViewport({ ratio: 1 });
  await page.screenshot({ path: captures + "contextual-ranking-1280x720.png" });
  await panel.getByRole("button", { name: "Open full assistant" }).click();
  await expect(
    page.getByRole("heading", { name: "Recruitment Assistant", level: 1 }),
  ).toBeVisible();
  await expect(page.getByRole("log")).toContainText("highest-ranked candidate");
  expect(messages).toHaveLength(1);

  await navigate(page, "Recruitment");
  await page
    .locator("tbody tr")
    .first()
    .getByRole("button", { name: /Compare/ })
    .click();
  await page.getByRole("button", { name: "Explain this comparison" }).click();
  panel = page.getByRole("dialog");
  await expect(panel.locator(".conversation-context")).toContainText(
    "Comparison: Fabián",
  );
  await panel.getByRole("button", { name: "Send request" }).click();
  await expect(panel.getByRole("log")).toContainText(
    "Explain the main differences",
  );
  expect(messages[1].view).toBe("comparison");
  await panel.getByRole("button", { name: "Close assistant" }).click();
  await expect(panel).toBeHidden();

  await navigate(page, "Strategy simulation");
  await page
    .getByRole("button", { name: "Explore alternative priorities" })
    .click();
  await expect(panel.getByLabel("Assistant message")).toHaveValue(
    /Defensive contribution/,
  );
  await panel.getByRole("button", { name: "Send request" }).click();
  await expect(
    panel.getByRole("region", { name: "Scenario proposal" }),
  ).toBeVisible();
  await panel.getByRole("button", { name: "Reject proposal" }).click();
  await expect(panel.getByRole("log")).toContainText("Proposal rejected");
  await expect(panel.locator(".conversation-context")).toContainText(
    "Original V1.0",
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    panel.getByRole("button", { name: "Send request" }),
  ).toBeInViewport({ ratio: 1 });
  await page.screenshot({
    path: captures + "contextual-assistant-390x844.png",
  });
});

test("provider branding stays simple in the assistant and the model stays in Settings", async ({
  page,
}) => {
  await page.goto("/");
  await selectProvider(page, "openai");
  await expect(page.getByLabel("Model identifier")).toHaveValue(
    "test-model-id",
  );
  await navigate(page, "AI Assistant");
  const header = page.locator(".conversation-header");
  await expect(header).toContainText("Powered by OpenAI");
  await expect(header).toContainText("Unavailable");
  await expect(header).not.toContainText("test-model-id");
  await expect(page.getByLabel("Assistant message")).toBeDisabled();
});

test("priorities preview, zero weights, and exact comparison values reconcile with the engine", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  const start = page.waitForResponse(
    (response) => response.url().endsWith("/api/demo") && response.ok(),
  );
  await page
    .getByRole("button", { name: "Load Dani Parejo demonstration" })
    .click();
  const initial: State = await (await start).json();
  const priorities = page.getByRole("region", {
    name: "Recruitment priorities",
  });
  const weights = priorities.locator("input[type=number]");
  await priorities.getByRole("slider", { name: "Shots slider" }).press("Home");
  await expect(priorities.getByLabel("Shots weight")).toHaveValue("0");
  for (const input of await weights.all()) await input.fill("0");
  await expect(
    priorities.getByText("Give at least one metric a positive weight."),
  ).toBeVisible();
  await expect(
    priorities.getByRole("button", { name: "Preview priorities" }),
  ).toBeDisabled();
  await priorities.getByLabel("Pass completion weight").fill("-1");
  await expect(
    priorities.getByText(
      "Enter a valid weight from 0 to 1,000,000 for each metric.",
    ),
  ).toBeVisible();
  await priorities.getByLabel("Passes attempted weight").fill("3");
  await priorities.getByLabel("Pass completion weight").fill("1");
  await expect(
    priorities.locator('[data-feature="passes_90"] output'),
  ).toHaveText("75.0%");
  await expect(
    priorities.locator('[data-feature="pass_accuracy_pct"] output'),
  ).toHaveText("25.0%");
  await expect(
    priorities.locator('[data-feature="shots_90"] output'),
  ).toHaveText("0.0%");
  await priorities.getByRole("button", { name: "Preview priorities" }).click();
  await expect(
    priorities.getByRole("region", { name: "Priority preview" }),
  ).toBeVisible();
  await expect(page.locator(".summary-grid")).toContainText("Original V1.0");
  await priorities.scrollIntoViewIfNeeded();
  await page.screenshot({
    path: captures + "recruitment-priorities-1440x900.png",
  });
  const applied = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/scenario") &&
      response.request().method() === "PATCH",
  );
  await priorities.getByRole("button", { name: "Apply weights" }).click();
  const current: State = await (await applied).json();
  expect(current.results?.weights).toEqual({
    passes_90: 0.75,
    pass_accuracy_pct: 0.25,
  });
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await priorities.getByRole("button", { name: "Reset to default" }).click();
  await expect(priorities.getByLabel("Priority preset")).toHaveValue(
    "Position default",
  );
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(page.locator(".summary-grid")).toContainText("Original V1.0");

  await page
    .locator("tbody tr")
    .first()
    .getByRole("button", { name: /Compare/ })
    .click();
  const comparison = initial.comparison as Comparison;
  const breakdown = page.getByRole("region", { name: "Similarity breakdown" });
  await expect(
    breakdown.getByRole("heading", { name: "Similarity breakdown" }),
  ).toBeVisible();
  const total = comparison.metrics.reduce(
    (sum, metric) => sum + metric.contribution,
    0,
  );
  for (const metric of comparison.metrics) {
    const row = breakdown.locator(`[data-feature="${metric.feature}"]`);
    const cells = row.getByRole("cell");
    const unit = metric.feature.endsWith("_pct") ? "%" : " / 90";
    await expect(cells.nth(0)).toContainText(
      metric.reference_value.toFixed(2) + unit,
    );
    await expect(cells.nth(1)).toContainText(
      metric.peer_value.toFixed(2) + unit,
    );
    await expect(cells.nth(2)).toContainText(
      `${metric.gap > 0 ? "+" : ""}${metric.gap.toFixed(1)} pts`,
    );
    await expect(cells.nth(3)).toHaveText(
      (metric.weight * 100).toFixed(1) + "%",
    );
    await expect(cells.nth(4)).toHaveText(
      ((metric.contribution / total) * 100).toFixed(1) + "%",
    );
  }
  await breakdown.getByText("Advanced methodology", { exact: true }).click();
  const exact = breakdown
    .locator("details tbody tr")
    .first()
    .getByRole("cell")
    .last();
  await expect(exact).toHaveText(String(comparison.metrics[0].contribution));
  await page.screenshot({
    path: captures + "similarity-breakdown-1440x900.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Search players" }).nth(1).click();
  await page.getByLabel("Comparison player search").fill("Dani Parejo");
  await page.getByRole("button", { name: /^Dani Parejo.*Valencia/ }).click();
  await expect(breakdown).toContainText(
    "no percentile gap on the weighted metrics",
  );
  await expect(breakdown.locator(".largest-difference")).toHaveCount(0);
});
