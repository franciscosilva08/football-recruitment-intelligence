import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

const captures = "test-results/recruitment-captures/";
const nav = (page: Page, name: string) =>
  page.getByRole("navigation").getByRole("button", { name, exact: true });

async function configureMock(page: Page) {
  await nav(page, "Settings").click();
  await page.getByLabel("Operating mode").selectOption("mock");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Scripted mock demonstration",
  );
  await nav(page, "AI Assistant").click();
}

async function ask(page: Page, text: string) {
  const prompt = page.getByLabel("Assistant message");
  await prompt.fill(text);
  await prompt.press("Enter");
  await expect(page.getByRole("log")).toContainText(text);
}

test("start empty, search, restore, reset and load the explicit benchmark", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname === "/api/assistant")
      requests.push(request.url());
  });
  await page.goto("/");
  await expect(
    page.getByRole("heading", {
      name: "Football Recruitment Intelligence",
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Candidate rankings" }),
  ).toHaveCount(0);
  expect(requests).toEqual([]);
  await page.screenshot({
    path: captures + "02-home-desktop.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Search players" }).click();
  await page.getByLabel("Reference player search").fill("Dani Parejo");
  await page.getByRole("button", { name: /Dani Parejo.*Valencia/ }).click();
  await expect(
    page.getByRole("heading", { name: "Candidate rankings" }),
  ).toBeVisible();
  await expect(page.locator(".summary-grid")).toContainText("27");
  await expect(page.locator(".summary-grid")).toContainText("123");
  await expect(page.locator("tbody tr").first()).toContainText("69.61");
  await page.getByLabel("Candidate minimum minutes").fill("1500");
  await page.getByRole("button", { name: "Apply criteria" }).click();
  await expect(page.locator(".summary-grid")).toContainText("1,500");
  await page.getByLabel("Restore scenario").selectOption("scenario-1");
  await expect(page.locator(".summary-grid")).toContainText("900");
  await page.reload();
  await page.getByRole("button", { name: "Resume Dani Parejo" }).click();
  await expect(
    page.getByRole("heading", { name: "Candidate rankings" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Reset workspace" }).click();
  await expect(
    page.getByRole("heading", { name: "Candidate rankings" }),
  ).toHaveCount(0);
  await expect(
    page
      .getByLabel("Restore scenario")
      .locator("option")
      .filter({ hasText: "updated criteria" }),
  ).toHaveCount(1);
  await page
    .getByRole("button", { name: "Load Dani Parejo demonstration" })
    .click();
  await expect(page.locator("tbody tr").first()).toContainText("69.61");
  await page
    .getByRole("button", { name: /Compare/ })
    .first()
    .click();
  await expect(page.locator(".comparison-banner")).toContainText("69.61");
  await page.getByRole("button", { name: "Search players" }).nth(1).click();
  await page.getByLabel("Comparison player search").fill("Fornals");
  await page.getByRole("button", { name: /Pablo Fornals/ }).click();
  await expect(page.locator(".comparison-banner")).toContainText("63.04");
  expect(requests).toEqual([]);
});

test("empty assistant, read-only pair evidence, explicit reference and weighting decisions", async ({
  page,
}) => {
  await page.goto("/");
  await configureMock(page);
  await expect(page.getByRole("log")).toContainText(
    "What would you like to scout?",
  );
  await ask(page, "Generate a scouting report.");
  await expect(page.getByRole("log")).toContainText(
    "Choose a reference player",
  );
  await ask(page, "Compare Fabián and Pablo Fornals.");
  await expect(
    page.getByRole("button", { name: "Open player comparison" }),
  ).toBeVisible();
  await page.screenshot({
    path: captures + "07-assistant-evidence-desktop.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Open player comparison" }).click();
  await expect(
    page.getByRole("heading", { name: "Fabián vs Pablo Fornals" }),
  ).toBeVisible();
  await nav(page, "AI Assistant").click();
  await expect(page.locator(".conversation-context")).toContainText(
    "No active reference",
  );
  await ask(page, "Find players similar to Dani Parejo.");
  await expect(
    page.getByRole("region", { name: "Scenario proposal" }),
  ).toContainText("workspace stays empty");
  await page.getByRole("button", { name: "Apply proposal" }).click();
  await expect(page.locator(".conversation-context")).toContainText(
    "Dani Parejo",
  );
  await ask(page, "Double defensive contribution.");
  await expect(page.locator(".proposal")).toContainText("23.1%");
  await expect(page.locator(".proposal")).toContainText(
    "entered the displayed shortlist",
  );
  await page
    .getByRole("button", { name: "Apply proposal" })
    .scrollIntoViewIfNeeded();
  await page.screenshot({
    path: captures + "04-assistant-proposal-desktop.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Reject proposal" }).click();
  await expect(page.getByRole("log")).toContainText("Proposal rejected");
  await expect(page.locator(".proposal")).toHaveCount(0);
  await ask(page, "Double defensive contribution.");
  await page.getByRole("button", { name: "Apply proposal" }).click();
  await page
    .locator(".conversation-context")
    .getByRole("button", { name: "Open recruitment" })
    .click();
  await expect(page.locator(".summary-grid")).toContainText("Custom");
  await expect(page.locator(".summary-grid")).toContainText("27");
  await page.screenshot({
    path: captures + "05-recruitment-desktop.png",
    fullPage: true,
  });
  await nav(page, "AI Assistant").click();
  await ask(page, "Compare the new shortlist with the original results.");
  await page.getByRole("button", { name: "Open strategy simulation" }).click();
  await expect(page.getByLabel("Compare scenario")).toHaveValue("conversation");
  await nav(page, "AI Assistant").click();
  await ask(page, "Generate a scouting report for the current scenario.");
  const file = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download scouting PDF" }).click();
  expect((await file).suggestedFilename()).toBe("scouting-report.pdf");
  await page.getByRole("button", { name: "New conversation" }).click();
  await expect(page.getByRole("log")).toContainText(
    "What would you like to scout?",
  );
  await expect(page.locator(".conversation-context")).toContainText(
    "Dani Parejo",
  );
});

test("mobile navigation, keyboard composer and provider failure recovery", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", {
      name: "Football Recruitment Intelligence",
      exact: true,
    }),
  ).toBeVisible();
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  await page.screenshot({
    path: captures + "03-home-mobile.png",
    fullPage: true,
  });
  await configureMock(page);
  await ask(page, "Find midfielders under 23 with strong ball progression.");
  await expect(
    page.getByRole("heading", { name: "Position screening" }),
  ).toBeVisible();
  await page
    .getByRole("heading", { name: "Position screening" })
    .scrollIntoViewIfNeeded();
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(390);
  await page.screenshot({
    path: captures + "06-assistant-mobile.png",
    fullPage: true,
  });

  await page.route("**/api/assistant", (route) =>
    route.fulfill({
      status: 503,
      json: {
        detail:
          "OpenAI credits/quota exhausted. Switch to Ollama or Standard Analytics in Settings.",
      },
    }),
  );
  await page.getByLabel("Assistant message").fill("Show the shortlist");
  await page.getByRole("button", { name: "Send request" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Switch to Ollama or Standard Analytics",
  );
  await nav(page, "Settings").click();
  await page.getByLabel("Operating mode").selectOption("openai");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "OpenAI calls are disabled",
  );
  await nav(page, "AI Assistant").click();
  await expect(page.getByLabel("Assistant message")).toBeDisabled();
  await nav(page, "Settings").click();
  await page.getByLabel("Operating mode").selectOption("standard");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Deterministic analytics available",
  );
  await nav(page, "Home").click();
  await page
    .getByRole("button", { name: "Load Dani Parejo demonstration" })
    .click();
  await expect(page.locator(".summary-grid")).toContainText("27");
});
