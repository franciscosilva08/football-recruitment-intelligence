import { expect, test } from "@playwright/test";
import type { Locator, Page } from "@playwright/test";

const captures = process.env.FRI_MULTI_LEAGUE_CATALOG
  ? "../dashboards/screenshots/v1.3/"
  : "../web/test-results/viewport-captures/";
const sizes = [
  { width: 1920, height: 1080 },
  { width: 1536, height: 864 },
  { width: 1440, height: 900 },
  { width: 1280, height: 720 },
  { width: 768, height: 1024 },
  { width: 390, height: 844 },
];

const navigation = (page: Page) =>
  page.getByRole("navigation", { name: "Main navigation" });
const navigate = (page: Page, name: string) =>
  navigation(page).getByRole("button", { name, exact: true }).click();

async function configureMock(page: Page) {
  await navigate(page, "Settings");
  await page.getByLabel("Operating mode").selectOption("mock");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Scripted mock demonstration",
  );
  await navigate(page, "AI Assistant");
}

async function send(page: Page, prompt: string) {
  const field = page.getByLabel("Assistant message");
  await field.fill(prompt);
  const response = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" &&
      new URL(response.url()).pathname === "/api/assistant",
  );
  await field.press("Enter");
  expect((await response).ok()).toBe(true);
}

async function viewport(page: Page) {
  return page.evaluate(() => ({
    width: window.innerWidth,
    height: window.innerHeight,
    scrollWidth: document.documentElement.scrollWidth,
    scrollHeight: document.documentElement.scrollHeight,
    pageScroll: window.scrollY,
    scale: window.visualViewport?.scale,
    deviceScale: window.devicePixelRatio,
  }));
}

async function noDocumentOverflow(page: Page) {
  const bounds = await viewport(page);
  expect(bounds.scrollWidth).toBeLessThanOrEqual(bounds.width);
  expect(bounds.scrollHeight).toBeLessThanOrEqual(bounds.height + 1);
  expect(bounds.pageScroll).toBe(0);
}

async function withinViewport(...controls: Locator[]) {
  for (const control of controls)
    await expect(control).toBeInViewport({ ratio: 1 });
}

for (const size of sizes) {
  const name = `${size.width}x${size.height}`;
  const takeScreenshot = [1920, 1280, 390].includes(size.width);
  test.describe(name, () => {
    test.use({
      viewport: size,
      deviceScaleFactor: size.width === 1280 ? 1.25 : 1,
    });

    test("Home actions and assistant controls fit at 100% zoom", async ({
      page,
    }) => {
      await page.goto("/");
      const bounds = await viewport(page);
      expect(bounds).toMatchObject({
        ...size,
        scale: 1,
        deviceScale: size.width === 1280 ? 1.25 : 1,
      });
      await withinViewport(
        page.getByRole("button", { name: "Search players" }),
        page.getByRole("button", { name: "Open AI Assistant" }),
        page.getByRole("button", { name: "Load Dani Parejo demonstration" }),
      );
      if (size.width >= 1280) {
        const cards = await page
          .locator(".home-starts > section")
          .evaluateAll((items) =>
            items.map((item) => item.getBoundingClientRect().top),
          );
        expect(cards).toEqual([cards[0], cards[0], cards[0]]);
      }
      await noDocumentOverflow(page);
      if (takeScreenshot)
        await page.screenshot({ path: captures + `home-${name}.png` });

      await configureMock(page);
      const thread = page.getByRole("log");
      const composer = page.getByLabel("Assistant message");
      const sendButton = page.getByRole("button", { name: "Send request" });
      await withinViewport(
        navigation(page),
        page.getByRole("button", { name: "Provider settings" }),
        page.getByRole("button", { name: "New conversation" }),
        page.locator(".conversation-context"),
        composer,
        sendButton,
      );
      expect((await thread.boundingBox())!.y).toBeLessThan(
        (await composer.boundingBox())!.y,
      );
      await expect(
        thread.getByRole("button", {
          name: "Compare Fabián and Pablo Fornals.",
        }),
      ).toBeVisible();
      await noDocumentOverflow(page);
      if (takeScreenshot)
        await page.screenshot({ path: captures + `assistant-${name}.png` });

      await send(
        page,
        "Find midfielders under 23 with strong ball progression.",
      );
      await expect(
        thread.getByRole("heading", { name: "Position screening" }),
      ).toBeVisible();
      await send(page, "Compare Fabián and Pablo Fornals.");
      await expect(
        thread.getByRole("heading", { name: "Fabián vs Pablo Fornals" }),
      ).toBeVisible();
      await send(page, "Find players similar to Dani Parejo.");
      await expect(
        thread.getByRole("region", { name: "Scenario proposal" }),
      ).toBeVisible();
      await expect
        .poll(() =>
          thread.evaluate((area) => area.scrollHeight > area.clientHeight),
        )
        .toBe(true);
      const composerBefore = (await composer.boundingBox())!.y;
      await thread.evaluate((area) => {
        area.scrollTop = area.scrollHeight;
      });
      await expect
        .poll(() => thread.evaluate((area) => area.scrollTop))
        .toBeGreaterThan(0);
      await withinViewport(composer, sendButton);
      expect((await composer.boundingBox())!.y).toBeCloseTo(composerBefore, 0);
      await noDocumentOverflow(page);
      if (takeScreenshot) {
        await thread
          .getByRole("heading", { name: "Proposed scenario", exact: true })
          .scrollIntoViewIfNeeded();
        await page.screenshot({
          path: captures + `assistant-evidence-${name}.png`,
        });
      }
      if (size.width === 390) {
        await page.setViewportSize({ width: 390, height: 430 });
        await sendButton.scrollIntoViewIfNeeded();
        await withinViewport(sendButton);
        expect((await viewport(page)).scrollWidth).toBe(390);
      }
    });
  });
}

test("a new reply leaves the reader in place; keyboard input and jump stay usable", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/");
  await page
    .getByRole("button", { name: "Load Dani Parejo demonstration" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Candidate rankings" }),
  ).toBeVisible();
  await configureMock(page);
  const thread = page.getByRole("log");
  await send(page, "Show players similar to my reference.");
  await expect(
    thread.getByRole("heading", { name: "Recruitment shortlist" }),
  ).toBeVisible();
  await send(page, "Compare Fabián and Pablo Fornals.");
  await expect(
    thread.getByRole("heading", { name: "Fabián vs Pablo Fornals" }),
  ).toBeVisible();

  await thread.evaluate((area) => {
    area.scrollTop = 42;
  });
  const jump = page.getByRole("button", { name: "Jump to latest" });
  await expect(jump).toBeVisible();
  const earlier = thread
    .getByText("Show players similar to my reference.", {
      exact: true,
    })
    .first();
  const previousY = (await earlier.boundingBox())!.y;
  const composer = page.getByLabel("Assistant message");
  await composer.fill("Show players");
  await composer.press("Shift+Enter");
  await composer.press("End");
  await composer.pressSequentially("similar to my reference.");
  await expect(composer).toHaveValue("Show players\nsimilar to my reference.");
  await page.getByRole("button", { name: "Send request" }).click();
  await expect(
    thread.getByRole("heading", { name: "Recruitment shortlist" }),
  ).toHaveCount(2);
  expect((await earlier.boundingBox())!.y).toBeCloseTo(previousY, 0);
  await expect(jump).toBeVisible();
  await jump.click();
  await expect
    .poll(() =>
      thread.evaluate(
        (area) => area.scrollHeight - area.clientHeight - area.scrollTop,
      ),
    )
    .toBeLessThan(2);
  await expect(thread).toBeFocused();
  await noDocumentOverflow(page);
  await send(page, "What is Fabian's current transfer value?");
  await withinViewport(thread.getByText(/outside the historical dataset/));
  await noDocumentOverflow(page);

  await page.route("**/api/assistant", (route) =>
    route.fulfill({
      status: 503,
      json: {
        detail:
          "OpenAI credits/quota exhausted. Switch to Ollama or Standard Analytics in Settings, or check your OpenAI API billing.",
      },
    }),
  );
  await composer.fill("Show the shortlist");
  await composer.press("Enter");
  await expect(page.getByRole("alert")).toBeVisible();
  await withinViewport(
    page.getByRole("alert"),
    composer,
    page.getByRole("button", { name: "Send request" }),
  );
  await noDocumentOverflow(page);
  await page.setViewportSize({ width: 1280, height: 640 });
  await withinViewport(
    composer,
    page.getByRole("button", { name: "Send request" }),
  );
  await noDocumentOverflow(page);
});

for (const width of [1280, 390]) {
  test(`analytical pages retain readable vertical flow at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: width === 1280 ? 720 : 844 });
    await page.goto("/");
    await page
      .getByRole("button", { name: "Load Dani Parejo demonstration" })
      .click();
    for (const name of [
      "Recruitment",
      "Player comparison",
      "Strategy simulation",
      "Scouting reports",
      "Settings",
    ]) {
      await navigate(page, name);
      await expect(
        page.getByRole("heading", { name, exact: true, level: 1 }),
      ).toBeVisible();
      expect((await viewport(page)).scrollWidth).toBeLessThanOrEqual(width);
    }
  });
}
