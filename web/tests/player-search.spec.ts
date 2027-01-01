import { expect, test } from "@playwright/test";

const multileague = Boolean(process.env.FRI_MULTI_LEAGUE_CATALOG);
const captures = "../dashboards/screenshots/v1.3.1/player-search-";

test("an older backend search response leaves the dialog and page usable", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.route("**/api/players?**", (route) => route.fulfill({ json: { total: 0, offset: 0, fallback: false, players: [] } }));
  await page.goto("/");
  const trigger = page.getByRole("button", { name: "Search players", exact: true });
  await trigger.click();
  const search = page.getByRole("dialog", { name: "Reference player" });
  await expect(search.getByRole("alert")).toContainText("Restart the server, then reload this page");
  await search.getByRole("button", { name: "Close search" }).click();
  await expect(trigger).toBeFocused();
  expect(errors).toEqual([]);
});

test("search explains missing exposure and requires explicit threshold selection", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/");
  await page.getByRole("button", { name: "Search players" }).click();
  const search = page.getByRole("dialog", { name: "Reference player" });
  const query = search.getByRole("textbox");
  await expect(query).toBeFocused();
  await search.getByRole("combobox", { name: "Search competition and season" }).selectOption("spain");
  await query.fill("Diop from Eibar");
  await expect(search.getByRole("status")).toHaveText("0 eligible of 1 matching profiles");
  await search.getByLabel("Include unavailable profiles").check();
  await expect(search.getByText("852 verified minutes. This cohort requires 900 minutes.")).toBeVisible();
  await search.getByRole("button", { name: "Review 600-minute cohort" }).click();
  const review = search.getByRole("region", { name: "Review analytical change" });
  await expect(review.getByText(/Use a 600-minute analytical cohort/)).toBeVisible();
  await expect(review.getByRole("button", { name: "Apply and select player" })).toBeFocused();
  await page.screenshot({ path: `${captures}desktop.png` });
  await review.getByRole("button", { name: "Cancel review" }).click();
  await expect(query).toHaveValue("Diop from Eibar");
  await search.getByRole("button", { name: "Review 600-minute cohort" }).click();
  await review.getByRole("button", { name: "Apply and select player" }).click();
  await expect(search).not.toBeVisible();
  await expect(page.getByRole("heading", { name: "Candidate rankings" })).toBeVisible();
  await expect(page.locator(".selected-player")).toContainText("P. Diop");
  await expect(page.getByLabel("Candidate minimum minutes")).toHaveValue("900");
});

test("the assistant uses the same responsive, keyboard-accessible search", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Open AI Assistant" }).click();
  const trigger = page.getByRole("button", { name: "Choose a reference", exact: true });
  await trigger.click();
  const search = page.getByRole("dialog", { name: "Reference player" });
  const query = search.getByRole("textbox");
  await expect(query).toBeFocused();
  await expect(search.getByRole("status")).toContainText("matching profiles");
  const bounds = await search.boundingBox();
  expect(bounds!.x).toBeGreaterThanOrEqual(0);
  expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(390);
  expect(bounds!.y + bounds!.height).toBeLessThanOrEqual(844);
  expect(await search.locator(".search-list").evaluate((list) => list.scrollHeight > list.clientHeight)).toBe(true);
  await query.fill("Neto");
  await search.getByRole("combobox", { name: "Search position" }).selectOption("GKP");
  await search.getByLabel("Include unavailable profiles").check();
  await expect(search.getByText(/Goalkeeper metrics are outside the outfield model/).first()).toBeVisible();
  await page.screenshot({ path: `${captures}mobile.png` });
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  await trigger.click();
  await expect(query).toHaveValue("Neto");
  await search.getByRole("combobox", { name: "Search position" }).selectOption("");
  await query.fill("Dani Parejo");
  const parejo = search.getByRole("button", { name: /Dani Parejo.*Valencia/ });
  await expect(parejo).toBeVisible();
  await query.press("ArrowDown");
  await expect(parejo).toBeFocused();
  await parejo.press("Enter");
  await expect(search).not.toBeVisible();
  await expect(page.getByText("Active reference: Dani Parejo")).toBeVisible();
  await expect(page.getByRole("button", { name: "Send request" })).toBeInViewport();
});

test("comparison validates position and retains search filters after a rejected selection", async ({ page }) => {
  test.skip(!multileague, "Requires the verified five-league catalog");
  await page.goto("/");
  await page.getByRole("button", { name: "Load Dani Parejo demonstration" }).click();
  await page.getByRole("navigation").getByRole("button", { name: "Player comparison" }).click();
  await page.getByRole("button", { name: "Search players" }).nth(1).click();
  const search = page.getByRole("dialog", { name: "Comparison player" });
  await search.getByRole("textbox").fill("Messi");
  await search.getByLabel("Include unavailable profiles").check();
  await expect(search.getByText(/same position group/).first()).toBeVisible();
  const scope = search.getByRole("combobox", { name: "Search competition and season" });
  await scope.selectOption("germany");
  await search.getByRole("textbox").fill("Tolisso");
  const activate = async () => {
    await search.getByRole("button", { name: /Tolisso.*Bayern/ }).click();
    await expect(search.getByRole("region", { name: "Review analytical change" })).toContainText("Add Bundesliga 2017/18");
    await search.getByRole("button", { name: "Apply and select player" }).click();
  };
  await page.route("**/api/scenario", (route) => route.fulfill({ status: 409, json: { detail: "The active scenario changed. Refresh the options before trying again." } }), { times: 1 });
  await activate();
  await expect(search.getByRole("alert")).toContainText("The active scenario changed");
  await expect(search.getByRole("textbox")).toHaveValue("Tolisso");
  await expect(scope).toHaveValue("germany");
  await search.getByRole("button", { name: "Refresh results" }).click();
  await activate();
  await expect(search).not.toBeVisible();
  await expect(page.locator(".selected-player").nth(1)).toContainText("Tolisso");
});

test("the search renders backend completeness and sample-size reasons without select actions", async ({ page }) => {
  await page.route("**/api/players?**", async (route) => {
    if (new URL(route.request().url()).searchParams.get("include_unavailable") !== "true") {
      await route.continue();
      return;
    }
    const response = await route.fetch();
    const payload = await response.json();
    payload.players = payload.players.slice(0, 2).map((player: unknown, index: number) => ({
      ...player as object,
      eligibility: index === 0
        ? { status: "incomplete_metrics", message: "Required position metrics are incomplete." }
        : { status: "insufficient_sample", message: "Cross-league scoring requires at least 20 complete profiles.", alternatives: [] },
    }));
    await route.fulfill({ response, json: { ...payload, eligible_profiles: 0, matched_profiles: 2, total: 2 } });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Recruitment", exact: true }).click();
  await page.getByRole("button", { name: "Search players" }).click();
  const search = page.getByRole("dialog", { name: "Reference player" });
  await search.getByLabel("Include unavailable profiles").check();
  await expect(search.getByText("Required position metrics are incomplete.")).toBeVisible();
  await expect(search.getByText("Cross-league scoring requires at least 20 complete profiles.")).toBeVisible();
  await expect(search.locator(".search-list button")).toHaveCount(0);
});
