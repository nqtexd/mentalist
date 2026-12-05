import { test, expect } from "@playwright/test";
test("generate, inspect, review, and export real specimens", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByText("Backend online")).toBeVisible();
  await expect(
    page.getByRole("heading", {
      name: "Start with a controlled visual benchmark.",
    }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Generate Dataset", exact: true })
    .click();
  await page.getByLabel("Base scenarios").fill("7");
  await page.getByRole("button", { name: "Generate Benchmark" }).click();
  await expect(page.getByRole("status")).toContainText("8 questions");
  await page.getByRole("button", { name: /Inspect RXG-0007A/ }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByText("View Ground Truth JSON").click();
  await expect(page.getByRole("dialog").locator("pre")).toContainText(
    '"pair_kind": "flip"',
  );
  await page
    .getByRole("button", { name: "Flag for review and exclude" })
    .click();
  await expect(
    page.getByRole("button", { name: "Restore eligibility" }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: /Export Mentalist Benchmark/ }).click();
  expect((await download).suggestedFilename()).toContain(".zip");
  await page.getByRole("link", { name: "Evaluation Lab", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Run Evaluation" }),
  ).toBeDisabled();
  await expect(
    page.getByRole("heading", { name: "Connect a vision model" }),
  ).toBeVisible();
});
test("mobile navigation, filters and preferences", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const [url, title] of [
    ["/", "Overview"],
    ["/datasets", "Dataset Studio"],
    ["/evaluate", "Evaluation Lab"],
    ["/failures", "Failure Explorer"],
    ["/compare", "Model Comparison"],
    ["/reports", "Reports"],
    ["/methodology", "Methodology"],
    ["/settings", "Settings"],
  ]) {
    await page.goto(url);
    await expect(
      page.getByRole("heading", { level: 1, name: title }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
  }
  await page.getByLabel("Dataset size").fill("17");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("link", { name: "Dataset Studio", exact: true }).click();
  await expect(page.getByLabel("Base scenarios")).toHaveValue("17");
});
test("offline status and empty failure state", async ({ page }) => {
  await page.route("**/api/health", (route) => route.abort());
  await page.goto("/failures");
  await expect(page.getByText("Backend offline")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "No matching failures found" }),
  ).toBeVisible();
});

test("inspect a recorded failure using an isolated response fixture", async ({
  page,
  request,
}) => {
  const dataset = await (
    await request.post("/api/datasets/generate", {
      data: { name: "UI test fixture", count: 1, categories: ["strength"] },
    })
  ).json();
  const [item] = await (
    await request.get("/api/datasets/" + dataset.id + "/cases")
  ).json();
  const result = {
    ...item,
    run: "fixture",
    answer: "MATCH",
    model: "Test fixture",
    evidence: "Fixture explanation",
    confidence: 0.9,
    raw: "fixture raw response",
    error: null,
    outcome: "false match",
    latency: 0.2,
  };
  await page.route("**/api/analytics/failures?**", (route) =>
    route.fulfill({ json: { total: 1, items: [result] } }),
  );
  await page.goto("/failures?run=fixture&case=" + item.id);
  await expect(page.getByText("Fixture explanation")).toBeVisible();
  await expect(page.getByText(item.rationale)).toBeVisible();
  await page.getByRole("button", { name: "Critical fields" }).click();
  await expect(page.locator(".box")).toBeVisible();
  await page.getByText("Raw response", { exact: true }).click();
  await expect(
    page.getByText("fixture raw response", { exact: true }),
  ).toBeVisible();
});
