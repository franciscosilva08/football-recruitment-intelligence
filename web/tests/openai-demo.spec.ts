import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

const screenshots = "../dashboards/screenshots/v1.2.1/";
const samples = "../output/";

test("live OpenAI recruitment demonstration", async ({ page }) => {
  test.skip(
    process.env.FRI_TEST_OPENAI_DEMO !== "true",
    "Requires an explicitly enabled, budgeted backend on port 8001",
  );
  test.setTimeout(240000);

  const ask = async (prompt: string, operation: string) => {
    const response = page.waitForResponse(
      (item) =>
        new URL(item.url()).pathname === "/api/assistant" &&
        item.request().method() === "POST",
      { timeout: 90000 },
    );
    await page.getByLabel("Assistant message").fill(prompt);
    await page.getByRole("button", { name: /Send request/ }).click();
    const result = await response;
    expect(result.ok(), `${operation} returned HTTP ${result.status()}`).toBe(
      true,
    );
    const { reply } = await result.json();
    expect(reply.kind).toBe("answer");
    expect(reply.provider).toBe("openai");
    expect(reply.trace.map(({ tool }: { tool: string }) => tool)).toContain(
      operation,
    );
    await expect(page.getByRole("log")).toContainText(reply.message);
    console.log(
      JSON.stringify({
        operation,
        elapsed_ms: reply.elapsed_ms,
        usage: reply.usage,
      }),
    );
  };
  const capture = async (name: string) => {
    if (await page.locator(".conversation-thread").count()) {
      await page.locator(".conversation-thread").evaluate((thread) => {
        thread.scrollTop = thread.scrollHeight;
      });
    }
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: screenshots + name, fullPage: true });
  };

  await page.goto("/");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByLabel("Operating mode").selectOption("openai");
  await page.getByLabel("Model identifier").fill("gpt-5.4-mini-2026-03-17");
  await page.getByRole("button", { name: "Save and check provider" }).click();
  await expect(page.locator(".settings")).toContainText(
    "Configured and enabled",
  );
  await page.getByRole("button", { name: "Home", exact: true }).click();
  await page
    .getByRole("button", { name: "Load Dani Parejo demonstration" })
    .click();
  await page.getByRole("button", { name: "AI Assistant", exact: true }).click();
  await expect(page.locator(".conversation-header")).toContainText(
    "Powered by OpenAI",
  );

  await ask(
    "Show the active Parejo shortlist in read-only mode.",
    "find_similar_players",
  );
  await expect(page.locator(".conversation-thread")).toContainText("Fabián");
  await expect(page.locator(".conversation-thread")).toContainText("69.61");
  await capture("11-openai-shortlist.png");

  await ask(
    "Why is Fabián (spell ID 795-181144-684-346195) ranked above Pablo Fornals (spell ID 795-181144-682-399676) for Dani Parejo? Explain the difference in the active ranking.",
    "explain_rank_difference",
  );
  await expect(page.locator(".conversation-thread")).toContainText("6.57");
  await expect(page.locator(".chat-message.assistant").last()).toContainText(
    "6.57",
  );
  await capture("12-openai-rank-explanation.png");

  await ask(
    "Preview a doubled defensive contribution weighting.",
    "simulate_recruitment_strategy",
  );
  await expect(page.locator(".proposal")).toContainText(
    "active scenario stays in place",
  );
  await expect(page.locator(".proposal")).toContainText("23.1%");
  await capture("13-openai-proposal-preview.png");
  await page.getByRole("button", { name: "Apply proposal" }).click();
  await expect(page.locator(".proposal")).toHaveCount(0);
  await expect(page.locator(".conversation-thread")).toContainText(
    "Proposal applied.",
  );

  await page
    .getByRole("button", { name: "Strategy simulation", exact: true })
    .click();
  await page.getByLabel("Compare scenario").selectOption("scenario-1");
  await expect(page.locator(".simulation")).toContainText("Entered shortlist");
  await expect(page.locator(".simulation")).toContainText("23.1");
  await capture("14-openai-confirmed-comparison.png");

  await page.getByRole("button", { name: "AI Assistant", exact: true }).click();
  await ask(
    "Prepare a scouting report for the top 3 candidates. Use this exact objective: Historical recruitment screening",
    "generate_scouting_report",
  );
  await page
    .getByRole("button", { name: "Scouting reports", exact: true })
    .click();
  await expect(page.locator(".report-preview")).toContainText("Custom");
  const pdfResponse = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download PDF" }).click();
  const pdf = samples + "openai-demo-scouting-report.pdf";
  await (await pdfResponse).saveAs(pdf);
  expect((await readFile(pdf)).subarray(0, 5).toString()).toBe("%PDF-");
  const csvResponse = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download CSV" }).click();
  const csv = samples + "openai-demo-scouting-report.csv";
  await (await csvResponse).saveAs(csv);
  const csvText = await readFile(csv, "utf8");
  expect(csvText).toContain("Historical recruitment screening");
  expect(csvText.toLowerCase()).toContain("openai");
  await capture("15-openai-scouting-report.png");
});
