import { test, expect } from "@playwright/test";
for (const [width, height] of [
  [1920, 1080],
  [1366, 768],
  [1024, 768],
  [768, 1024],
  [390, 844],
])
  test("demo " + width, async ({ page }, info) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(page.getByLabel("Edit demo translation")).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: info.outputPath("landing.png") });
    expect(
      await page.evaluate(() => document.body.scrollWidth),
    ).toBeLessThanOrEqual(width);
    await page.getByLabel("Edit demo translation").fill("අපි යමු");
    await expect(page.locator("strong")).toHaveText("අපි යමු");
  });
test("private project upload and manual cue revision", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel("Email").fill("studio" + Date.now() + "@example.org");
  await page.getByLabel("Password").fill("example-long-password");
  await page.getByRole("button", { name: "Register" }).click();
  await expect(
    page.getByText("Create your first project", { exact: false }),
  ).toBeVisible();
  await page.locator("main").getByText("New Project").click();
  await page.getByLabel("Project name").fill("Train");
  await page.locator("input[type=file]").setInputFiles({
    name: "source.srt",
    mimeType: "text/plain",
    buffer: Buffer.from("1\n00:00:01,000 --> 00:00:03,000\nHello\n"),
  });
  await page.getByText("Upload & inspect").click();
  await expect(page.getByText("Generate Subtitles")).toBeVisible();
  const path = "/api/v1/projects/" + page.url().split("/").at(-1);
  await page.getByText("Edit manually").click();
  await expect(page.getByLabel("en 1", { exact: true })).toHaveValue("Hello", {
    timeout: 15000,
  });
  await page.getByLabel("si 1", { exact: true }).fill("සුබ දවසක්");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("status")).toHaveText("Saved");
  await page.getByText("#1").click();
  await expect(page.locator("strong")).toContainText("සුබ දවසක්");
  const result = await page.request.get(path + "/export");
  expect(await result.text()).toContain("සුබ දවසක්");
  await page.request.delete(path);
});
test("real video transcription, playback, editing and SRT download", async ({
  page,
}) => {
  test.skip(!process.env.REAL_VIDEO, "Supply an authorized English video");
  test.setTimeout(600000);
  await page.goto("/register");
  await page.getByLabel("Email").fill("media" + Date.now() + "@example.org");
  await page.getByLabel("Password").fill("example-long-password");
  await page.getByRole("button", { name: "Register" }).click();
  await page.locator("main").getByText("New Project").click();
  await page.getByLabel("Project name").fill("Media verification");
  await page.locator("input[type=file]").setInputFiles(process.env.REAL_VIDEO!);
  await page.getByText("Upload & inspect").click();
  await page
    .locator("select[name=whisper]")
    .selectOption(process.env.WHISPER || "small.en");
  const translate = process.env.REAL_TRANSLATION === "1";
  await page
    .getByText(translate ? "Generate Subtitles" : "Transcribe English only")
    .click();
  const en = page.getByLabel("en 1", { exact: true });
  await expect(en).toBeVisible({ timeout: 500000 });
  expect((await en.inputValue()).length).toBeGreaterThan(0);
  const si = page.getByLabel("si 1", { exact: true });
  if (translate) expect(await si.inputValue()).toMatch(/[\u0D80-\u0DFF]/);
  await si.fill("අපි ගෙදර යමු.");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByRole("status")).toHaveText("Saved");
  await page.getByText("#1", { exact: true }).click();
  await expect(page.locator("strong")).toContainText("අපි ගෙදර යමු.");
  await expect(page.locator("video")).toHaveJSProperty("readyState", 4);
  const download = page.waitForEvent("download", { timeout: 10000 });
  await page.getByText("Export", { exact: true }).click();
  const file = await download;
  const stream = await file.createReadStream();
  let text = "";
  for await (const chunk of stream) text += chunk.toString("utf8");
  expect(text).toContain("අපි ගෙදර යමු.");
  await page.reload();
  await expect(si).toHaveValue("අපි ගෙදර යමු.");
  await page.request.delete("/api/v1/projects/" + page.url().split("/").at(-1));
});
